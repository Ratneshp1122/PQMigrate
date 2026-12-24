"""Small Go proof paths for parsed values. A match describes an observed use."""
from ..schema.models import CryptoRole


def txt(n):
    return n.text.decode("utf8") if n else ""


def field(node, name):
    return node.child_by_field_name(name) if node else None


def nodes(n):
    stack = [n]
    while stack:
        cur = stack.pop()
        yield cur
        stack.extend(reversed(cur.named_children))


def scope(n):
    while n and n.type not in {"func_literal","function_declaration","method_declaration"}:
        n = n.parent
    return n


def refs(n, name):
    return [x for x in nodes(n) if x.type=="identifier" and txt(x)==name]


def assignment(expr):
    if expr.parent.type!="expression_list" or expr.parent.named_children!=[expr]:
        return None, ""
    stmt = expr.parent.parent
    if stmt.type!="short_var_declaration" or stmt.parent.type!="statement_list":
        return None, ""
    lhs = field(stmt,"left").named_children
    if len(lhs)!=2 or lhs[0].type!="identifier" or txt(lhs[0])=="_":
        return None, ""
    return stmt, txt(lhs[0])


def line(n):
    return n.start_point.row+1


def receiver(call):
    return field(field(call,"function"),"operand")


def args(call):
    a=field(call,"arguments")
    return [x for x in a.named_children if x.type!="comment"] if a else []


def direct_call(n):
    parent=n.parent
    if parent.type=="selector_expression" and field(parent,"operand")==n:
        parent=parent.parent
    elif parent.type=="argument_list":
        parent=parent.parent
    return parent if parent.type=="call_expression" else None


def after(stmt, name):
    return [x for x in refs(stmt.parent,name) if x.start_byte>=stmt.end_byte]


def assertion(stmt, name, active):
    uses=after(stmt,name)
    if not uses:
        return
    cast=uses[0].parent
    if cast.type!="type_assertion_expression" or field(cast,"operand")!=uses[0]:
        return
    bind,key=assignment(cast)
    if not bind or bind.parent!=stmt.parent or len(uses)!=1:
        return
    kind=txt(field(cast,"type"))
    if not kind.startswith("*"):
        return
    alias,_,typ=kind[1:].partition(".")
    if key==name or txt(field(bind,"left").named_children[1])=="_":
        return
    return bind,key,active.get(alias),typ


def exchange(stmt, active):
    # Require typed conversions on BOTH sides and a shared-secret call.
    paired={}
    for other in stmt.parent.named_children:
        if other.type!="short_var_declaration":
            continue
        rhs=field(other,"right").named_children
        if len(rhs)!=1 or rhs[0].type!="call_expression":
            continue
        call=rhs[0]
        prefix,_,method=txt(field(call,"function")).partition(".")
        expected={"ParsePKIXPublicKey":"PublicKey","ParsePKCS8PrivateKey":"PrivateKey"}.get(method)
        if active.get(prefix)!="crypto/x509" or not expected or len(args(call))!=1:
            continue
        decl,name=assignment(call)
        cast=decl and assertion(decl,name,active)
        if not cast or cast[2:]!=("crypto/ecdsa",expected):
            continue
        bind,key=cast[:2]
        use=after(bind,key)
        if len(use)!=1:
            continue
        conv=direct_call(use[0])
        if not conv or txt(field(conv,"function"))!=key+".ECDH" or args(conv):
            continue
        derived,var=assignment(conv)
        if not derived or derived.parent!=stmt.parent:
            continue
        sinks=after(derived,var)
        if len(sinks)!=1:
            continue
        sink=direct_call(sinks[0])
        if not sink or len(args(sink))!=1 or txt(field(field(sink,"function"),"field"))!="ECDH":
            continue
        if (receiver(sink) if expected=="PrivateKey" else args(sink)[0])!=sinks[0]:
            continue
        out,_=assignment(sink)
        if out and out.parent==stmt.parent:
            paired.setdefault(sink,{})[expected]=(other,conv)
    for sink,pair in paired.items():
        if len(pair)==2 and any(s==stmt for s,_ in pair.values()):
            return (f"typed ECDSA conversions at lines {line(pair['PrivateKey'][1])}, "
                    f"{line(pair['PublicKey'][1])} and ECDH at line {line(sink)}")


def cert_argument(root, stmt, name, active):
    uses=after(stmt,name)
    if len(uses)!=1:
        return
    call=direct_call(uses[0])
    if not call or uses[0] not in args(call) or scope(call)!=scope(stmt):
        return
    fn=txt(field(call,"function"))
    defs=[d for d in root.named_children if d.type=="function_declaration" and txt(field(d,"name"))==fn]
    if len(defs)!=1 or len(refs(scope(stmt),fn))!=1:
        return
    helper=defs[0]
    params=field(helper,"parameters").named_children
    if len(params)!=len(args(call)) or any(len(p.children_by_field_name("name"))!=1 for p in params):
        return
    param=params[args(call).index(uses[0])]
    if txt(field(param,"type")) not in {"*"+a+".Certificate" for a,p in active.items() if p=="crypto/x509"}:
        return
    body=field(helper,"body")
    var=txt(field(param,"name"))
    if not body or var=="_":
        return
    proof=None
    for ref in refs(body,var):
        if scope(ref)!=helper:
            return
        if ref.parent.type=="selector_expression":
            key=txt(field(ref.parent,"field"))
            if key in {"NotAfter","NotBefore","Subject","Issuer","IsCA","SerialNumber","VerifyHostname"}:
                proof=proof or (key,line(ref))
        elif ref.parent.type not in {"argument_list","literal_element"}:
            return
    if proof:
        return f"{fn} argument {args(call).index(uses[0])+1} at line {line(call)} reads {proof[0]} at line {proof[1]}"


def returned_key(root, stmt, name, active):
    cast=assertion(stmt,name,active)
    if not cast or cast[2:]!=("crypto/rsa","PublicKey"):
        return
    bind,key=cast[:2]
    helper=scope(bind)
    if not helper or helper.type!="function_declaration" or bind.parent.parent!=field(helper,"body"):
        return
    fn=txt(field(helper,"name"))
    if not fn or not fn[0].islower():
        return
    result=field(helper,"result")
    if not result or len(result.named_children)!=2 or txt(result.named_children[0]) not in {
            "*"+a+".PublicKey" for a,p in active.items() if p=="crypto/rsa"}:
        return
    returns=[n for n in nodes(helper) if n.type=="return_statement"]
    ok=[n for n in returns if n.named_children and [txt(x) for x in n.named_children[0].named_children]==[key,"nil"]]
    if len(ok)!=1 or ok[0].parent!=bind.parent or any(
            n!=ok[0] and not txt(n).startswith("return nil,") for n in returns):
        return
    flag=txt(field(bind,"left").named_children[1])
    for x in after(bind,key):
        if x.parent.type=="expression_list" and x.parent.parent==ok[0]:
            continue
        guard=bind.next_named_sibling
        if (not guard or guard.type!="if_statement" or txt(field(guard,"condition"))!="!"+flag
                or field(guard,"alternative") or not (guard.start_byte<x.start_byte<guard.end_byte)
                or x.parent.type!="argument_list" or txt(field(x.parent.parent,"function"))!="fmt.Errorf"):
            return
    calls=[x for x in refs(root,fn) if x!=field(helper,"name")]
    if len(calls)!=1 or calls[0].parent.type!="call_expression":
        return
    call=calls[0].parent
    decl,alias=assignment(call)
    if not decl or field(call,"function")!=calls[0]:
        return
    uses=after(decl,alias)
    if len(uses)!=1:
        return
    oaep=direct_call(uses[0])
    if not oaep or len(args(oaep))!=5 or args(oaep)[2]!=uses[0]:
        return
    target=field(oaep,"function")
    rsa=txt(receiver(oaep))
    if active.get(rsa)!="crypto/rsa" or txt(target)!=rsa+".EncryptOAEP":
        return
    aes=args(oaep)[3]
    if aes.type!="identifier" or scope(oaep)!=scope(decl):
        return
    out,_=assignment(oaep)
    if not out or out.parent!=decl.parent:
        return
    for use in after(decl,txt(aes)):
        kdf=direct_call(use)
        if not kdf or args(kdf)!=[use]:
            return
        pkg=txt(receiver(kdf))
        api=txt(field(field(kdf,"function"),"field"))
        if (active.get(pkg),api) not in {("crypto/aes","NewCipher"),
                ("github.com/tink-crypto/tink-go/v2/kwp/subtle","NewKWP")}:
            return
        # A local shadow in the caller invalidates the package proof.
        if any(x.parent.type!="selector_expression" for p in (pkg,rsa) for x in refs(scope(decl),p)):
            return
        bound,_=assignment(kdf)
        if not bound or bound.parent!=decl.parent or after(bound,txt(aes))!=[aes]:
            return
        return f"{fn} return at line {line(ok[0])} to caller line {line(call)}, {api} key at line {line(kdf)} carried by EncryptOAEP at line {line(oaep)}"


def trace(root, call, method, active):
    stmt,name=assignment(call)
    if not stmt:
        return
    if method=="ParseCertificate":
        proof=cert_argument(root,stmt,name,active)
        if proof:
            return CryptoRole.CERTIFICATE_IDENTITY,proof
    elif method in {"ParsePKIXPublicKey","ParsePKCS8PrivateKey"}:
        proof=exchange(stmt,active)
        if proof:
            return CryptoRole.KEY_ESTABLISHMENT,proof
        if method=="ParsePKIXPublicKey":
            proof=returned_key(root,stmt,name,active)
            if proof:
                return CryptoRole.KEY_TRANSPORT,proof
