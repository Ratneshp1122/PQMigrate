"""Resolve generated Java pairs from structural, typed key consumers."""
from .java_typed import walk, text

BC = "org.bouncycastle."
CERT = "certificate_identity"
SIGN = "signature"
AGREE = "key_establishment"
WRAP = "key_transport"


def field(node, name):
    return node.child_by_field_name(name)


def consumer(arg, side, types, qualify):
    while arg.parent.type in {"cast_expression", "parenthesized_expression"}:
        arg = arg.parent
    args = arg.parent
    if args.type != "argument_list":
        return
    call = args.parent
    parts = [n for n in args.named_children if not n.type.endswith("comment")]
    i = parts.index(arg)
    if call.type == "object_creation_expression":
        kind = qualify(text(field(call, "type")))
        if side == "getPublic":
            if (kind == BC+"pkcs.jcajce.JcaPKCS10CertificationRequestBuilder" and i == 1
                    or kind in {BC+"cert.jcajce.JcaX509v3CertificateBuilder",
                                BC+"cert.jcajce.JcaX509v1CertificateBuilder"} and i == 5):
                return CERT, kind
            if i == 0 and kind == BC+"its.jcajce.JceETSIKeyWrapper.Builder":
                return WRAP, kind
        if kind == BC+"jcajce.spec.DHUParameterSpec" and (i,side) in {(0,"pair"),(1,"getPublic")}:
            return AGREE, kind
        if i == 0 and (kind,side) in {
                (BC+"jcajce.spec.KEMGenerateSpec.Builder","getPublic"),
                (BC+"jcajce.spec.KEMExtractSpec.Builder","getPrivate")}:
            return AGREE, kind
        if kind == BC+"openpgp.operator.jcajce.JcaPGPKeyPair" and side=="pair" and i in (1,2):
            owner, _, tag = text(parts[i-1]).rpartition(".")
            if qualify(owner) in {BC+"openpgp.PGPPublicKey", BC+"bcpg.PublicKeyAlgorithmTags"}:
                if tag in {"RSA_SIGN","DSA","ECDSA","Ed25519","Ed448"}:
                    return SIGN, kind+" "+tag
                if tag in {"ECDH","X25519","X448"}:
                    return AGREE, kind+" "+tag
        return
    if call.type != "method_invocation":
        return
    obj = field(call,"object")
    method = text(field(call,"name"))
    kind = types.get(text(obj))
    if obj and obj.type == "method_invocation":
        if text(field(obj,"name"))=="getInstance" and qualify(text(field(obj,"object")))=="javax.crypto.KEM":
            kind = "javax.crypto.KEM"
        while obj and obj.type=="method_invocation" and text(field(obj,"name")) in {"setProvider","setSecureRandom"}:
            obj = field(obj,"object")
    if obj and obj.type=="object_creation_expression" and not any(n.type=="class_body" for n in obj.named_children):
        kind = qualify(text(field(obj,"type")))
    if not kind:
        return
    if i == 0:
        role = {
            ("java.security.Signature","initSign","getPrivate"):SIGN,
            ("java.security.Signature","initVerify","getPublic"):SIGN,
            ("javax.crypto.KeyAgreement","init","getPrivate"):AGREE,
            ("javax.crypto.KeyAgreement","doPhase","getPublic"):AGREE,
            ("javax.crypto.KEM","newEncapsulator","getPublic"):AGREE,
            ("javax.crypto.KEM","newDecapsulator","getPrivate"):AGREE,
            (BC+"operator.jcajce.JcaContentSignerBuilder","build","getPrivate"):SIGN,
        }.get((kind,method,side))
        if role:
            return role, kind+"."+method
    if i == 1 and kind=="javax.crypto.Cipher" and method=="init":
        owner, _, mode = text(parts[0]).rpartition(".")
        if qualify(owner)==kind and (mode,side) in {("WRAP_MODE","getPublic"),("UNWRAP_MODE","getPrivate")}:
            return WRAP, kind+"."+mode


def refine(root, rows):
    targets = {tuple(r[:2]):r for r in rows if r[3:5]==["generate","unknown"]}
    if not targets:
        return
    imports = {}
    for n in root.named_children:
        if n.type=="import_declaration":
            path = text(n).split()[-1].rstrip(";")
            imports[path.split(".")[-1]] = path
    for n in walk(root):
        if n.type in {"class_declaration","interface_declaration","enum_declaration","record_declaration"}:
            imports[text(field(n,"name"))] = "?"
    def qualify(kind):
        first, dot, tail = kind.partition(".")
        return imports.get(first,first)+dot+tail

    for value in walk(root):
        if value.type!="method_invocation":
            continue
        row = targets.get((value.start_point.row+1,value.start_point.column))
        if not row or value.parent.type!="variable_declarator":
            continue
        decl = value.parent
        stmt = decl.parent
        if stmt.type!="local_variable_declaration" or len(stmt.children_by_field_name("declarator"))!=1:
            continue
        block = stmt.parent
        if block.type!="block" or block.has_error:
            continue
        name = text(field(decl,"name"))
        types = {}
        scope = block
        while scope and scope.type in {"block","for_statement","if_statement","try_statement","while_statement"}:
            if scope.type=="block":
                for s in scope.named_children:
                    if s.type=="local_variable_declaration":
                        for d in s.children_by_field_name("declarator"):
                            key = text(field(d,"name"))
                            types[key] = qualify(text(field(s,"type"))) if key not in types else "?"
            scope = scope.parent
        if scope and scope.type in {"method_declaration","constructor_declaration"}:
            for p in field(scope,"parameters").named_children:
                types[text(field(p,"name"))] = qualify(text(field(p,"type")))
        if types.get(name) not in {"java.security.KeyPair","var"}:
            continue
        uses = []
        for n in walk(block):
            if n.start_byte < stmt.end_byte or n.type!="identifier" or text(n)!=name:
                continue
            part = n
            side = "pair"
            if n.parent.type=="method_invocation" and field(n.parent,"object")==n:
                part = n.parent
                side = text(field(part,"name"))
                if side not in {"getPublic","getPrivate"} or field(part,"arguments").named_children:
                    break
                if part.parent.type=="method_invocation" and text(field(part.parent,"name")) in {"getEncoded","getAlgorithm","getFormat"}:
                    continue
            parent = part.parent
            while parent != block and parent.type not in {"lambda_expression","class_body","block"}:
                parent = parent.parent
            if parent != block:
                break
            match = consumer(part,side,types,qualify)
            if not match:
                break
            uses.append((*match,n.start_point.row+1))
        else:
            if len({role for role,_,_ in uses})==1:
                role, label, line = uses[0]
                row[4] = role
                row[5] += f"; inferred from {label} at line {line}"
