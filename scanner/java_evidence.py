"""Supplemental Java evidence for generated keys. Visit only unresolved methods.
Track one lifetime, through direct aliases and at most two local helper edges.
Certificate enrollment plus proof-of-possession is one identity workflow.
"""
from collections import defaultdict

from .java_consumers import BC,CERT,SIGN,AGREE,WRAP,consumer,field as f
from .java_typed import walk,text

ENC="encryption"

def args(n):
    a=f(n,"arguments")
    return [x for x in a.named_children if not x.type.endswith("comment")] if a else []

def name(n):
    return text(f(n,"name"))

def pos(n):
    return n.start_point.row+1,n.start_point.column

def unwrap(n):
    while n and n.type in ("cast_expression","parenthesized_expression"):
        n=n.named_children[-1]
    return n

def symbols(root):
    imports={}
    for node in root.named_children:
        if node.type=="import_declaration":
            path=text(node).split()[-1].rstrip(";")
            key=path.split(".")[-1]
            imports[key]=path if imports.get(key,path)==path else "?"
    for node in walk(root):
        if node.type in {"interface_declaration","class_declaration","enum_declaration","record_declaration","type_parameter"}:
            imports[name(node) or text(node.named_children[0])]="?"
    def qualify(t):
        base,dot,tail=t.partition(".")
        return imports.get(base,base)+dot+tail
    return qualify

def argument_role(call,i,side,types,q):
    parts=args(call)
    if call.type=="object_creation_expression":
        kind=q(text(f(call,"type")))
        if any(c.type=="class_body" for c in call.named_children):return
        if kind in {BC+"cert.X509v3CertificateBuilder",BC+"cert.X509v1CertificateBuilder"} and i==5 and side=="spki":return CERT
        if kind==BC+"pkcs.PKCS10CertificationRequestBuilder" and i==1 and side=="spki":return CERT
        if kind==BC+"cert.crmf.jcajce.JceAsymmetricValueDecryptorGenerator" and i==0 and side=="getPrivate":return WRAP
        if kind==BC+"jce.PKCS10CertificationRequest" and i==2 and side=="getPublic":return CERT
        if kind==BC+"cms.jcajce.JceKeyTransEnvelopedRecipient" and i==0 and side=="getPrivate":return WRAP
        if kind==BC+"cms.jcajce.JceKeyAgreeRecipientInfoGenerator" and ((i,side) in {(1,"getPrivate"),(2,"getPublic")}):return AGREE
        if kind==BC+"cms.jcajce.JceKeyTransRecipientInfoGenerator" and side=="getPublic":return WRAP
        if kind==BC+"jcajce.spec.DHUParameterSpec" and side in ("getPublic","getPrivate","pair"):return AGREE
        if kind==BC+"jcajce.BCFKSLoadStoreParameter.Builder" and i==1 and side in ("getPublic","getPrivate"):return SIGN
        if kind==BC+"openpgp.PGPKeyRingGenerator" and side=="pgp" and i in (0,1):return SIGN
        if kind==BC+"openpgp.PGPSecretKey" and i==1 and side=="pgp" and len(parts)>6:return SIGN
        if kind in {BC+"operator.jcajce.JceAsymmetricKeyWrapper",BC+"operator.jcajce.JceAsymmetricKeyUnwrapper"} and side in ("getPublic","getPrivate"):return WRAP
        return
    if call.type!="method_invocation":return
    receiver=f(call,"object")
    kind=types.get(text(receiver))
    member=name(call)
    if receiver and receiver.type=="object_creation_expression":kind=q(text(f(receiver,"type")))
    if member=="addRecipient" and kind==BC+"cms.jcajce.JceKeyAgreeRecipientInfoGenerator" and i==1 and side=="getPublic":return AGREE
    if member=="generateX509Certificate" and kind in {BC+"x509.X509V3CertificateGenerator",BC+"x509.X509V1CertificateGenerator"} and side=="getPrivate":return SIGN
    if member=="builder" and q(text(receiver))==BC+"its.jcajce.JcaETSIDataDecryptor" and side=="getPrivate" and i==0:return WRAP
    if member=="setPublicKey" and kind==BC+"jce.netscape.NetscapeCertRequest" and side=="getPublic" and i==0:return CERT
    if member=="setPublicKey" and receiver and receiver.type=="method_invocation" and name(receiver)=="setSubject":
        kind=types.get(text(f(receiver,"object")))
    if member=="setPublicKey" and kind in {BC+"cert.crmf.jcajce.JcaCertificateRequestMessageBuilder",BC+"x509.X509V3CertificateGenerator",BC+"x509.X509V1CertificateGenerator"} and side in ("getPublic","spki"):return CERT
    if member=="build" and kind==BC+"operator.jcajce.JcaContentVerifierProviderBuilder" and i==0 and side=="getPublic":return SIGN

def cert_subject(helper,param,q):
    body=f(helper,"body")
    key=name(param)
    if not body or not key:return False
    if any(n.type=="assignment_expression" and text(f(n,"left"))==key for n in walk(body)):return False
    for n in walk(body):
        if n.type!="method_invocation" or text(f(n,"object"))!=key or name(n)!="getPublic":continue
        ancestor=n.parent
        while ancestor and ancestor!=body:
            if ancestor.type=="argument_list":
                target=ancestor.parent
                if target.type=="object_creation_expression" and q(text(f(target,"type"))) in {BC+"cert.jcajce.JcaX509v3CertificateBuilder",BC+"cert.jcajce.JcaX509v1CertificateBuilder"} and len(args(target))>5 and args(target)[5]==n:return True
                if target.type=="method_invocation" and q(text(f(target,"object")))==BC+"asn1.x509.SubjectPublicKeyInfo" and name(target)=="getInstance":return True
            ancestor=ancestor.parent
    return False

def resolve(root,targets):
    if not targets or root.has_error:return {}
    q=symbols(root)
    answers={}
    for cls in root.named_children:
        if cls.type!="class_declaration":continue
        methods=defaultdict(list)
        for method in f(cls,"body").named_children:
            if method.type=="method_declaration":
                methods[name(method),len(f(method,"parameters").named_children)].append(method)

        def trace(method,origin,var,side,depth):
            body=f(method,"body")
            if not body or not var:return []
            assign=origin.type=="assignment_expression"
            scope=origin.parent.parent if assign or origin.type=="variable_declarator" else body
            if scope.type!="block":return []
            types={}
            bindings=list(f(method,"parameters").named_children)
            nodes=list(walk(body))
            bindings.extend(n for n in nodes if n.type=="variable_declarator")
            for d in bindings:
                t=q(text(f(d.parent if d.type=="variable_declarator" else d,"type")))
                types[name(d)]=t if name(d) not in types else "?"
            if types.get(var)=="?":return []
            if origin.type=="variable_declarator" and types.get(var) not in ("java.security.KeyPair","var"):return []
            if assign:
                fields=[d for stmt in f(cls,"body").named_children if stmt.type=="field_declaration"
                        for d in stmt.children_by_field_name("declarator") if name(d)==var]
                if var in types or len(fields)!=1 or q(text(f(fields[0].parent,"type")))!="java.security.KeyPair":return []
            aliases={var:side}
            facts=[]
            def value(x):
                x=unwrap(x)
                if not x:return
                if x.type=="identifier":return aliases.get(text(x))
                if x.type=="method_invocation":
                    obj=f(x,"object")
                    if not args(x) and name(x) in {"getPublic","getPrivate"} and aliases.get(text(obj))=="pair":
                        return name(x)
                    if not args(x) and name(x)=="getEncoded" and obj and value(obj)=="getPublic":return "encoded"
                    if name(x)=="getInstance" and q(text(obj))==BC+"asn1.x509.SubjectPublicKeyInfo" and len(args(x))==1 and value(args(x)[0])=="encoded":return "spki"
                if x.type=="object_creation_expression" and q(text(f(x,"type")))=="java.security.KeyPair" and [value(a) for a in args(x)]==["getPublic","getPrivate"]:
                    return "pair"
                if x.type=="object_creation_expression" and q(text(f(x,"type")))==BC+"openpgp.operator.jcajce.JcaPGPKeyPair" and any(value(a)=="pair" for a in args(x)):
                    return "pgp"
            for n in walk(scope):
                if n.start_byte<origin.end_byte:continue
                if n.type=="assignment_expression" and text(f(n,"left")) in aliases:
                    if text(f(n,"left"))==var and n.parent.parent==scope and f(n,"right").type=="method_invocation" and name(f(n,"right"))=="generateKeyPair":
                        aliases.pop(var)
                        continue
                    if text(f(n,"left"))!=var and n.parent.parent==scope:
                        aliases.pop(text(f(n,"left")))
                        continue
                    return []
                if n.type in {"lambda_expression","class_body","catch_formal_parameter","enhanced_for_statement"}:
                    if any(x.type=="identifier" and text(x) in aliases for x in walk(n)):return []
                if n.type=="variable_declarator":
                    alias=value(f(n,"value"))
                    if not alias and f(n,"value"):
                        for keytype,side_name in (("CompositePrivateKey","getPrivate"),("CompositePublicKey","getPublic")):
                            if types.get(name(n))==BC+"jcajce."+keytype:
                                val=f(n,"value")
                                if val.type=="object_creation_expression" and q(text(f(val,"type")))==types[name(n)] and any(value(a)==side_name for a in args(val)):
                                    alias=side_name
                                while val and val.type=="method_invocation":
                                    if name(val)==("addPrivateKey" if side_name=="getPrivate" else "addPublicKey") and args(val) and value(args(val)[0])==side_name:
                                        alias=side_name
                                    val=f(val,"object")
                    if alias and types.get(name(n))!="?" and n.parent.parent==scope:
                        aliases[name(n)]=alias
                if n.type not in {"method_invocation","object_creation_expression"}:continue
                parts=args(n)
                for i,part in enumerate(parts):
                    usage=value(part)
                    if not usage:continue
                    hit=consumer(part,usage,types,q)
                    role=hit[0] if hit else argument_role(n,i,usage,types,q)
                    if not role and n.type=="method_invocation" and text(f(n,"object")) in ("","this",name(cls)):
                        choices=methods.get((name(n),len(parts)),[])
                        if len(choices)==1:
                            helper=choices[0]
                            param=f(helper,"parameters").named_children[i]
                            if (q(text(f(helper,"type"))) in {"java.security.cert.X509Certificate",BC+"cert.X509CertificateHolder"}
                                and q(text(f(param,"type"))) in {"java.security.PublicKey","java.security.KeyPair"}
                                and usage in {"getPublic","pair"} and f(helper,"body") and
                                cert_subject(helper,param,q)):
                                role=CERT
                    if role:
                        facts.append((role,pos(n)[0],name(n) or text(f(n,"type"))))
                    elif depth and n.type=="method_invocation" and text(f(n,"object")) in ("","this",name(cls)):
                        choices=methods.get((name(n),len(parts)),[])
                        if len(choices)!=1:continue
                        helper=choices[0]
                        param=f(helper,"parameters").named_children[i]
                        expected={"pair":"java.security.KeyPair","getPublic":"java.security.PublicKey","getPrivate":"java.security.PrivateKey","spki":BC+"asn1.x509.SubjectPublicKeyInfo"}
                        if q(text(f(param,"type")))!=expected.get(usage):continue
                        if not any(c.type=="modifiers" and set(text(c).split())&{"private","static","final"} for c in helper.children):continue
                        for r,line,label in trace(helper,param,name(param),usage,depth-1):
                            facts.append((r,line,name(n)+" -> "+label))
            return facts

        for group in methods.values():
            for method in group:
                for n in walk(method):
                    if n.type!="method_invocation" or pos(n) not in targets:continue
                    decl=n.parent
                    if decl.type=="assignment_expression" and f(decl,"right")==n:
                        var=text(f(decl,"left"))
                    elif decl.type=="variable_declarator" and f(decl,"value")==n:var=name(decl)
                    else:continue
                    facts=trace(method,decl,var,"pair",2)
                    roles={r for r,_,_ in facts}
                    if not roles:continue
                    if roles=={CERT,SIGN} and all(r!=SIGN or label.endswith(("build","generateX509Certificate")) for r,_,label in facts):
                        # Preserve both observations. The subject public key identifies
                        # the certificate workflow, signing remains a distinct operation.
                        line,label=next((l,lab) for r,l,lab in facts if r==CERT)
                        sign=next(l for r,l,lab in facts if r==SIGN)
                        answers[pos(n)]=(CERT,f"{label} at line {line}; also signing builder at line {sign}")
                        continue
                    if len(roles)!=1:continue
                    role,line,label=facts[0]
                    answers[pos(n)]=(role,f"{label} at line {line}")
    return answers

def roundtrips(root,targets,q):
    """Match encrypt → decrypt → equality check of the original data in one block."""
    if q("Cipher")!="javax.crypto.Cipher":return {}
    found={}
    for block in walk(root):
        if block.type!="block":continue
        modes={}
        chains={}
        key_payload=set()
        for stmt in block.named_children:
            if stmt.type.endswith("comment"):continue
            for node in walk(stmt):
                if node.type=="method_invocation" and name(node)=="nextBytes":
                    key_payload.update(text(a) for a in args(node))
            if stmt.type in {"if_statement","expression_statement"}:
                test=f(stmt,"condition") or stmt
                for n in walk(test):
                    if n.type!="method_invocation" or name(n) not in {"areEqual","equals","assertArrayEquals"}:continue
                    if len(args(n))!=2:continue
                    a,b=map(text,args(n))
                    for plain,recovered in ((a,b),(b,a)):
                        if recovered in chains:
                            src,positions=chains[recovered]
                            if len(positions)==2 and src==plain:
                                for site,direction in zip(positions,("encrypt","decrypt")):
                                    if targets.get(site)==direction:
                                        found[site]=(ENC,f"cipher round trip at lines {positions[0][0]}, {positions[1][0]}; compared at line {pos(n)[0]}")
            if stmt.type=="if_statement":
                if any(x.type in ("assignment_expression","update_expression") or x.type=="method_invocation" and name(x)=="init" for x in walk(stmt)):
                    modes.clear()
                    chains.clear()
                continue
            if stmt.type=="expression_statement":
                expr=stmt.named_children[0]
                dest=None
                if expr.type=="assignment_expression":
                    dest=text(f(expr,"left"))
                    expr=f(expr,"right")
            elif stmt.type=="local_variable_declaration" and f(stmt,"declarator"):
                dest=name(f(stmt,"declarator"))
                expr=f(f(stmt,"declarator"),"value")
            else:
                chains.clear()
                modes.clear()
                continue
            if dest:
                if expr and any(x.type=="method_invocation" and name(x) in ("getEncoded","getKey","generateSecret","getPrivate","generateSeed") for x in walk(expr)):key_payload.add(dest)
                modes.pop(dest,None)
                chains={k:v for k,v in chains.items() if v[0]!=dest}
            if not expr or expr.type!="method_invocation":
                chains.pop(dest,None)
                continue
            receiver=text(f(expr,"object"))
            parts=args(expr)
            if name(expr)=="init" and len(parts)>=2:
                modes[receiver]=text(parts[0]).removeprefix("javax.crypto.")
            elif name(expr)=="doFinal" and dest and parts and parts[0].type=="identifier":
                src=text(parts[0])
                prev=chains.pop(src,None)
                mode=modes.pop(receiver,None)
                chains.pop(dest,None)
                if mode=="Cipher.ENCRYPT_MODE" and src not in key_payload:chains[dest]=(src,[pos(expr)])
                if mode=="Cipher.DECRYPT_MODE" and prev and len(prev[1])==1:
                    chains[dest]=(prev[0],prev[1]+[pos(expr)])
            else:
                chains.pop(dest,None)
    return found

def refine_findings(findings,parser):
    """Only revisit unresolved operations after the existing link pass."""
    from pathlib import Path
    from dataclasses import replace
    from ..schema.models import CryptoRole, ConfidenceLevel
    files=defaultdict(dict)
    for item in findings:
        if (item.inference.role==CryptoRole.UNKNOWN and str(item.filepath).endswith(".java")
                and item.inference.operation.value in {"generate","encrypt","decrypt"}):
            files[item.filepath][item.line,item.col]=item
    for path,items in files.items():
        root=parser.parse(Path(path).read_bytes()).root_node
        if root.has_error:continue
        operations={site:item.inference.operation.value for site,item in items.items()}
        results=resolve(root,{key for key,op in operations.items() if op=="generate"})
        if any(op!="generate" for op in operations.values()):
            results.update(roundtrips(root,operations,symbols(root)))
        for key,(role,proof) in results.items():
            item=items[key]
            item.inference=replace(item.inference,role=CryptoRole(role),confidence=ConfidenceLevel.INFERRED,
                evidence=item.inference.evidence+"; inferred from "+proof)
