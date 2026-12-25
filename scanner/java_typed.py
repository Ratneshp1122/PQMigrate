"""Bounded typed Java invocations. Do not guess the selected algorithm."""
from .java_flow import text

JCA = {
    "java.security.Signature": {"sign": ((0,3),"sign","signature"), "verify": ((1,3),"verify","signature")},
    "java.security.MessageDigest": {"digest": ((0,1,3),"hash","hash")},
    "javax.crypto.KeyAgreement": {"generateSecret": ((0,1,2),"exchange","key_establishment")},
    "javax.crypto.Mac": {"doFinal": ((0,1,2),"hash","mac")},
}



# Bouncy Castle lightweight interfaces and explicitly supported implementations.
BC = {
    "org.bouncycastle.crypto.Signer": {
        "generateSignature": ((0,), "sign", "signature"),
        "verifySignature": ((1,), "verify", "signature")},
    "org.bouncycastle.crypto.DSA": {
        "generateSignature": ((1,), "sign", "signature"),
        "verifySignature": ((3,), "verify", "signature")},
    "org.bouncycastle.crypto.Digest": {"doFinal": ((2,), "hash", "hash")},
    "org.bouncycastle.crypto.Mac": {"doFinal": ((2,), "hash", "mac")},
    "org.bouncycastle.crypto.BasicAgreement": {"calculateAgreement": ((1,), "exchange", "key_establishment")},
}
for interface, namespace, types in [
    ("Signer","signers","RSADigestSigner PSSSigner Ed25519Signer Ed448Signer DSADigestSigner SM2Signer"),
    ("DSA","signers","ECDSASigner DSASigner"),
    ("Digest","digests","SHA1Digest SHA224Digest SHA256Digest SHA384Digest SHA512Digest SHA3Digest MD5Digest"),
    ("Mac","macs","HMac CMac"),
    ("BasicAgreement","agreement","ECDHBasicAgreement DHBasicAgreement ECDHCBasicAgreement"),
]:
    for concrete in types.split():
        BC["org.bouncycastle.crypto."+namespace+"."+concrete] = BC["org.bouncycastle.crypto."+interface]

def walk(n):
    stack = [n]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(reversed(node.named_children))


def typed_calls(root, existing, registry=JCA):
    imports = {text(n).removeprefix("import ").rstrip(";") for n in root.named_children
               if n.type == "import_declaration"}
    allowed = {api.split(".")[-1]: api for api in imports if api in registry}
    occupied = {tuple(row[:2]) for row in existing}
    if not allowed and not any(api.encode() in root.text for api in registry):
        return
    for node in walk(root):
        if node.type in {"class_declaration","record_declaration","interface_declaration","type_parameter"}:
            allowed.pop(text(node.child_by_field_name("name") or node.named_children[0]), None)
    for method in walk(root):
        if method.type not in {"method_declaration", "constructor_declaration"}:
            continue
        bindings, blocked, calls = {}, set(), []
        for n in walk(method):
            if n.type in {"lambda_expression","class_body","catch_formal_parameter","enhanced_for_statement"}:
                blocked.update(text(x) for x in walk(n) if x.type=="identifier")
            if n.type in {"formal_parameter", "variable_declarator"}:
                var = text(n.child_by_field_name("name"))
                container = n if n.type=="formal_parameter" else n.parent
                kind = text(container.child_by_field_name("type"))
                if var in bindings:
                    blocked.add(var)
                bindings[var] = (allowed.get(kind, kind),n)
            if n.type == "method_invocation":
                calls.append(n)
        for call in calls:
            pos = (call.start_point.row+1, call.start_point.column)
            var = text(call.child_by_field_name("object"))
            if pos in occupied or var in blocked or var not in bindings:
                continue
            api, decl = bindings[var]
            if api not in registry or decl.end_byte > call.start_byte:
                continue
            if decl.type == "variable_declarator":
                block = decl.parent.parent
                if block.type != "block" or not block.start_byte < call.start_byte < block.end_byte:
                    continue
            member = text(call.child_by_field_name("name"))
            if decl.type == "variable_declarator" and api in {"java.security.Signature","javax.crypto.KeyAgreement"}:
                # The type alone cannot prove the current state after reinit or rebinding.
                mode = None
                for stmt in decl.parent.parent.named_children:
                    if stmt.start_byte <= call.start_byte < stmt.end_byte:
                        break
                    if stmt.start_byte < decl.end_byte:
                        continue
                    expr = stmt.named_children[0] if stmt.type=="expression_statement" else None
                    if expr and expr.type=="method_invocation" and text(expr.child_by_field_name("object"))==var:
                        name = text(expr.child_by_field_name("name"))
                        if name in {"initSign","initVerify","init","doPhase"}:
                            mode = name
                    elif any(x.type=="identifier" and text(x)==var for x in walk(stmt)):
                        mode = None
                if mode != {"sign":"initSign","verify":"initVerify","generateSecret":"doPhase"}.get(member):
                    continue
            spec = registry[api].get(member)
            args = [x for x in call.child_by_field_name("arguments").named_children if "comment" not in x.type]
            if spec and len(args) in spec[0]:
                yield [*pos,api,spec[1],spec[2],f"{var}.{member}; inferred from {api} type at line {decl.start_point.row+1}"]


def dedicated_roles(rows):
    for r in rows:
        if r[3]=="generate" and r[4]=="unknown" and r[2] in {"DH","X25519","X448","ED25519","ED448"}:
            r[4] = "signature" if r[2] in {"ED25519","ED448"} else "key_establishment"
            r[5] += "; inferred from dedicated key algorithm " + r[2]
