"""Bounded package evidence for RSA recipient key transport."""

import re
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from .go_semantic import GoRoleAnalyzer, _call_parts, _line, _text, _walk, go_semantic_parser_available
from .context_inference import InferenceResult
from ..schema.models import ConfidenceLevel, CryptoOperation, CryptoRole

_NAME = r"[A-Za-z_]\w*"


def _code_text(analyzer, scope):
    """Preserve line breaks while excluding literals and comments from matching."""
    source = bytearray(analyzer.source[scope.start_byte:scope.end_byte])
    for child in _walk(scope):
        if child.type in {"comment", "raw_string_literal", "interpreted_string_literal", "rune_literal"}:
            start = child.start_byte - scope.start_byte
            end = child.end_byte - scope.start_byte
            source[start:end] = bytes(byte if byte == 10 else 32 for byte in source[start:end])
    return source.decode("utf-8", errors="replace")


def infer_recipient_operations(sources: dict[str, str]) -> dict[tuple[str, int, int], InferenceResult]:
    """Resolve a deliberately narrow factory, recipient and content-cipher path."""
    result = {}
    if not go_semantic_parser_available():
        return result
    for filenames in _package_files(sources):
        result.update(_package_operations({path: sources[path] for path in filenames}))
    return result


def _package_files(sources):
    packages = defaultdict(list)
    for path, source in sources.items():
        if Path(path).name.endswith("_test.go") or re.search(r"(?m)^//(?:go:build|\s*\+build)\b", source):
            continue
        match = re.search(rf"(?m)^package\s+({_NAME})\b", source)
        if match:
            packages[Path(path).parent, match[1]].append(path)
    return packages.values()


def _content_cipher_evidence(files, functions, methods, operation):
    entries = functions.get("getContentCipher", [])
    if len(entries) != 1:
        return False
    path, node = entries[0]
    analyzer = files[path]
    selector = _code_text(analyzer, node)
    aes_aliases = analyzer._import_aliases("crypto/aes")
    if not aes_aliases or not re.search(r"\)\s+contentCipher\s*\{", selector):
        return False
    returns = re.findall(r"\breturn\s+([^\n}]+)", selector)
    supported = 0
    for returned in returns:
        returned = returned.strip()
        if returned == "nil":
            continue
        literal = re.fullmatch(rf"&?({_NAME})\s*\{{", returned)
        constructor = re.fullmatch(rf"({_NAME})\(\d+\)", returned)
        if literal:
            kind = literal[1]
            factory = methods.get((kind, "getAead"), [])
            if len(factory) != 1 or factory[0][0] != path:
                return False
            key_setup = _code_text(analyzer, factory[0][1])
        elif constructor and len(functions.get(constructor[1], [])) == 1:
            ctor_path, ctor = functions[constructor[1]][0]
            if ctor_path != path:
                return False
            key_setup = _code_text(analyzer, ctor)
            kind_match = re.search(rf"\breturn\s+&?({_NAME})\{{", key_setup)
            if not kind_match or not re.search(r"\bgetAead\s*:\s*func\(key\s+\[\]byte\)", key_setup):
                return False
            kind = kind_match[1]
        else:
            return False
        consumers = methods.get((kind, operation), [])
        if len(consumers) != 1 or consumers[0][0] != path:
            return False
        consumer = _code_text(analyzer, consumers[0][1])
        aead_call = ".Open(" if operation == "decrypt" else ".Seal("
        if not (
            any(f"{alias}.NewCipher" in key_setup for alias in aes_aliases)
            and ".getAead(key)" in consumer and aead_call in consumer
        ):
            return False
        supported += 1
    return supported > 0


def _package_operations(sources):
    if len(sources) < 2 or not any("DecryptOAEP" in s or "EncryptOAEP" in s for s in sources.values()):
        return {}
    files = {}
    for path, source in sources.items():
        analyzer = GoRoleAnalyzer(source, path)
        if analyzer.tree.root_node.has_error:
            return {}
        files[path] = analyzer

    functions = defaultdict(list)
    methods = defaultdict(list)
    for path, analyzer in files.items():
        for node in analyzer.tree.root_node.named_children:
            if node.type not in {"function_declaration", "method_declaration"}:
                continue
            name = _text(analyzer.source, node.child_by_field_name("name"))
            receiver = node.child_by_field_name("receiver")
            if receiver:
                match = re.fullmatch(rf"\(\s*({_NAME})\s+\*?({_NAME})\s*\)", _text(analyzer.source, receiver))
                if match:
                    methods[match[2], name].append((path, node, match[1]))
            else:
                functions[name].append((path, node))

    result = {}
    if _content_cipher_evidence(files, functions, methods, "decrypt"):
        result.update(_unwraps(files, functions, methods))
    if _content_cipher_evidence(files, functions, methods, "encrypt"):
        result.update(_wraps(files, functions, methods))
    return result


def _wraps(files, functions, methods):
    """Link a stored JWE RSA encrypter to the content cipher's key argument."""
    result = {}
    for (owner, method), entries in methods.items():
        if len(entries) != 1:
            continue
        path, scope, context = entries[0]
        source = files[path]
        body = _code_text(source, scope)
        key_creation = re.search(rf"\b({_NAME}),\s*{_NAME},\s*err\s*:=\s*{context}\.keyGenerator\.genKey\(\)", body)
        if not key_creation:
            continue
        key = key_creation[1]
        recipient_use = re.search(
            rf"for\s+{_NAME},\s*({_NAME})\s*:=\s*range\s+{context}\.recipients\s*\{{\s*"
            rf"{_NAME},\s*err\s*:=\s*\1\.keyEncrypter\.({_NAME})\({key},\s*\1\.keyAlg\)",
            body[key_creation.end():],
        )
        if not recipient_use:
            continue
        downstream = body[key_creation.end() + recipient_use.end():]
        if len(re.findall(rf"\b{key}\b", body[key_creation.end():])) != 2 or not re.search(
            rf"\b{context}\.cipher\.encrypt\({key},", downstream
        ):
            continue
        wrapper = recipient_use[2]
        additions = methods.get((owner, "addRecipient"), [])
        if len(additions) != 1:
            continue
        add_path, add_node, add_context = additions[0]
        add = _code_text(files[add_path], add_node)
        stored = re.search(rf"\b({_NAME}),\s*err\s*:?=\s*({_NAME})\({_NAME}\.Algorithm,\s*{_NAME}\.Key\)", add)
        if not stored or not re.search(
            rf"\b{add_context}\.recipients\s*=\s*append\({add_context}\.recipients,\s*{stored[1]}\)",
            add[stored.end():],
        ):
            continue
        creators = functions.get(stored[2], [])
        if len(creators) != 1:
            continue
        factory_path, factory_node = creators[0]
        factory = files[factory_path]
        factory_body = _code_text(factory, factory_node)
        constructors = [
            match[1] for alias in factory._import_aliases("crypto/rsa")
            for match in re.finditer(rf"case\s+\*{alias}\.PublicKey\s*:\s*return\s+({_NAME})\(", factory_body)
        ]
        if len(constructors) != 1 or len(functions.get(constructors[0], [])) != 1:
            continue
        ctor_path, ctor_node = functions[constructors[0]][0]
        ctor = _code_text(files[ctor_path], ctor_node)
        instance = re.search(rf"return\s+recipientKeyInfo\{{[^}}]*\bkeyEncrypter\s*:\s*&({_NAME})\{{", ctor)
        if not instance or len(methods[instance[1], wrapper]) != 1:
            continue
        owner_type = re.search(rf"type\s+{owner}\s+struct\s*\{{[^}}]*\bcipher\s+contentCipher\b", _code_text(source, source.tree.root_node))
        ctor_binding = re.search(rf"&{owner}\{{(?:[^{{}}]|\{{\}})*\bcipher\s*:\s*getContentCipher\(", _code_text(source, source.tree.root_node))
        if not owner_type or not ctor_binding:
            continue
        wrapper_path, wrapper_node, wrapper_receiver = methods[instance[1], wrapper][0]
        wrapper_source = files[wrapper_path]
        wrapper_code = _code_text(wrapper_source, wrapper_node)
        store = re.search(rf"\b({_NAME}),\s*err\s*:=\s*{wrapper_receiver}\.({_NAME})\(\s*({_NAME}),", wrapper_code)
        if not store or not re.search(rf"return\s+recipientInfo\s*\{{[^}}]*\bencryptedKey\s*:\s*{store[1]}\b", wrapper_code[store.end():]):
            continue
        params = wrapper_node.child_by_field_name("parameters")
        targets = methods[instance[1], store[2]]
        if len(targets) != 1 or not re.match(rf"\(\s*{store[3]}\s+\[\]byte\b", _text(wrapper_source.source, params)):
            continue
        target_path, target, _ = targets[0]
        target_source = files[target_path]
        target_params = _text(target_source.source, target.child_by_field_name("parameters"))
        first_param = re.match(rf"\(\s*({_NAME})\s+\[\]byte\b", target_params)
        if not first_param:
            continue
        sites = set()
        for node in _walk(target, skip_nested_functions=True):
            if node.type != "return_statement" or len(node.named_children) != 1:
                continue
            values = node.named_children[0].named_children
            if len(values) != 1 or values[0].type != "call_expression":
                continue
            fn, args = _call_parts(target_source.source, values[0])
            layout = {"EncryptOAEP": (3, 5), "EncryptPKCS1v15": (2, 3)}.get(fn.rsplit(".", 1)[-1])
            if layout and len(args) == layout[1] and args[layout[0]] == first_param[1]:
                sites.add((_line(values[0]), values[0].start_point[1]))
        for operation in target_source.infer_rsa_operations():
            site = operation.evidence_line, operation.evidence_col
            if site in sites and operation.operation == CryptoOperation.ENCRYPT and operation.role == CryptoRole.UNKNOWN:
                result[target_path, *site] = replace(
                    operation, role=CryptoRole.KEY_TRANSPORT, confidence=ConfidenceLevel.INFERRED,
                    evidence=(
                        f"RSA wraps the recipient key at {Path(target_path).name}:{site[0]}. "
                        f"{Path(factory_path).name}:{_line(factory_node)} resolves the concrete RSA recipient. "
                        f"{Path(wrapper_path).name}:{_line(wrapper_node)} stores the wrapped key. "
                        f"{Path(path).name}:{_line(scope)} feeds the same key to the recipient and content cipher."
                    ),
                )
    return result


def _unwraps(files, functions, methods):
    result = {}
    for path, analyzer in files.items():
        for scope in analyzer.tree.root_node.named_children:
            if scope.type not in {"function_declaration", "method_declaration"}:
                continue
            text = _code_text(analyzer, scope)
            # The caller must bind the factory result and use the returned
            # bytes as the first argument to the typed payload cipher.
            factory = re.search(rf"(?m)^\s*({_NAME}),\s*err\s*:=\s*({_NAME})\(\s*{_NAME}\s*\)\s*$", text)
            if not factory or len(functions[factory[2]]) != 1:
                continue
            receiver, factory_name = factory.groups()
            calls = re.findall(
                rf"(?m)^\s*({_NAME}),\s*err\s*:?=\s*{re.escape(receiver)}\.({_NAME})\([^\n]*\)\s*$",
                text[factory.end():],
            )
            if len(calls) != 1 or len(re.findall(rf"\b{re.escape(receiver)}\b", text)) != 2:
                continue
            key, wrapper = calls[0]
            call_start = re.search(
                rf"(?m)^\s*{re.escape(key)},\s*err\s*:?=\s*{re.escape(receiver)}\.{wrapper}\([^\n]*\)",
                text,
            )
            cipher = re.search(
                rf"(?m)^\s*{_NAME},\s*err\s*:?=\s*({_NAME})\.({_NAME})\(\s*{re.escape(key)}\s*,[^\n]+\)\s*$",
                text[call_start.end():],
            )
            if not cipher:
                continue
            before_cipher = text[call_start.end():call_start.end() + cipher.start()]
            # Allow error guards and a key-size check, with no key assignment
            # or escape to an arbitrary helper before the payload call.
            if not re.fullmatch(
                rf"\s*(?:if err != nil\s*\{{\s*(?:return[^\n}}]*|continue)\s*\}}\s*)?"
                rf"(?:err\s*=\s*validateContentEncryptionKeySize\(\s*{re.escape(key)}\s*,\s*{cipher[1]}\s*\)\s*"
                rf"if err != nil\s*\{{\s*(?:return[^\n}}]*|continue)\s*\}}\s*)?",
                before_cipher,
            ):
                continue
            # Bound this model to the JWE content-cipher contract, with the
            # declared interface and actual constructor both visible.
            if cipher[2] != "decrypt" or len(re.findall(rf"(?m)^\s*{cipher[1]}\s*:?=", text)) != 1 or not re.search(
                rf"(?m)^\s*{cipher[1]}\s*:=\s*getContentCipher\(",
                text[:call_start.start()],
            ):
                continue
            factory_path, factory_node = functions[factory_name][0]
            factory_analyzer = files[factory_path]
            factory_text = _code_text(factory_analyzer, factory_node)
            concrete = []
            for alias in factory_analyzer._import_aliases("crypto/rsa"):
                concrete.extend(re.findall(
                    rf"(?m)^\s*case\s+\*{alias}\.PrivateKey\s*:\s*return\s+&({_NAME})\{{",
                    factory_text,
                ))
            if len(concrete) != 1 or len(methods[concrete[0], wrapper]) != 1:
                continue
            wrapper_path, wrapper_node, wrapper_receiver = methods[concrete[0], wrapper][0]
            body = wrapper_node.child_by_field_name("body")
            forwarded = re.fullmatch(
                rf"\{{\s*return\s+{wrapper_receiver}\.({_NAME})\(\s*({_NAME})\.encryptedKey\s*(?:,[^\n]*)?\)\s*\}}",
                _code_text(files[wrapper_path], body),
            )
            if not forwarded or len(methods[concrete[0], forwarded[1]]) != 1:
                continue
            wrapper_params = wrapper_node.child_by_field_name("parameters")
            if not re.search(rf"\b{forwarded[2]}\s+\*recipientInfo\b", _text(files[wrapper_path].source, wrapper_params)):
                continue
            target_path, target, _ = methods[concrete[0], forwarded[1]][0]
            target_analyzer = files[target_path]
            returns = {}
            for node in _walk(target, skip_nested_functions=True):
                if node.type != "return_statement" or len(node.named_children) != 1:
                    continue
                values = node.named_children[0].named_children
                if len(values) == 1 and values[0].type == "call_expression":
                    fn, args = _call_parts(target_analyzer.source, values[0])
                    if fn.endswith(".DecryptOAEP") and len(args) == 5:
                        returns[_line(values[0]), values[0].start_point[1]] = args[3]
            for operation in target_analyzer.infer_rsa_operations():
                site = operation.evidence_line, operation.evidence_col
                params = target.child_by_field_name("parameters")
                if (
                    operation.operation == CryptoOperation.DECRYPT
                    and operation.role == CryptoRole.UNKNOWN
                    and site in returns
                    and _line(target) < site[0] <= target.end_point[0] + 1
                    and re.match(rf"\(\s*{re.escape(returns[site])}\s+\[\]byte\b", _text(target_analyzer.source, params))
                ):
                    result[target_path, *site] = replace(
                        operation, role=CryptoRole.KEY_TRANSPORT, confidence=ConfidenceLevel.INFERRED,
                        evidence=(
                            f"RSA OAEP decrypt at {Path(target_path).name}:{site[0]}. "
                            f"{factory_name} at {Path(factory_path).name}:{_line(factory_node)} exposes a concrete RSA branch. "
                            f"{Path(wrapper_path).name}:{_line(wrapper_node)} forwards the recipient encrypted key. "
                            f"The caller at {Path(path).name}:{_line(scope)} "
                            "passes the recovered key to the content cipher."
                        ),
                    )
    return result
