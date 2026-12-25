"""Bounded Go RSA role inference backed by a real Go syntax tree.

The resolver parses source with Tree-sitter's Go grammar and performs
same-function, forward-only data-flow tracking.  It deliberately abstains
when a key cannot be linked, an import alias is shadowed, syntax is malformed,
or more than one cryptographic role is observed.

This module never compiles, imports, or executes the target Go source.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from pqc_migration_tool.resolver.context_inference import InferenceResult
from pqc_migration_tool.schema.models import (
    ConfidenceLevel,
    CryptoOperation,
    CryptoRole,
)

try:
    from tree_sitter import Language, Node, Parser
    import tree_sitter_go
except ImportError:  # The report path must fail closed when the optional parser is absent.
    Language = Node = Parser = None  # type: ignore[assignment,misc]
    tree_sitter_go = None


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_IMPORT_SPEC = re.compile(
    r'^\s*(?:(?P<alias>[A-Za-z_][A-Za-z0-9_]*|\.)\s+)?"(?P<path>[^"]+)"\s*$'
)
_TYPED_RSA_PARAMETER = re.compile(
    r"\b(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s+\*?(?P<alias>[A-Za-z_][A-Za-z0-9_]*)\.(?P<kind>PrivateKey|PublicKey)\b"
)
_TYPED_RSA_FIELD = re.compile(
    r"^\s*(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s+\*?(?P<alias>[A-Za-z_][A-Za-z0-9_]*)\.(?P<kind>PrivateKey|PublicKey)\s*$"
)
_METHOD_RECEIVER = re.compile(
    r"^\(\s*(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s+\*?(?P<type>[A-Za-z_][A-Za-z0-9_]*)\s*\)$"
)


@dataclass(frozen=True)
class _Operation:
    result: InferenceResult
    key_name: str


def go_semantic_parser_available() -> bool:
    """Return whether the runtime contains the pinned Go grammar dependency."""

    return Parser is not None and Language is not None and tree_sitter_go is not None


def _text(source: bytes, node: "Node") -> str:
    return source[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


def _walk(node: "Node", *, skip_nested_functions: bool = False) -> Iterable["Node"]:
    yield node
    for child in node.named_children:
        if skip_nested_functions and child.type in {
            "function_declaration", "method_declaration", "func_literal"
        }:
            continue
        yield from _walk(child, skip_nested_functions=skip_nested_functions)


def _line(node: "Node") -> int:
    return node.start_point[0] + 1


def _column(node: "Node") -> int:
    return node.start_point[1]


def _identifier(text: str) -> str | None:
    value = text.strip().lstrip("&*").strip()
    return value if _IDENTIFIER.fullmatch(value) else None


def _root_identifier(text: str) -> str | None:
    value = text.strip().lstrip("&*").strip()
    match = re.match(r"([A-Za-z_][A-Za-z0-9_]*)", value)
    return match.group(1) if match else None


def _key_reference(text: str) -> str | None:
    """Accept only a bare key or one direct receiver field, not arbitrary chains."""
    value = text.strip().lstrip("&*").strip()
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?", value):
        return value
    return None


def _call_parts(source: bytes, call: "Node") -> tuple[str, list[str]]:
    function = call.child_by_field_name("function")
    arguments = call.child_by_field_name("arguments")
    if function is None or arguments is None:
        return "", []
    args = [_text(source, child).strip() for child in arguments.named_children]
    return _text(source, function).strip(), args


def _assignment_parts(source: bytes, node: "Node") -> tuple[list[str], list[str]]:
    left = node.child_by_field_name("left")
    right = node.child_by_field_name("right")
    if left is None or right is None:
        return [], []
    left_values = [
        _text(source, child).strip() for child in left.named_children
    ] or [_text(source, left).strip()]
    right_values = [
        _text(source, child).strip() for child in right.named_children
    ] or [_text(source, right).strip()]
    return left_values, right_values


class GoRoleAnalyzer:
    """Infer bounded RSA roles using Go CST nodes and same-scope data flow."""

    def __init__(self, source_code: str, filename: str = "<unknown>") -> None:
        if not go_semantic_parser_available():
            raise RuntimeError(
                "Go semantic parser unavailable; install tree-sitter and tree-sitter-go."
            )
        self.filename = filename
        self.source = source_code.encode("utf-8")
        language = Language(tree_sitter_go.language())
        self.tree = Parser(language).parse(self.source)

    def _import_aliases(self, path: str) -> set[str]:
        aliases: set[str] = set()
        for node in _walk(self.tree.root_node):
            if node.type != "import_spec":
                continue
            match = _IMPORT_SPEC.match(_text(self.source, node))
            if not match or match.group("path") != path:
                continue
            alias = match.group("alias") or path.rsplit("/", 1)[-1]
            if alias not in {"_", "."}:
                aliases.add(alias)
        return aliases

    def infer_ecdsa_operations(self) -> list[InferenceResult]:
        """Identify direct standard-library calls, without inferring key provenance."""
        root = self.tree.root_node
        if root.has_error:
            return []
        aliases = self._import_aliases("crypto/ecdsa")
        signatures = {
            "Sign": (3, CryptoOperation.SIGN),
            "SignASN1": (3, CryptoOperation.SIGN),
            "Verify": (4, CryptoOperation.VERIFY),
            "VerifyASN1": (3, CryptoOperation.VERIFY),
        }
        results = []
        for scope in root.named_children:
            if scope.type not in {"function_declaration", "method_declaration"}:
                continue
            # A binding anywhere in this function makes the alias ambiguous.
            # Skip nested closures until their captured names are resolved.
            active = aliases.copy()
            calls = []
            for node in _walk(scope, skip_nested_functions=True):
                if node.type == "call_expression":
                    calls.append(node)
                elif node.type in {"identifier", "type_identifier"}:
                    if node.parent.type not in {"selector_expression", "qualified_type"}:
                        active.discard(_text(self.source, node))
            for call in calls:
                function = call.child_by_field_name("function")
                if function.type != "selector_expression":
                    continue
                alias = _text(self.source, function.child_by_field_name("operand"))
                method = _text(self.source, function.child_by_field_name("field"))
                if alias not in active or method not in signatures:
                    continue
                arity, operation = signatures[method]
                arguments = call.child_by_field_name("arguments")
                if sum(arg.type != "comment" for arg in arguments.named_children) != arity:
                    continue
                line = _line(call)
                results.append(InferenceResult(
                    role=CryptoRole.SIGNATURE,
                    operation=operation,
                    confidence=ConfidenceLevel.DIRECT,
                    evidence=f"Line {line}: {alias}.{method} resolves to crypto/ecdsa.{method}.",
                    evidence_line=line,
                    evidence_col=_column(call),
                    call_text=f"{alias}.{method}()",
                ))
        return results

    def wrapper_callers(self, operations):
        """Link one-hop local forwarding functions without duplicating operations."""
        from collections import Counter, defaultdict

        root = self.tree.root_node
        if root.has_error or not operations:
            return {}
        sites = {(r.evidence_line, r.evidence_col) for _, r in operations}
        functions = [n for n in root.named_children if n.type == "function_declaration"]
        names = Counter(_text(self.source, f.child_by_field_name("name")) for f in functions)
        wrappers = {}
        for f in functions:
            name = _text(self.source, f.child_by_field_name("name"))
            body = f.child_by_field_name("body")
            if names[name] != 1 or not body or f.child_by_field_name("type_parameters"):
                continue
            # Accept only a single return of a directly resolved call.
            node = body
            while node.type in {"block", "statement_list", "return_statement", "expression_list"}:
                children = [c for c in node.named_children if c.type != "comment"]
                if len(children) != 1:
                    break
                node = children[0]
            site = (_line(node), _column(node))
            if node.type == "call_expression" and site in sites:
                wrappers[name] = site

        callers = defaultdict(list)
        if not wrappers:
            return callers
        for scope in root.named_children:
            if scope.type not in {"function_declaration", "method_declaration"}:
                continue
            blocked, calls = set(), []
            for n in _walk(scope, skip_nested_functions=True):
                if n.type not in {"identifier", "type_identifier"}:
                    continue
                name = _text(self.source, n)
                if name not in wrappers:
                    continue
                if n.parent.type == "call_expression" and n.parent.child_by_field_name("function") == n:
                    calls.append((name, _line(n), _column(n)))
                else:
                    # Parameters, declarations and other ambiguous bindings.
                    blocked.add(name)
            for name, line, col in calls:
                if name not in blocked:
                    callers[wrappers[name]].append(f"{name} at {line}:{col}")
        return callers

    def _cert_helper(self, call, active):
        """Link a direct call to a same-file typed certificate reader."""
        decl = call.parent.parent
        if decl.type!="short_var_declaration" or decl.parent.type!="statement_list":
            return
        name = _text(self.source,decl.child_by_field_name("left").named_children[0])
        if name=="_":
            return
        for stmt in decl.parent.named_children:
            if stmt.start_byte<=decl.start_byte:
                continue
            for n in _walk(stmt):
                if n.type!="identifier" or _text(self.source,n)!=name:
                    continue
                if n.parent.type!="argument_list" or n.parent.named_children!=[n]:
                    return
                fn,_ = _call_parts(self.source,n.parent.parent)
                defs = [d for d in self.tree.root_node.named_children if d.type=="function_declaration"
                        and _text(self.source,d.child_by_field_name("name"))==fn]
                if len(defs)!=1:
                    return
                scope=decl
                while scope and scope.type not in {"function_declaration","method_declaration"}:
                    scope=scope.parent
                if not scope or any(x.type=="identifier" and _text(self.source,x)==fn
                                    and x.parent.type!="call_expression" for x in _walk(scope)):
                    return
                params=defs[0].child_by_field_name("parameters").named_children
                body=defs[0].child_by_field_name("body")
                if not body or len(params)!=1 or not params[0].child_by_field_name("name"):
                    return
                kind=_text(self.source,params[0].child_by_field_name("type"))
                if kind not in {"*"+a+".Certificate" for a,p in active.items() if p=="crypto/x509"}:
                    return
                var=_text(self.source,params[0].child_by_field_name("name"))
                for x in _walk(body):
                    if x.type=="func_literal":
                        return
                    if x.type=="identifier" and _text(self.source,x)==var:
                        if x.parent.type=="selector_expression" and _text(self.source,x.parent).split(".")[-1] in {
                                "Subject","Issuer","IsCA","Verify","VerifyHostname","CheckSignatureFrom","DNSNames"}:
                            return f"{fn} at line {_line(n)} reads {_text(self.source,x.parent)} at line {_line(x)}"
                        return
                return

    def _parsed_signer(self, call, active):
        """Only a direct signer argument to a known certificate creation API."""
        stmt = call.parent.parent
        if stmt.type != "short_var_declaration" or stmt.parent.type != "statement_list":
            return
        lhs = stmt.child_by_field_name("left").named_children
        if len(lhs) != 2 or lhs[0].type != "identifier":
            return
        name = _text(self.source, lhs[0])
        if name == "_":
            return
        use = stmt.next_named_sibling
        while use:
            for n in _walk(use):
                if n.type != "identifier" or _text(self.source, n) != name:
                    continue
                if n.parent.type != "argument_list":
                    return
                target = n.parent.parent
                if target.type != "call_expression":
                    return
                cur = target
                while cur != use:
                    if cur.type == "func_literal":
                        return
                    cur = cur.parent
                fn, args = _call_parts(self.source, target)
                alias, _, method = fn.partition(".")
                arity = {"CreateCertificate": 5, "CreateCertificateRequest": 3,
                         "CreateRevocationList": 4}.get(method)
                if (active.get(alias) == "crypto/x509" and arity == len(args)
                        and n.parent.named_children[-1] == n):
                    return f"{fn} signer argument at line {_line(n)}"
                return
            use = use.next_named_sibling

    def _certificate_origin(self, call, active):
        """Recognize issuance followed by parsing the same unescaped DER bytes."""
        args = call.child_by_field_name("arguments").named_children
        decl = call.parent.parent
        if len(args)!=1 or args[0].type!="identifier" or decl.type not in {
            "short_var_declaration", "assignment_statement"
        } or decl.parent.type != "statement_list":
            return
        name = _text(self.source, args[0])
        if name=="_" or decl.child_by_field_name("right").named_children != [call]:
            return
        prev = decl.prev_named_sibling
        while prev:
            if any(n.type=="identifier" and _text(self.source,n)==name for n in _walk(prev)):
                if prev.type!="short_var_declaration":
                    return
                lhs = prev.child_by_field_name("left").named_children
                rhs = prev.child_by_field_name("right").named_children
                if len(lhs)!=2 or _text(self.source,lhs[0])!=name or len(rhs)!=1 or rhs[0].type!="call_expression":
                    return
                fn, params = _call_parts(self.source, rhs[0])
                alias, _, method = fn.partition(".")
                if active.get(alias)=="crypto/x509" and method=="CreateCertificate" and len(params)==5:
                    return f"certificate issuance from {fn} at line {_line(rhs[0])}"
                return
            prev = prev.prev_named_sibling

    def _certificate_use(self, call, active):
        """Trace a local certificate to an identity, chain or issuance use.

        This describes certificate handling only. Never infer how its key is used.
        """
        decl = call.parent.parent
        if decl.type not in {"short_var_declaration", "assignment_statement"}:
            return
        lhs = decl.child_by_field_name("left")
        rhs = decl.child_by_field_name("right")
        if not lhs or not rhs or rhs.named_children != [call] or len(lhs.named_children) != 2:
            return
        dest = lhs.named_children[0]
        name = _text(self.source, dest)
        if dest.type != "identifier" or name == "_" or decl.parent.type != "statement_list":
            return
        fields = {
            "Subject", "Issuer", "SerialNumber", "DNSNames", "EmailAddresses",
            "IPAddresses", "URIs", "IsCA", "NotBefore", "NotAfter", "SubjectKeyId",
            "AuthorityKeyId", "KeyUsage", "ExtKeyUsage", "Extensions", "Policies",
            "CRLDistributionPoints", "OCSPServer", "RawIssuer", "RawSubject",
            "Verify", "VerifyHostname", "CheckSignatureFrom", "Equal", "SignatureAlgorithm",
            "PublicKeyAlgorithm", "PermittedDNSDomains", "UnhandledCriticalExtensions", "CheckSignature", "CheckCRLSignature",
            "PermittedIPRanges", "ExcludedIPRanges", "ExcludedDNSDomains", "PolicyIdentifiers",
            "BasicConstraintsValid", "MaxPathLen", "MaxPathLenZero", "Signature", "RawSubjectPublicKeyInfo",
        }
        def text(n):
            return _text(self.source, n)

        def chain_append(n, args):
            if len(args)!=2 or args[1]!=n or args[0].type!="identifier":
                return False
            chain = text(args[0])
            if chain in {"_",name,"append"}:
                return False
            scope = decl
            while scope and scope.type not in {"function_declaration","method_declaration","func_literal"}:
                scope = scope.parent
            if not scope:
                return False
            allowed = {"[]*"+a+".Certificate" for a,p in active.items() if p=="crypto/x509"}
            bindings = []
            for x in _walk(scope, skip_nested_functions=True):
                if x.start_byte>=n.start_byte:
                    continue
                if x.type=="identifier" and text(x)=="append" and x.parent.type!="call_expression":
                    return False
                if x.type in {"var_spec","parameter_declaration"}:
                    if any(text(y)==chain for y in x.children_by_field_name("name")):
                        kind=x.child_by_field_name("type")
                        bindings.append((x,text(kind) if kind else ""))
                elif x.type in {"short_var_declaration","range_clause","receive_statement","type_switch_statement"}:
                    lhs=x.child_by_field_name("left") or x.child_by_field_name("alias")
                    if lhs and any(text(y)==chain for y in lhs.named_children):
                        rhs=x.child_by_field_name("right")
                        value=rhs.named_children[0] if rhs and len(rhs.named_children)==1 else None
                        kind=value.child_by_field_name("type") if value and value.type=="composite_literal" else None
                        bindings.append((x,text(kind) if kind else ""))
            if len(bindings)!=1 or bindings[0][1] not in allowed:
                return False
            bound=bindings[0][0]
            if bound.type=="parameter_declaration":
                return bound.parent.parent==scope
            owner=bound
            while owner and owner.type!="statement_list":
                owner=owner.parent
            return bool(owner and owner.end_byte>n.end_byte)

        def consumer(n):
            parent = n.parent
            if parent.type == "selector_expression" and parent.child_by_field_name("operand") == n:
                field = text(parent.child_by_field_name("field"))
                if field == "Raw" and parent.parent.type == "argument_list":
                    target = parent.parent.parent.child_by_field_name("function")
                    if target:
                        alias, _, method = text(target).partition(".")
                        if active.get(alias) == "bytes" and method == "Equal":
                            return "certificate DER equality"
                if field=="Raw" and parent.parent.type=="literal_element":
                    pair=parent.parent.parent
                    if pair.type=="keyed_element" and text(pair.named_children[0])=="Bytes":
                        obj=pair.parent.parent
                        if obj.type=="composite_literal" and text(obj.child_by_field_name("type")) in {
                                a+".Block" for a,p in active.items() if p=="encoding/pem"}:
                            labels=[text(t.named_children[-1]) for t in pair.parent.named_children
                                    if t.type=="keyed_element" and text(t.named_children[0])=="Type"]
                            if labels==['"CERTIFICATE"']:
                                return "certificate DER in PEM block"
                if field in fields:
                    return "certificate." + field
            if parent.type == "argument_list":
                fun = parent.parent.child_by_field_name("function")
                if not fun:
                    return
                pkg, _, method = text(fun).partition(".")
                args = [a for a in parent.named_children if a.type != "comment"]
                if text(fun)=="append" and chain_append(n,args):
                    return "append to typed X.509 certificate chain"
                if active.get(pkg) == "crypto/x509" and method == "CreateCertificate" and len(args)==5 and n in args[1:3]:
                    return text(fun) + (" parent" if n == args[2] else " template")
                if active.get(pkg) == "golang.org/x/crypto/ocsp" and method == "CreateResponse" and len(args)==4 and n in args[:2]:
                    return "OCSP issuer/responder certificate"
                if method in {"AddCert", "CheckSignatureFrom"} and args == [n]:
                    # Require a known receiver, not a user method with the same name.
                    if pkg in receivers and method == receivers[pkg]:
                        return method
            if parent.type=="literal_element" and parent.parent.type=="keyed_element":
                pair = parent.parent
                lit = pair.parent.parent
                if lit.type=="composite_literal" and text(pair.named_children[0])=="Leaf" and pair.named_children[-1]==parent:
                    kind = lit.child_by_field_name("type")
                    if kind and any(text(kind)==a+".Certificate" for a,p in active.items() if p=="crypto/tls"):
                        return "TLS leaf certificate"
            if parent.type == "literal_element" and parent.parent.type == "literal_value":
                lit = parent.parent.parent
                if lit.type == "composite_literal":
                    kind = lit.child_by_field_name("type")
                    if kind and any(text(kind) == "[]*"+a+".Certificate" for a,p in active.items() if p=="crypto/x509"):
                        return "X.509 certificate chain literal"

        receivers = {}
        for stmt in decl.parent.named_children:
            if stmt.type in {"short_var_declaration", "assignment_statement"}:
                left, right = stmt.child_by_field_name("left"),stmt.child_by_field_name("right")
                for var in left.named_children:
                    receivers.pop(text(var), None)
                if len(right.named_children)==1 and right.named_children[0].type=="call_expression":
                    fn,params = _call_parts(self.source,right.named_children[0])
                    alias,_,method = fn.partition(".")
                    if active.get(alias)=="crypto/x509" and (method,len(params)) in {("NewCertPool",0),("ParseCertificate",1)}:
                        receivers[text(left.named_children[0])] = "AddCert" if method=="NewCertPool" else "CheckSignatureFrom"
            if stmt.start_byte <= decl.start_byte:
                continue
            for n in _walk(stmt):
                if n.type == "func_literal" and any(x.type=="identifier" and text(x)==name for x in _walk(n)):
                    return
                if n.type in {"short_var_declaration", "assignment_statement", "range_clause",
                              "receive_statement", "type_switch_statement", "var_spec"}:
                    left = n.child_by_field_name("left") or n.child_by_field_name("alias")
                    bound = left.named_children if left else n.children_by_field_name("name")
                    for var in bound:
                        if text(var) == name:
                            return
                        if n != stmt:
                            receivers.pop(text(var), None)
                if n.type != "identifier":
                    continue
                if text(n) != name:
                    continue
                if n.parent.type in {"var_spec","type_switch_statement","parameter_declaration","unary_expression"}:
                    return
                reason = consumer(n)
                if reason:
                    return f"{reason} at line {_line(n)}"

    def additional_operations(self):
        """Recognize direct package calls, typed receivers and guarded crypto.Signer dispatch."""
        if self.tree.root_node.has_error:
            return
        packages = {alias: path for path in ("crypto", "crypto/ed25519", "crypto/ecdh", "crypto/x509", "crypto/tls", "bytes", "encoding/pem", "crypto/ecdsa", "crypto/rsa", "crypto/aes",
                                                      "github.com/tink-crypto/tink-go/v2/kwp/subtle", "golang.org/x/crypto/ocsp")
                    for alias in self._import_aliases(path)}
        for scope in self.tree.root_node.named_children:
            if scope.type not in {"function_declaration", "method_declaration"}:
                continue
            nodes = list(_walk(scope, skip_nested_functions=True))
            active = packages.copy()
            for node in nodes:
                if node.type in {"identifier", "type_identifier"} and node.parent.type not in {
                    "selector_expression", "qualified_type"
                }:
                    active.pop(_text(self.source, node), None)
            typed = {}
            for node in nodes:
                if node.type not in {"parameter_declaration", "var_spec"}:
                    continue
                kind = node.child_by_field_name("type")
                name = node.child_by_field_name("name")
                if not kind or not name:
                    continue
                alias, _, key_type = _text(self.source, kind).lstrip("*").partition(".")
                typed[_text(self.source, name)] = (active.get(alias), key_type)
            for call in nodes:
                if call.type != "call_expression":
                    continue
                fn, args = _call_parts(self.source, call)
                receiver, _, method = fn.partition(".")
                package = active.get(receiver)
                role = CryptoRole.SIGNATURE
                confidence = ConfidenceLevel.DIRECT
                evidence = fn
                if package == "crypto/ed25519" and (method, len(args)) in {
                    ("Verify", 3), ("VerifyWithOptions", 4), ("Sign", 2)
                }:
                    operation = CryptoOperation.SIGN if method == "Sign" else CryptoOperation.VERIFY
                elif package == "crypto/x509" and method in {
                    "ParseCertificate", "ParseCertificates", "ParsePKIXPublicKey", "ParsePKCS8PrivateKey",
                    "ParsePKCS1PrivateKey", "ParsePKCS1PublicKey", "ParseECPrivateKey"
                } and len(args) == 1:
                    operation, role = CryptoOperation.PARSE, CryptoRole.UNKNOWN
                    if method == "ParseCertificate":
                        proof = self._certificate_use(call, active) or self._certificate_origin(call, active) or self._cert_helper(call, active)
                        if proof:
                            role, confidence = CryptoRole.CERTIFICATE_IDENTITY, ConfidenceLevel.INFERRED
                            evidence += " via " + proof
                    elif method in {"ParsePKCS1PrivateKey", "ParsePKCS8PrivateKey", "ParseECPrivateKey"}:
                        proof = self._parsed_signer(call, active)
                        if proof:
                            role, confidence = CryptoRole.SIGNATURE, ConfidenceLevel.INFERRED
                            evidence += " via " + proof
                    if role==CryptoRole.UNKNOWN:
                        from .go_consumer_paths import trace
                        linked=trace(self.tree.root_node,call,method,active)
                        if linked:
                            role,proof=linked
                            confidence=ConfidenceLevel.INFERRED
                            evidence+=" via "+proof
                elif receiver in typed:
                    package, kind = typed[receiver]
                    before = [n for n in nodes if n.start_byte < call.start_byte]
                    if any(n.type in {"short_var_declaration", "range_clause", "type_switch_statement"}
                           and receiver in _assignment_parts(self.source, n)[0] for n in before):
                        continue
                    if sum(n.type in {"parameter_declaration", "var_spec"} and
                           any(c.type == "identifier" and _text(self.source, c) == receiver
                               for c in n.named_children) for n in nodes) != 1:
                        continue
                    if (package, kind, method, len(args)) == ("crypto/ecdh", "PrivateKey", "ECDH", 1):
                        operation, role = CryptoOperation.EXCHANGE, CryptoRole.KEY_ESTABLISHMENT
                    elif (package, kind, method, len(args)) == ("crypto/ed25519", "PrivateKey", "Sign", 3):
                        operation = CryptoOperation.SIGN
                    elif (package, kind, method, len(args)) == ("crypto", "Signer", "Sign", 3):
                        # Require a preceding sibling guard with an unconditional rejection.
                        statement = call
                        while statement.parent and statement.parent.type != "statement_list":
                            statement = statement.parent
                        guard = statement.prev_named_sibling
                        while guard and guard.type == "comment":
                            guard = guard.prev_named_sibling
                        if not guard or guard.type != "if_statement":
                            continue
                        match = re.fullmatch(
                            r"if\s+_,\s*(\w+)\s*:=\s*" + re.escape(receiver) +
                            r"\.Public\(\)\.\((\w+)\.PublicKey\);\s*!\1\s*\{\s*return\s+[^{};]+\s*\}",
                            _text(self.source, guard))
                        if not match or active.get(match[2]) != "crypto/ed25519":
                            continue
                        package, operation = "crypto/ed25519", CryptoOperation.SIGN
                        confidence = ConfidenceLevel.INFERRED
                        evidence += f" follows a public-key type guard at line {_line(guard)}"
                    else:
                        continue
                else:
                    continue
                yield package, InferenceResult(
                    role=role, operation=operation, confidence=confidence,
                    evidence=f"Line {_line(call)}: {evidence} resolves to {package}.",
                    evidence_line=_line(call), evidence_col=_column(call), call_text=fn+"()")

    def _cipher_helpers(self, scopes: list["Node"]) -> dict[str, int]:
        """Index direct same-file functions returning an AES cipher for a parameter."""
        aliases = self._import_aliases("crypto/aes")
        helpers = {}
        for scope in scopes:
            if scope.type != "function_declaration":
                continue
            name = scope.child_by_field_name("name")
            params = scope.child_by_field_name("parameters")
            body = scope.child_by_field_name("body")
            if not name or not params or not body:
                continue
            declaration = re.fullmatch(
                r"\(\s*([A-Za-z_]\w*)\s+\[\]byte\s*\)", _text(self.source, params)
            )
            if not declaration:
                continue
            key = declaration.group(1)
            match = re.fullmatch(
                r"\{\s*return\s+([A-Za-z_]\w*)\.NewCipher\(\s*"
                + re.escape(key) + r"\s*\)\s*;?\s*\}", _text(self.source, body)
            )
            if match and match.group(1) in aliases - {key}:
                helpers[_text(self.source, name)] = _line(body)
        return helpers

    def _cipher_key_evidence(
        self, scope: "Node", helpers: dict[str, int], rsa_aliases: set[str]
    ) -> dict[int, str]:
        """Link adjacent, straight-line RSA and concrete cipher operations."""
        body = scope.child_by_field_name("body")
        if not body or not helpers:
            return {}
        statements = next((n for n in body.named_children if n.type == "statement_list"), None)
        if not statements:
            return {}
        # Treat references outside a direct call as possible shadowing or aliasing.
        allowed = set(helpers) | rsa_aliases
        for node in _walk(scope, skip_nested_functions=True):
            if node.type == "identifier" and _text(self.source, node) in allowed:
                parent = node.parent
                if parent and (
                    (parent.type == "call_expression" and parent.child_by_field_name("function") == node)
                    or (parent.type == "selector_expression" and parent.child_by_field_name("operand") == node)
                ):
                    continue
                allowed.discard(_text(self.source, node))

        calls = []
        for stmt in statements.named_children:
            if stmt.type not in {"short_var_declaration", "expression_statement"}:
                calls.append(None)
                continue
            right = stmt.child_by_field_name("right")
            children = right.named_children if right else stmt.named_children
            call = children[0] if len(children) == 1 else None
            if call and call.type == "call_expression":
                fn, args = _call_parts(self.source, call)
                lhs, _ = _assignment_parts(self.source, stmt)
                calls.append((call, fn, args, lhs))
            else:
                calls.append(None)

        evidence = {}
        for first, second in zip(calls, calls[1:]):
            if not first or not second:
                continue
            call, fn, args, lhs = first
            next_call, next_fn, next_args, _ = second
            if next_fn in helpers and next_fn in allowed and len(next_args) == 1:
                alias, _, method = fn.partition(".")
                if alias in rsa_aliases & allowed and method == "DecryptOAEP" and len(args) == 5:
                    if len(lhs) == 2 and _IDENTIFIER.fullmatch(lhs[0]) and lhs[0] == next_args[0] and lhs[0] != "_":
                        evidence[call.start_byte] = (
                            f"Line {_line(next_call)} passes the recovered key to {next_fn} "
                            f"(AES cipher construction at line {helpers[next_fn]})."
                        )
            if fn in helpers and fn in allowed and len(args) == 1:
                alias, _, method = next_fn.partition(".")
                layout = {"EncryptOAEP": (3, 5), "EncryptPKCS1v15": (2, 3)}.get(method)
                if alias in rsa_aliases & allowed and layout and len(next_args) == layout[1]:
                    key = args[0]
                    if _IDENTIFIER.fullmatch(key) and key not in lhs and key == next_args[layout[0]]:
                        evidence[next_call.start_byte] = (
                            f"Line {_line(call)} passes the same key to {fn} "
                            f"(AES cipher construction at line {helpers[fn]})."
                        )
        return evidence

    def _scope_nodes(self, scope: "Node") -> list["Node"]:
        nodes = list(_walk(scope, skip_nested_functions=True))
        return sorted(nodes, key=lambda node: (node.start_byte, node.end_byte))

    def _typed_parameters(
        self, scope: "Node", rsa_aliases: set[str]
    ) -> tuple[dict[str, int], dict[str, int]]:
        private_keys: dict[str, int] = {}
        public_keys: dict[str, int] = {}
        parameters = scope.child_by_field_name("parameters")
        if parameters is None:
            return private_keys, public_keys
        for match in _TYPED_RSA_PARAMETER.finditer(_text(self.source, parameters)):
            if match.group("alias") not in rsa_aliases:
                continue
            target = private_keys if match.group("kind") == "PrivateKey" else public_keys
            target[match.group("name")] = _line(scope)
        return private_keys, public_keys

    def _typed_struct_fields(self, rsa_aliases: set[str]) -> dict[str, dict[str, str]]:
        """Resolve direct RSA key fields declared in a same-file named struct."""
        structs: dict[str, dict[str, str]] = {}
        for node in _walk(self.tree.root_node):
            if node.type != "type_spec":
                continue
            children = node.named_children
            if len(children) != 2 or children[0].type != "type_identifier" or children[1].type != "struct_type":
                continue
            fields: dict[str, str] = {}
            for field in _walk(children[1]):
                if field.type != "field_declaration":
                    continue
                match = _TYPED_RSA_FIELD.fullmatch(_text(self.source, field))
                if match and match.group("alias") in rsa_aliases:
                    fields[match.group("name")] = match.group("kind")
            if fields:
                structs[_text(self.source, children[0])] = fields
        return structs

    @staticmethod
    def _package_call(function: str) -> tuple[str, str] | None:
        if "." not in function:
            return None
        alias, method = function.split(".", 1)
        return alias, method

    def _analyze_scope(
        self, scope: "Node", rsa_aliases: set[str],
        struct_fields: dict[str, dict[str, str]],
        cipher_helpers: dict[str, int],
    ) -> list[_Operation]:
        private_keys, public_keys = self._typed_parameters(scope, rsa_aliases)
        if scope.type == "method_declaration":
            receiver = scope.child_by_field_name("receiver")
            match = _METHOD_RECEIVER.fullmatch(_text(self.source, receiver)) if receiver else None
            if match:
                for field_name, kind in struct_fields.get(match.group("type"), {}).items():
                    target = private_keys if kind == "PrivateKey" else public_keys
                    target[f"{match.group('name')}.{field_name}"] = _line(scope)
        byte_buffers: dict[str, int] = {}
        session_secrets: dict[str, int] = {}
        shadowed_aliases: set[str] = set()
        for field in ("parameters", "receiver", "result"):
            declaration = scope.child_by_field_name(field)
            if declaration and declaration.type == "parameter_list":
                for parameter in declaration.named_children:
                    for name in parameter.children_by_field_name("name"):
                        if (identifier := _text(self.source, name)) in rsa_aliases:
                            shadowed_aliases.add(identifier)
        local_rsa_types: dict[str, str] = {}
        operations: list[_Operation] = []
        cipher_evidence = self._cipher_key_evidence(scope, cipher_helpers, rsa_aliases)

        nodes = self._scope_nodes(scope)
        body = scope.child_by_field_name("body")
        for node in nodes:
            line = _line(node)

            if node.type in {"var_spec", "const_spec"}:
                names = node.children_by_field_name("name")
                for name in names:
                    identifier = _text(self.source, name)
                    local_rsa_types.pop(identifier, None)
                    if identifier in rsa_aliases:
                        shadowed_aliases.add(identifier)
                declaration = node.parent
                statements = declaration.parent if declaration else None
                if node.type == "var_spec" and len(names) == 1 and statements and statements.parent == body:
                    match = _TYPED_RSA_FIELD.fullmatch(_text(self.source, node))
                    if match and match.group("alias") in rsa_aliases - shadowed_aliases:
                        # A Go assignment cannot change a declared local's static type.
                        local_rsa_types[match.group("name")] = match.group("kind")

            if node.type in {"range_clause", "type_switch_statement", "receive_statement"}:
                bindings = node.child_by_field_name("alias" if node.type == "type_switch_statement" else "left")
                if bindings and any(child.type == ":=" for child in node.children):
                    for name in bindings.named_children:
                        identifier = _text(self.source, name)
                        local_rsa_types.pop(identifier, None)
                        if identifier in rsa_aliases:
                            shadowed_aliases.add(identifier)

            if node.type in {"short_var_declaration", "assignment_statement"}:
                left_values, right_values = _assignment_parts(self.source, node)
                left_names = [name for value in left_values if (name := _identifier(value))]
                left_refs = [ref for value in left_values if (ref := _key_reference(value))]
                if node.type == "short_var_declaration":
                    shadowed_aliases.update(set(left_names) & rsa_aliases)
                    for name in left_names:
                        local_rsa_types.pop(name, None)

                # A later write invalidates earlier identity or secret evidence.
                # Re-establish tracking below only for a recognized new value.
                for name in left_refs:
                    for tracked in list(private_keys) + list(public_keys):
                        if tracked == name or tracked.startswith(name + "."):
                            private_keys.pop(tracked, None)
                            public_keys.pop(tracked, None)
                    byte_buffers.pop(name, None)
                    session_secrets.pop(name, None)

                if not left_names or not right_values:
                    continue
                first_name = left_names[0]
                first_value = right_values[0]

                make_match = re.fullmatch(r"make\s*\(\s*\[\s*\]byte\s*,.*\)", first_value, re.DOTALL)
                if make_match:
                    byte_buffers[first_name] = line

                if re.fullmatch(r"&?\s*[A-Za-z_][A-Za-z0-9_]*\.PublicKey", first_value):
                    base = _root_identifier(first_value)
                    if base in private_keys:
                        public_keys[first_name] = line

                for alias in rsa_aliases - shadowed_aliases:
                    if re.match(rf"^{re.escape(alias)}\.Generate(?:MultiPrime)?Key\s*\(", first_value):
                        private_keys[first_name] = line

            if node.type != "call_expression":
                continue

            function, args = _call_parts(self.source, node)
            if not function:
                continue

            # Securely filled local byte buffers are eligible session-secret evidence.
            if function.endswith("rand.Read") and args:
                buffer_name = _identifier(args[0])
                if buffer_name in byte_buffers:
                    session_secrets[buffer_name] = line
                continue
            if function.endswith("io.ReadFull") and len(args) >= 2 and "rand.Reader" in args[0]:
                buffer_name = _identifier(args[1])
                if buffer_name in byte_buffers:
                    session_secrets[buffer_name] = line
                continue

            package_call = self._package_call(function)
            if package_call is not None:
                alias, method = package_call
                is_rsa_package = alias in rsa_aliases and alias not in shadowed_aliases

                if is_rsa_package and method in {"GenerateKey", "GenerateMultiPrimeKey"}:
                    operations.append(_Operation(InferenceResult(
                        role=CryptoRole.UNKNOWN,
                        operation=CryptoOperation.GENERATE,
                        confidence=ConfidenceLevel.AMBIGUOUS,
                        evidence=(
                            f"Line {line}: {function} generates an RSA key; "
                            "the key's application role is unresolved at this call."
                        ),
                        evidence_line=line,
                        evidence_col=_column(node),
                        call_text=f"{function}()",
                    ), "<generated-key>"))
                    continue

                if is_rsa_package and method in {"SignPKCS1v15", "SignPSS"} and len(args) >= 2:
                    key_name = _key_reference(args[1])
                    if key_name in private_keys or local_rsa_types.get(key_name) == "PrivateKey":
                        operations.append(_Operation(InferenceResult(
                            role=CryptoRole.SIGNATURE,
                            operation=CryptoOperation.SIGN,
                            confidence=ConfidenceLevel.DIRECT,
                            evidence=f"Line {line}: {function} consumes tracked RSA private key '{key_name}'.",
                            evidence_line=line,
                            evidence_col=_column(node),
                            call_text=f"{function}()",
                        ), key_name))
                    continue

                if is_rsa_package and method in {"VerifyPKCS1v15", "VerifyPSS"} and args:
                    key_name = _key_reference(args[0])
                    if key_name in public_keys or key_name in private_keys or local_rsa_types.get(key_name) == "PublicKey":
                        operations.append(_Operation(InferenceResult(
                            role=CryptoRole.SIGNATURE,
                            operation=CryptoOperation.VERIFY,
                            confidence=ConfidenceLevel.DIRECT,
                            evidence=f"Line {line}: {function} consumes tracked RSA public key '{key_name}'.",
                            evidence_line=line,
                            evidence_col=_column(node),
                            call_text=f"{function}()",
                        ), key_name))
                    continue

                encrypt_indexes = {
                    "EncryptOAEP": (2, 3),
                    "EncryptPKCS1v15": (1, 2),
                }
                if is_rsa_package and method in encrypt_indexes:
                    key_index, plaintext_index = encrypt_indexes[method]
                    if len(args) <= plaintext_index:
                        continue
                    key_name = _key_reference(args[key_index])
                    plaintext = _identifier(args[plaintext_index])
                    tracked_public = (
                        key_name in public_keys or key_name in private_keys
                        or bool(key_name and key_name.endswith(".PublicKey")
                                and key_name.split(".")[0] in private_keys)
                    )
                    if not tracked_public:
                        continue
                    if node.start_byte in cipher_evidence:
                        result = InferenceResult(
                            role=CryptoRole.KEY_TRANSPORT,
                            operation=CryptoOperation.ENCRYPT,
                            confidence=ConfidenceLevel.INFERRED,
                            evidence=f"Line {line}: {function} wraps cipher key material. {cipher_evidence[node.start_byte]}",
                            evidence_line=line,
                            evidence_col=_column(node),
                            call_text=f"{function}()",
                        )
                    elif plaintext in session_secrets:
                        result = InferenceResult(
                            role=CryptoRole.KEY_TRANSPORT,
                            operation=CryptoOperation.ENCRYPT,
                            confidence=ConfidenceLevel.DIRECT,
                            evidence=(
                                f"Line {line}: {function} encrypts tracked session secret "
                                f"'{plaintext}' filled from crypto/rand on line {session_secrets[plaintext]}."
                            ),
                            evidence_line=line,
                            evidence_col=_column(node),
                            call_text=f"{function}()",
                        )
                    else:
                        result = InferenceResult(
                            role=CryptoRole.UNKNOWN,
                            operation=CryptoOperation.ENCRYPT,
                            confidence=ConfidenceLevel.AMBIGUOUS,
                            evidence=(
                                f"Line {line}: {function} uses a tracked RSA key, but the plaintext's "
                                "data-versus-key-transport purpose is unresolved."
                            ),
                            evidence_line=line,
                            evidence_col=_column(node),
                            call_text=f"{function}()",
                        )
                    operations.append(_Operation(result, key_name or "<expression>"))
                    continue

                decrypt_indexes = {
                    "DecryptOAEP": 2,
                    "DecryptPKCS1v15": 1,
                    "DecryptPKCS1v15SessionKey": 1,
                }
                if is_rsa_package and method in decrypt_indexes:
                    key_index = decrypt_indexes[method]
                    if len(args) <= key_index:
                        continue
                    key_name = _key_reference(args[key_index])
                    if key_name not in private_keys:
                        continue
                    # This standard-library API writes recovered key material
                    # into its fourth argument. Generic decrypt calls lack that contract.
                    unwraps_session_key = method == "DecryptPKCS1v15SessionKey" and len(args) == 4
                    if unwraps_session_key:
                        evidence = (
                            f"Line {line}: {function} uses tracked RSA private key "
                            f"'{key_name}' to unwrap a session key into its output buffer."
                        )
                    elif node.start_byte in cipher_evidence:
                        evidence = f"Line {line}: {function} unwraps cipher key material. {cipher_evidence[node.start_byte]}"
                    else:
                        evidence = (
                            f"Line {line}: {function} consumes tracked RSA private key "
                            f"'{key_name}', but the ciphertext's purpose is unresolved."
                        )
                    result = InferenceResult(
                        role=CryptoRole.KEY_TRANSPORT if unwraps_session_key or node.start_byte in cipher_evidence else CryptoRole.UNKNOWN,
                        operation=CryptoOperation.DECRYPT,
                        confidence=(
                            ConfidenceLevel.DIRECT if unwraps_session_key
                            else ConfidenceLevel.INFERRED if node.start_byte in cipher_evidence
                            else ConfidenceLevel.AMBIGUOUS
                        ),
                        evidence=evidence,
                        evidence_line=line,
                        evidence_col=_column(node),
                        call_text=f"{function}()",
                    )
                    operations.append(_Operation(result, key_name))
                    continue

            # Methods on a proven key are also semantically meaningful.
            method_match = re.fullmatch(
                r"(?P<receiver>[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?)\.(?P<method>Sign|Decrypt)",
                function,
            )
            if not method_match:
                continue
            key_name = method_match.group("receiver")
            method = method_match.group("method")
            if key_name not in private_keys:
                continue
            if method == "Sign":
                result = InferenceResult(
                    role=CryptoRole.SIGNATURE,
                    operation=CryptoOperation.SIGN,
                    confidence=ConfidenceLevel.DIRECT,
                    evidence=f"Line {line}: tracked RSA private key '{key_name}' is used by .Sign().",
                    evidence_line=line,
                    evidence_col=_column(node),
                    call_text=f"{function}()",
                )
            else:
                result = InferenceResult(
                    role=CryptoRole.ENCRYPTION,
                    operation=CryptoOperation.DECRYPT,
                    confidence=ConfidenceLevel.INFERRED,
                    evidence=(
                        f"Line {line}: tracked RSA private key '{key_name}' decrypts data; "
                        "transport purpose is unresolved."
                    ),
                    evidence_line=line,
                    evidence_col=_column(node),
                    call_text=f"{function}()",
                )
            operations.append(_Operation(result, key_name))

        return operations

    def infer_rsa_operations(self) -> list[InferenceResult]:
        """Return individually linked RSA calls; malformed or unresolved source abstains."""
        if self.tree.root_node.has_error:
            return []
        rsa_aliases = self._import_aliases("crypto/rsa")
        if not rsa_aliases:
            return []
        scopes = [
            node for node in _walk(self.tree.root_node)
            if node.type in {"function_declaration", "method_declaration"}
        ]
        struct_fields = self._typed_struct_fields(rsa_aliases)
        cipher_helpers = self._cipher_helpers(scopes)
        operations = [
            operation.result
            for scope in scopes
            for operation in self._analyze_scope(scope, rsa_aliases, struct_fields, cipher_helpers)
        ]
        return sorted(operations, key=lambda result: (
            result.evidence_line or 0, result.evidence_col or 0
        ))

    def infer_rsa_usage(self) -> InferenceResult:
        if self.tree.root_node.has_error:
            return InferenceResult(evidence="Go syntax-tree parsing failed; role inference abstained.")

        rsa_aliases = self._import_aliases("crypto/rsa")
        if not rsa_aliases:
            return InferenceResult(evidence="No non-blank crypto/rsa import was resolved.")

        operations: list[_Operation] = []
        struct_fields = self._typed_struct_fields(rsa_aliases)
        scopes = [
            node for node in _walk(self.tree.root_node)
            if node.type in {"function_declaration", "method_declaration"}
        ]
        cipher_helpers = self._cipher_helpers(scopes)
        for scope in scopes:
            operations.extend(self._analyze_scope(scope, rsa_aliases, struct_fields, cipher_helpers))

        # A generated key is an operation candidate, not evidence that the
        # application signs, decrypts, or transports keys with it.
        operations = [
            operation for operation in operations
            if not (
                operation.result.role == CryptoRole.UNKNOWN
                and operation.result.operation == CryptoOperation.GENERATE
            )
        ]

        if not operations:
            return InferenceResult(
                evidence="Go AST parsed, but no supported RSA operation was linked to a tracked key."
            )

        roles = {operation.result.role for operation in operations}
        if len(roles) != 1:
            evidence = "Conflicting Go RSA roles observed: " + "; ".join(
                operation.result.evidence for operation in operations
            )
            return InferenceResult(evidence=evidence)

        return min(operations, key=lambda operation: operation.result.evidence_line or 0).result


def infer_go_rsa_usage(source_code: str, filename: str = "<unknown>") -> InferenceResult:
    """Parse and analyze one Go source file, returning UNKNOWN on any parser failure."""

    try:
        return GoRoleAnalyzer(source_code, filename).infer_rsa_usage()
    except Exception as exc:  # Dependency/API failures must never produce a role guess.
        return InferenceResult(evidence=f"Go semantic analysis failed closed: {exc}")


def infer_go_rsa_operations(source_code: str, filename: str = "<unknown>") -> list[InferenceResult]:
    """Return linked Go RSA call observations, failing closed on parser errors."""
    try:
        return GoRoleAnalyzer(source_code, filename).infer_rsa_operations()
    except Exception:
        return []
