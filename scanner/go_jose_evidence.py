"""Local Go JOSE consumer evidence for unresolved crypto/x509 imports."""
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
import re
from tree_sitter import Parser,Language
import tree_sitter_go
from .java_typed import walk,text
from ..schema.models import CryptoRole,ConfidenceLevel

def field(n,key):
    return n.child_by_field_name(key)

def package_api(folder,parser):
    defs=defaultdict(list)
    for path in folder.glob("*.go"):
        if path.name.endswith("_test.go") or path.is_symlink():continue
        data=path.read_bytes()
        if not any(k in data for k in (b"ParseSigned",b"ParseEncrypted",b"DetachedVerify",b"Verify(",b"Decrypt(")):continue
        root=parser.parse(data).root_node
        if root.has_error or not any(x.type=="package_clause" and text(x).split()==["package","jose"] for x in root.named_children):continue
        for n in root.named_children:
            if n.type not in {"function_declaration","method_declaration"}:continue
            name=text(field(n,"name"))
            receiver=field(n,"receiver")
            typ=text(field(receiver.named_children[0],"type")).strip("*") if receiver else ""
            defs[typ,name].append((text(field(n,"result")),path.name,n.start_point.row+1))
    return defs

def consumers(root,defs):
    if root.has_error or not any(x.type=="package_clause" and text(x).split()==["package","jose"] for x in root.named_children):return
    for method in root.named_children:
        if method.type!="function_declaration":continue
        nodes=list(walk(method))
        objects={}
        keys={}
        arrays={}
        writes=defaultdict(list)
        for n in nodes:
            if n.type in {"assignment_statement","short_var_declaration","range_clause"} and field(n,"left"):
                for v in field(n,"left").named_children:
                    writes[text(v)].append(n)
            if n.type!="short_var_declaration":continue
            right=field(n,"right").named_children
            left=field(n,"left").named_children
            if len(right)!=1 or not left:continue
            var=text(left[0])
            expr=right[0]
            if expr.type=="composite_literal" and text(field(expr,"type"))=="[]interface{}":
                items=[text(item) for item in field(expr,"body").named_children]
                if items and all(v in keys for v in items):arrays[var]=(items,n)
            if expr.type!="call_expression" or len(left)!=2:continue
            fn=text(field(expr,"function"))
            if fn in ("x509.ParsePKIXPublicKey","x509.ParsePKCS8PrivateKey"):
                keys[var]=(expr,n)
            if fn in ("ParseSigned","ParseEncrypted"):
                kind="JSONWebSignature" if fn=="ParseSigned" else "JSONWebEncryption"
                match=defs["",fn]
                if len(match)==1 and re.fullmatch(r"\(\s*\*?"+kind+r"\s*,\s*error\s*\)",match[0][0]):
                    objects[var]=(kind,n)
        if any(x.type in {"func_literal","var_spec","type_spec"} and (x.type=="func_literal" or text(field(x,"name")) in set(keys)|set(objects)|set(arrays)) for x in nodes):continue
        for call in nodes:
            if call.type!="call_expression":continue
            fn=field(call,"function")
            if fn.type!="selector_expression":continue
            obj=text(field(fn,"operand"))
            name=text(field(fn,"field"))
            if obj not in objects or len(writes[obj])!=1:continue
            kind,decl=objects[obj]
            if not decl.end_byte<call.start_byte<decl.parent.end_byte:continue
            if len(defs[kind,name])!=1:continue
            parts=field(call,"arguments").named_children
            if not parts:continue
            arg=parts[-1]
            if (kind,name)==("JSONWebEncryption","Decrypt"):
                role=CryptoRole.KEY_TRANSPORT
            elif kind=="JSONWebSignature" and name in ("Verify","DetachedVerify"):
                role=CryptoRole.SIGNATURE
            else:continue
            selected=[text(arg)]
            if arg.type=="index_expression":
                arr=text(field(arg,"operand"))
                if arr not in arrays or len(writes[arr])!=1:continue
                selected,init=arrays[arr]
                loop=decl.parent
                while loop and loop.type!="for_statement":loop=loop.parent
                if not loop or loop.named_children[0].type!="range_clause":continue
                lhs=field(loop.named_children[0],"left")
                if not lhs or text(lhs.named_children[0])!=text(field(arg,"index")):continue
                if any(k.startswith(arr+"[") for k in writes) or init.end_byte>=decl.start_byte:continue
            for var in selected:
                if var not in keys or len(writes[var])!=1:continue
                expr,origin=keys[var]
                if not origin.end_byte<call.start_byte<origin.parent.end_byte:continue
                if any(x.type=="func_literal" or x.type=="identifier" and text(x) in ("ParseSigned","ParseEncrypted") and x.parent.type!="call_expression" for x in nodes):continue
                if role==CryptoRole.KEY_TRANSPORT and "ParsePKCS8PrivateKey" not in text(field(expr,"function")):continue
                yield (expr.start_point.row+1,expr.start_point.column),role,kind+"."+name+" at line "+str(call.start_point.row+1)

def refine(findings):
    files=defaultdict(dict)
    for item in findings:
        inf=item.inference
        if (inf and inf.role==CryptoRole.UNKNOWN and inf.operation.value=="parse" and str(item.filepath).endswith(".go")
            and "crypto/x509" in inf.evidence):
            files[Path(item.filepath)][item.line,item.col]=item
    parser=Parser(Language(tree_sitter_go.language()))
    packages={}
    for path,targets in files.items():
        data=path.read_bytes()
        if b"ParseSigned(" not in data and b"ParseEncrypted(" not in data:continue
        if path.parent not in packages:packages[path.parent]=package_api(path.parent,parser)
        evidence=defaultdict(set)
        for site,role,proof in consumers(parser.parse(data).root_node,packages[path.parent]):
            evidence[site].add((role,proof))
        for site,proofs in evidence.items():
            if site not in targets or len({r for r,_ in proofs})!=1:continue
            item=targets[site]
            role,proof=min(proofs,key=lambda x:x[1])
            item.inference=replace(item.inference,role=role,confidence=ConfidenceLevel.INFERRED,
                evidence=item.inference.evidence+"; inferred from "+proof)
