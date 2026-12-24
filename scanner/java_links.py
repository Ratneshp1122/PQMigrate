"""Link direct Java certificate helper arguments across cached compilation units."""
from collections import defaultdict
from dataclasses import replace
from .java_typed import walk, text


def summarize(root, rows):
    if b"KeyPair" not in root.text:
        return [], []
    package = next((text(n).split()[-1].rstrip(";") for n in root.named_children
                    if n.type=="package_declaration"), "")
    imports = {text(n).split()[-1].rstrip(";").split(".")[-1]: text(n).split()[-1].rstrip(";")
               for n in root.named_children if n.type=="import_declaration"}
    def qualify(name):
        return imports.get(name, (package+"." if package else "")+name)

    targets = {tuple(r[:2]) for r in rows if r[3:5]==["generate","unknown"]}
    # Method overloads can forward a parameter unchanged to another overload.
    # Only follow return calls whose constructor discriminates the target uniquely.
    signatures, forwards = {}, []
    definitions, uses = [], []
    for cls in root.named_children:
        if cls.type!="class_declaration":
            continue
        owner = text(cls.child_by_field_name("name"))
        for method in cls.child_by_field_name("body").named_children:
            if method.type!="method_declaration":
                continue
            body = method.child_by_field_name("body")
            if not body:
                continue
            params = method.child_by_field_name("parameters").named_children
            result = text(method.child_by_field_name("type"))
            cert = imports.get(result,result) in {"java.security.cert.X509Certificate",
                "org.bouncycastle.cert.X509CertificateHolder"}
            proof = []
            if cert:
                for i,p in enumerate(params):
                    kind = text(p.child_by_field_name("type"))
                    # Negative slots encode a public accessor, never a whole pair.
                    if any(x.type=="assignment_expression" and text(x.child_by_field_name("left"))==
                           text(p.child_by_field_name("name")) for x in walk(body)):
                        continue
                    if imports.get(kind,kind)=="java.security.PublicKey":
                        name = text(p.child_by_field_name("name"))
                        for expr in walk(body):
                            if expr.type!="method_invocation" or text(expr.child_by_field_name("object"))!=name:
                                continue
                            outer=expr.parent
                            for _ in range(3):
                                if not outer or outer.type!="argument_list":
                                    break
                                sink=outer.parent
                                if (text(expr.child_by_field_name("name"))=="getEncoded" and
                                       text(sink.child_by_field_name("name"))=="setSubjectPublicKeyInfo"):
                                    proof.append(-i-1)
                                    break
                                outer=sink.parent
                        continue
                    if imports.get(kind,kind)!="java.security.KeyPair":
                        continue
                    name = text(p.child_by_field_name("name"))
                    for expr in walk(body):
                        if (expr.type=="method_invocation" and text(expr.child_by_field_name("object"))==name
                                and text(expr.child_by_field_name("name")) in {"getPrivate","getPublic"}):
                            proof.append(i)
                            break
            index = len(definitions)
            types = tuple(text(p.child_by_field_name("type")) for p in params)
            signatures[index] = types
            if cert and len(body.named_children)==1 and body.named_children[0].type=="return_statement":
                ret=body.named_children[0]
                call=ret.named_children[0] if ret.named_children else None
                if call and call.type=="method_invocation" and not call.child_by_field_name("object"):
                    args=call.child_by_field_name("arguments").named_children
                    constructors={j:text(arg.child_by_field_name("type")) for j,arg in enumerate(args)
                                  if arg.type=="object_creation_expression"}
                    for i,p in enumerate(params):
                        kind = imports.get(types[i],types[i])
                        if kind not in {"java.security.KeyPair","java.security.PublicKey"}:
                            continue
                        for j,arg in enumerate(args):
                            if constructors and arg.type=="identifier" and text(arg)==text(p.child_by_field_name("name")):
                                def slot(pos):
                                    return -pos-1 if kind=="java.security.PublicKey" else pos
                                forwards.append((index,slot(i),qualify(owner),text(call.child_by_field_name("name")),
                                                 len(args),slot(j),constructors))
            definitions.append([qualify(owner),text(method.child_by_field_name("name")),len(params),proof,
                                method.start_point.row+1])
            if not targets:
                continue
            for block in walk(body):
                if block.type!="block":
                    continue
                pairs = {}
                for stmt in block.named_children:
                    decl = stmt.child_by_field_name("declarator")
                    value = decl.child_by_field_name("value") if decl else None
                    if value and (value.start_point.row+1,value.start_point.column) in targets:
                        pairs[text(decl.child_by_field_name("name"))] = [value.start_point.row+1,value.start_point.column]
                        continue
                    if not pairs:
                        continue
                    for n in walk(stmt):
                        if n.type!="identifier" or text(n) not in pairs:
                            continue
                        site = pairs.pop(text(n))
                        public = (n.parent.type=="method_invocation" and text(n.parent.child_by_field_name("name"))=="getPublic"
                                  and n.parent.child_by_field_name("object")==n and not n.parent.child_by_field_name("arguments").named_children)
                        if public:
                            n=n.parent
                        if n.parent.type!="argument_list" or n.parent.parent.type!="method_invocation":
                            continue
                        call = n.parent.parent
                        receiver = text(call.child_by_field_name("object")) or owner
                        if not receiver[0].isupper() or "." in receiver:
                            continue
                        args = n.parent.named_children
                        uses.append([site,qualify(receiver),text(call.child_by_field_name("name")),
                                     len(args),(-1-args.index(n) if public else args.index(n)),call.start_point.row+1])
    for index,i,owner,method,count,j,constructors in forwards:
        matches=[k for k,d in enumerate(definitions) if d[:3]==[owner,method,count]
                 and all(signatures[k][pos]==kind for pos,kind in constructors.items())]
        if len(matches)==1 and j in definitions[matches[0]][3]:
            definitions[index][3].append(i)
    return definitions,uses


def link(units, findings):
    definitions = defaultdict(list)
    for path,(defs,_) in units.items():
        for owner,method,arity,positions,line in defs:
            definitions[owner,method,arity].append((positions,path,line))
    evidence = {}
    for path,(_,calls) in units.items():
        for site,owner,method,arity,i,line in calls:
            choices = definitions[owner,method,arity]
            local = [entry for entry in choices if entry[1]==path]
            if local:
                choices = local
            if (choices and len({item[1] for item in choices})==1
                    and all(i in positions for positions,_,_ in choices)):
                _,source,where = choices[0]
                detail = " (all overloads agree)" if len(choices)>1 else ""
                evidence[(str(path),*site)] = f"{owner}.{method} at line {line}, certificate helper {source.name}:{where}{detail}"
    from ..schema.models import CryptoRole, ConfidenceLevel
    for f in findings:
        proof = evidence.get((f.filepath,f.line,f.col))
        if proof and f.inference.role == CryptoRole.UNKNOWN:
            f.inference = replace(f.inference,role=CryptoRole.CERTIFICATE_IDENTITY,
                                  confidence=ConfidenceLevel.INFERRED,
                                  evidence=f.inference.evidence+"; inferred from "+proof)
