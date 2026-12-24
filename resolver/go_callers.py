"""Bounded Go call-site evidence. Never create operations or change role labels."""
import re
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from .go_semantic import GoRoleAnalyzer, _text, _walk, _line, _column


def _children(node):
    return [c for c in node.named_children if c.type != "comment"] if node else []


def _returned(body):
    for kind in ("statement_list", "return_statement", "expression_list", "call_expression"):
        children = _children(body)
        if len(children) != 1 or children[0].type != kind:
            return None
        body = children[0]
    return body


def _signature(src, decl):
    # Only compare simple local/builtin types. Imported aliases differ between files.
    params = []
    for param in _children(decl.child_by_field_name("parameters")):
        if param.type != "parameter_declaration":
            return None
        typ = _text(src, param.child_by_field_name("type"))
        params.extend([typ] * max(1, len(param.children_by_field_name("name"))))
    result = decl.child_by_field_name("result")
    return tuple(params), _text(src, result) if result else ""


def _literal(src, node):
    if not node:
        return None
    pointer = node.type == "unary_expression" and _text(src, node).startswith("&")
    if pointer:
        node = node.child_by_field_name("operand")
    if node.type == "composite_literal":
        typ = node.child_by_field_name("type")
        if typ.type == "type_identifier":
            return _text(src, typ), pointer
    return None


def _field_calls(scopes, types, aliases):
    """Resolve receiver.field.Sign by its declaration, including across files."""
    from .context_inference import InferenceResult
    from ..schema.models import CryptoRole, CryptoOperation, ConfidenceLevel

    for (path, _), src, scope in scopes:
        receiver = _children(scope.child_by_field_name("receiver"))
        if len(receiver) != 1:
            continue
        name = receiver[0].child_by_field_name("name")
        typ = _text(src, receiver[0].child_by_field_name("type")).lstrip("*")
        if not name or len(types.get(typ, ())) != 1:
            continue
        value = _text(src, name)
        raw, struct = types[typ][0]
        if struct.type != "struct_type":
            continue
        nodes = list(_walk(scope, skip_nested_functions=True))
        if any(n.type == "identifier" and n != name and _text(src, n) == value
               and n.parent.type != "selector_expression" for n in nodes):
            continue
        fields = defaultdict(list)
        for field in _children(_children(struct)[0]):
            if field.type != "field_declaration":
                continue
            for ident in field.children_by_field_name("name"):
                fields[_text(raw, ident)].append(field)
        for call in nodes:
            if call.type != "call_expression" or len(_children(call.child_by_field_name("arguments"))) != 3:
                continue
            fn = _text(src, call.child_by_field_name("function"))
            parts = fn.split(".")
            if len(parts) != 3 or parts[0] != value or parts[2] != "Sign":
                continue
            if len(fields[parts[1]]) != 1:
                continue
            field = fields[parts[1]][0]
            alias, _, kind = _text(raw, field.child_by_field_name("type")).partition(".")
            decl_path, imports = aliases[id(raw)]
            package = imports.get(alias)
            if (package, kind) not in {("crypto", "Signer"), ("crypto/ed25519", "PrivateKey")}:
                continue
            detail = " Concrete algorithm unknown." if package == "crypto" else ""
            yield path, package, InferenceResult(
                role=CryptoRole.SIGNATURE, operation=CryptoOperation.SIGN,
                confidence=ConfidenceLevel.INFERRED, evidence_line=_line(call),
                evidence_col=_column(call), call_text=fn+"()",
                evidence=f"Line {_line(call)}: {fn} uses {typ}.{parts[1]} declared as "
                         f"{package}.{kind} at {Path(decl_path).name}:{_line(field)}.{detail}")


def _package(files, findings, aliases, add):
    funcs, methods, types = defaultdict(list), defaultdict(list), defaultdict(list)
    scopes = []
    for path, src, root in files:
        for n in root.named_children:
            if n.type == "type_declaration":
                for spec in _children(n):
                    if spec.type in ("type_spec", "type_alias"):
                        types[_text(src, spec.child_by_field_name("name"))].append(
                            (src, spec.child_by_field_name("type")))
            if n.type not in ("function_declaration", "method_declaration"):
                continue
            name = _text(src, n.child_by_field_name("name"))
            key = (path, n.start_byte)
            scopes.append((key, src, n))
            receiver = n.child_by_field_name("receiver")
            if receiver:
                typ = _text(src, _children(receiver)[0].child_by_field_name("type"))
                methods[typ.lstrip("*"), name].append((key, typ.startswith("*"), _signature(src, n)))
            else:
                funcs[name].append((key, _signature(src, n)))

    for path, package, result in _field_calls(scopes, types, aliases):
        site = (path, result.evidence_line, result.evidence_col)
        if site not in findings:
            findings[site] = add(path, package, result)

    def dispatch(interface, concrete, method, argc):
        if not concrete or len(types.get(interface, ())) != 1:
            return
        typ, ptr = concrete
        if len(types.get(typ, ())) != 1 or len(methods.get((typ, method), ())) != 1:
            return
        src, iface = types[interface][0]
        if iface.type != "interface_type" or len(_children(iface)) != 1:
            return
        decl = _children(iface)[0]
        if decl.type != "method_elem" or _text(src, decl.child_by_field_name("name")) != method:
            return
        key, needs_ptr, sig = methods[typ, method][0]
        if not sig or (needs_ptr and not ptr) or len(sig[0]) != argc or sig != _signature(src, decl):
            return
        if any("." in part for part in (*sig[0], sig[1])):
            return
        return key

    # A forwarding function contributes exactly one outgoing edge. Dynamic
    # dispatch with a parameter is resolved separately for each literal caller.
    terminal, forwards, calls = {}, {}, []
    for key, src, scope in scopes:
        path = key[0]
        body = scope.child_by_field_name("body")
        returned = _returned(body)
        if returned:
            site = (path, _line(returned), _column(returned))
            if site in findings:
                terminal[key] = site
        nodes = list(_walk(scope, skip_nested_functions=True))
        uses = defaultdict(list)
        for n in nodes:
            if n.type in ("identifier", "type_identifier"):
                uses[_text(src, n)].append(n)
        bindings = {}
        for index, param in enumerate(_children(scope.child_by_field_name("parameters"))):
            # Grouped parameters complicate the positional binding.
            if len(param.children_by_field_name("name")) != 1:
                bindings.clear()
                break
            bindings[_text(src, param.child_by_field_name("name"))] = (
                param, _text(src, param.child_by_field_name("type")), index)
        for n in nodes:
            if n.type != "var_spec" or n.parent.parent != body.named_children[0]:
                continue
            typ, val = n.child_by_field_name("type"), _children(n.child_by_field_name("value"))
            if typ and len(val) == 1 and len(n.children_by_field_name("name")) == 1:
                bindings[_text(src, n.child_by_field_name("name"))] = (
                    n, _text(src, typ), _literal(src, val[0]))
        for call in nodes:
            if call.type != "call_expression":
                continue
            fn = call.child_by_field_name("function")
            args = _children(call.child_by_field_name("arguments"))
            label = f"{Path(path).name}:{_line(call)}:{_column(call)}"
            if fn.type == "identifier":
                name = _text(src, fn)
                if len(funcs.get(name, ())) != 1:
                    continue
                if any(u.parent.type != "call_expression" or
                       u.parent.child_by_field_name("function") != u for u in uses[name]):
                    continue
                target, signature = funcs[name][0]
                if not signature or len(signature[0]) != len(args):
                    continue
                edge = (target, [_literal(src, a) for a in args], f"{name} at {label}")
            elif fn.type == "selector_expression":
                name = _text(src, fn.child_by_field_name("operand"))
                if name not in bindings or any(n.type == "func_literal" for n in _walk(scope)):
                    continue
                decl, interface, binding = bindings[name]
                if decl.end_byte >= call.start_byte or any(
                    u.parent != decl and (u.parent.type != "selector_expression" or
                    u.parent.child_by_field_name("operand") != u) for u in uses[name]):
                    continue
                method = _text(src, fn.child_by_field_name("field"))
                desc = f"{interface}.{method} at {label}"
                if isinstance(binding, int):
                    if call == returned:
                        forwards[key] = (binding, interface, method, len(args), desc)
                    continue
                target = dispatch(interface, binding, method, len(args))
                if not target:
                    continue
                edge = (target, [], f"{desc} via {binding[0]}")
            else:
                continue
            calls.append((path, edge))
            if call == returned:
                forwards[key] = edge

    traces = defaultdict(set)
    for path, (target, args, desc) in calls:
        chain = [desc]
        for _ in range(5):
            if target in terminal:
                site = terminal[target]
                if site[0] != path or len(chain) > 1 or " via " in desc:
                    traces[site].add(" -> ".join(chain))
                break
            edge = forwards.get(target)
            if not edge:
                break
            if len(edge) == 5:
                index, interface, method, argc, desc = edge
                if index >= len(args) or not args[index]:
                    break
                target = dispatch(interface, args[index], method, argc)
                chain.append(f"{desc} via {args[index][0]}")
                args = []
            else:
                target, args, desc = edge
                chain.append(desc)
    for site, paths in traces.items():
        finding = findings[site]
        summary = "; ".join(sorted(paths)[:10])
        finding.inference = replace(finding.inference,
            evidence=f"{finding.inference.evidence} Go caller paths: {summary}.")


def attach_go_callers(sources, records, add):
    findings = {(f.filepath, f.line, f.col): f for f in records
                if f.match_type == "linked_call" and f.inference}
    folders = {Path(path).parent for path, _, _ in findings}
    folders.update(Path(p).parent for p, s in sources.items() if '"crypto"' in s or '"crypto/ed25519"' in s)
    packages = defaultdict(list)
    aliases = {}
    for path, source in sorted(sources.items()):
        folder = Path(path).parent
        if folder not in folders or path.endswith("_test.go"):
            continue
        if re.search(r"(?m)^\s*//\s*(?:go:build|\+build)\b", source):
            continue
        analyzer = GoRoleAnalyzer(source, path)
        root = analyzer.tree.root_node
        if root.has_error or not root.named_children:
            continue
        package = next((n for n in root.named_children if n.type == "package_clause"), None)
        if package and not any(n.type == "dot" for n in _walk(root)):
            aliases[id(analyzer.source)] = (path, {alias: pkg for pkg in ("crypto", "crypto/ed25519")
                for alias in analyzer._import_aliases(pkg)})
            packages[folder, _text(analyzer.source, package.named_children[0])].append(
                (path, analyzer.source, root))
    for files in packages.values():
        _package(files, findings, aliases, add)
