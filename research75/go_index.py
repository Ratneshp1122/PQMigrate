"""P03-P05. Bounded Go evidence overlay. Never execute go list or repository code."""
from collections import defaultdict,Counter
from pathlib import Path
import json,re
from tree_sitter import Language,Parser
import tree_sitter_go
from .dataset import digest,load,read,OUT,STUDY,safe,snapshot,canonical
from scripts.export_role_replay import production_candidate

PARSER=Parser(Language(tree_sitter_go.language()))


def walk(n):
    stack=[n]
    while stack:
        n=stack.pop()
        yield n
        stack.extend(reversed(n.named_children))


def field(n,key):
    return n.child_by_field_name(key) if n else None


def text(n):
    return n.text.decode("utf8") if n else ""


def refs(n,name):
    return [x for x in walk(n) if x.type=="identifier" and text(x)==name]


def imports(root):
    out={}
    for decl in root.named_children:
        if decl.type!="import_declaration":continue
        for spec in walk(decl):
            if spec.type!="import_spec":continue
            pkg=text(field(spec,"path")).strip('"\x60')
            alias=text(field(spec,"name")) or pkg.split("/")[-1]
            if alias=="_" :continue
            if alias=="." or alias in out:return {}
            out[alias]=pkg
    return out


def body(n):
    while n and n.type not in {"function_declaration","method_declaration","func_literal"}:
        n=n.parent
    return n


def selector(call):
    fn=field(call,"function")
    if not fn or fn.type!="selector_expression" or field(fn,"operand").type!="identifier":return "",""
    return text(field(fn,"operand")),text(field(fn,"field"))


def arguments(n):
    a=field(n,"arguments")
    return [x for x in a.named_children if x.type!="comment"] if a else []


def clean(scope,alias):
    return all(x.parent.type in {"selector_expression","qualified_type"} and
               field(x.parent,"operand")==x for x in refs(scope,alias))


def bind(call):
    if call.parent.type!="expression_list" or call.parent.named_children!=[call]:return None,""
    stmt=call.parent.parent
    left=field(stmt,"left")
    if not left or len(left.named_children) not in {1,2}:return None,""
    name=left.named_children[0]
    if name.type!="identifier" or text(name)=="_":return None,""
    return stmt,text(name)


def owners(path,raw):
    # CODEOWNERS is review routing only. Only unambiguous anchored prefixes.
    chosen=[]
    for line in raw.splitlines():
        row=line.split("#")[0].split()
        if len(row)<2:continue
        pat=row[0]
        if pat=="*" or (pat.startswith("/") and (("/"+path).startswith(pat) if pat.endswith("/") else "/"+path==pat)):
            chosen=row[1:]
    return chosen


def join(asset,requirements,settings,reviewers):
    scope=[s for s in settings if s["repository"]==asset["repository"] and s["commit"]==asset["commit"]
           and (asset["path"]==s["prefix"] or asset["path"].startswith(s["prefix"].rstrip("/")+"/"))]
    cfg=scope[0] if len(scope)==1 else {}
    return dict(asset=asset["id"],reviewers=reviewers,owner=cfg.get("owner"),service=cfg.get("service"),
                configuration=cfg.get("configuration"),dependencies=requirements)


class Index:
    def __init__(self,root,files):
        self.root=root
        self.files=files
        self.modules={}
        self.versions={}
        self.paths=defaultdict(list)
        self.unsafe=set()
        self.edges=defaultdict(set)
        self.cache={}
        self.aliases={}
        for path in files:
            if Path(path).name!="go.mod":continue
            module=self.raw(path).decode()
            m=re.search(r"(?m)^module\s+(\S+)",module)
            if not m:continue
            directory=Path(path).parent
            self.modules[directory]=m[1]
            self.versions[directory]=dict(re.findall(r"(?m)^\s*(?:require\s+)?([\w./-]+)\s+(v\d+\.\d+\.\S+)",module))
            for dep in re.findall(r"(?m)^\s*(?:replace\s+)?([\w./-]+)(?:\s+v\S+)?\s+=>",module):
                self.versions[directory].pop(dep,None)
        self.units={}
        for path in files:
            if not path.endswith(".go") or path.endswith("_test.go") or "vendor" in Path(path).parts:continue
            base=next((d for d in Path(path).parents if d in self.modules),None)
            if base is None:continue
            pkg=(Path(self.modules[base])/Path(path).parent.relative_to(base)).as_posix()
            self.units[path]=(pkg,base)
            self.paths[pkg].append(path)
            raw=self.raw(path)
            if (b"//go:build" in raw or b"// +build" in raw or
                    re.search(r"_(?:windows|linux|darwin|arm64|amd64|386|freebsd|wasm|ppc64|s390x)\.go$",path)):
                self.unsafe.add(pkg)
            # Header-only index. Full syntax is checked for every attempted link.
            head=re.split(rb"(?m)^(?:func|type|const|var)\s",raw,1)[0]
            tree=PARSER.parse(head).root_node
            aliases=imports(tree)
            self.aliases[path]=aliases
            self.edges[pkg].update(aliases.values())

    def raw(self,path):
        data=safe(self.root,path).read_bytes()
        if digest(data)!=self.files[path]:raise ValueError("Source drift: "+path)
        return data

    def tree(self,path):
        if path not in self.cache:self.cache[path]=PARSER.parse(self.raw(path)).root_node
        return self.cache[path]

    def resolve(self,path,call):
        alias,fn=selector(call)
        if not body(call) or self.tree(path).has_error:return
        if not fn or not fn[0].isupper() or not clean(body(call),alias):return
        pkg=imports(self.tree(path)).get(alias)
        if not pkg or pkg not in self.paths or pkg in self.unsafe:return
        own,base=self.units[path]
        if own==pkg:return
        seen=set()
        todo=[pkg]
        while todo:
            dep=todo.pop()
            if dep==own:return
            if dep not in seen:
                seen.add(dep)
                todo.extend(self.edges.get(dep,()))
        defs=[]
        for other in self.paths[pkg]:
            if self.units[other][1]!=base:return
            root=self.tree(other)
            if root.has_error:return
            declared=next((text(n.named_children[0]) for n in root.named_children if n.type=="package_clause"),None)
            if declared!=pkg.split("/")[-1]:return
            for n in root.named_children:
                if n.type=="function_declaration" and text(field(n,"name"))==fn:defs.append((other,n))
        if len(defs)==1:return defs[0]

    def requirements(self,path):
        pkg,base=self.units[path]
        result={}
        for dep in self.aliases[path].values():
            matches=[m for m in self.versions[base] if dep==m or dep.startswith(m+"/")]
            if matches:
                module=max(matches,key=len)
                result[module]=self.versions[base][module]
        return result

    def trace(self,path,line,col):
        if path not in self.units:return
        root=self.tree(path)
        if root.has_error:return
        call=next((n for n in walk(root) if n.type=="call_expression" and tuple(n.start_point)==(line-1,col)),None)
        if not call:return
        alias,method=selector(call)
        scope=body(call)
        if not scope or scope.type=="func_literal" or imports(root).get(alias)!="crypto/x509" or not clean(scope,alias):return
        kind={"ParseCertificate":"Certificate","ParsePKCS1PrivateKey":"PrivateKey","ParsePKCS1PublicKey":"PublicKey"}.get(method)
        if not kind:return
        stmt,key=bind(call)
        if not stmt or stmt.parent.type!="statement_list":return
        if stmt.type=="assignment_statement":
            # Only a nil fallback without an alternate branch or inner binding.
            branch=stmt.parent.parent.parent
            if (branch.type!="if_statement" or field(branch,"alternative") or field(branch,"initializer")
                    or re.sub(r"\s","",text(field(branch,"condition")))!=key+"==nil"
                    or field(branch,"consequence")!=stmt.parent.parent):return
            siblings=branch.parent
            if siblings.type!="statement_list":return
            prior=[n for n in siblings.named_children if n.start_byte<branch.start_byte and n.type!="comment"][-1:]
            if len(prior)!=1 or prior[0].type!="short_var_declaration" or text(field(prior[0],"left"))!=key:return
        elif stmt.type!="short_var_declaration":return
        later=[x for x in refs(scope,key) if x.start_byte>=stmt.end_byte]
        if len(later)!=1 or body(later[0])!=scope:return
        use=later[0]
        if use.parent.type=="return_statement":return
        if use.parent.type=="expression_list" and use.parent.parent.type=="return_statement":
            vals=use.parent.named_children
            if vals[0]!=use or len(vals)>2 or (len(vals)==2 and text(vals[1])!="nil"):return
            if scope.type!="function_declaration" or stmt.type!="short_var_declaration":return
            if stmt.parent.parent!=field(scope,"body") or use.parent.parent.parent!=stmt.parent:return
            for ret in walk(scope):
                if ret.type=="return_statement" and ret!=use.parent.parent and not text(ret).startswith("return nil,"):return
            result=field(scope,"result")
            if not result:return
            if result.type=="parameter_list":
                if len(result.named_children)!=len(vals):return
                typ=field(result.named_children[0],"type")
            else:typ=result
            if not self.typed(path,typ,kind):return
            return self.returned(path,scope,kind)
        if use.parent.type!="argument_list":return
        client=use.parent.parent
        if client.type!="call_expression":return
        resolved=self.resolve(path,client)
        if not resolved:return
        other,helper=resolved
        params=field(helper,"parameters").named_children
        if len(params)!=len(arguments(client)) or any(len(p.children_by_field_name("name"))!=1 for p in params):return
        param=params[arguments(client).index(use)]
        if not self.typed(other,field(param,"type"),kind):return
        return self.sink(other,helper,text(field(param,"name")),kind,client,"argument")

    def typed(self,path,typ,kind):
        prefix,_,actual=text(typ).partition(".")
        return (prefix.startswith("*") and actual==kind and imports(self.tree(path)).get(prefix[1:])==
                ("crypto/x509" if kind=="Certificate" else "crypto/rsa"))

    def returned(self,path,helper,kind):
        pkg=self.units[path][0]
        name=text(field(helper,"name"))
        found=[]
        for other,mapping in self.aliases.items():
            if pkg not in mapping.values():continue
            for call in walk(self.tree(other)):
                if call.type!="call_expression" or selector(call)[1]!=name:continue
                if self.resolve(other,call)!=(path,helper):return
                stmt,var=bind(call)
                if not stmt or stmt.type!="short_var_declaration":return
                found.append(self.sink(other,body(call),var,kind,call,"return",stmt.end_byte))
        if len(found)==1:return found[0]

    def sink(self,path,scope,var,kind,call,direction,start=0):
        block=field(scope,"body")
        if not block:return
        uses=[x for x in refs(block,var) if x.start_byte>=start]
        allowed={"selector_expression","argument_list"}
        if kind=="Certificate":allowed.add("literal_element")
        if any(body(u)!=scope or u.parent.type not in allowed for u in uses):return
        proof=[]
        for u in uses:
            target=u.parent.parent
            role=None
            if u.parent.type=="selector_expression" and field(u.parent,"operand")==u and kind=="Certificate":
                op=text(field(u.parent,"field"))
                if op in {"VerifyHostname","Verify","CheckSignatureFrom"} and target.type=="call_expression":
                    role="certificate_identity"
            elif kind!="Certificate" and target.type=="call_expression" and u.parent.type=="argument_list":
                alias,op=selector(target)
                if imports(self.tree(path)).get(alias)!="crypto/rsa" or not clean(scope,alias):return
                pos=arguments(target).index(u)
                if (kind,op,pos,len(arguments(target))) in {("PrivateKey","SignPKCS1v15",1,4),("PrivateKey","SignPSS",1,5),
                       ("PublicKey","VerifyPKCS1v15",0,4),("PublicKey","VerifyPSS",0,5)}:role="signature"
                else:return
            if role:proof.append(dict(role=role,direction=direction,consumer=path,sink=op,line=u.start_point.row+1,
                                        call_line=call.start_point.row+1,source_sha256=self.files[path]))
        if proof and len({x["role"] for x in proof})==1:return proof[0]


def run(settings=()):
    records=load("assets")
    current={r["id"]:r["role"] for r in load("predictions")}
    root=snapshot("after","hashicorp__vault")
    files={r["path"]:r["sha256"] for r in read(Path("runtime/d70s-after/hashicorp__vault/provenance.json"))["source_files"]}
    index=Index(root,files)
    raw=(root/".github/CODEOWNERS").read_text("utf8")
    result=[]
    for x in records:
        if x["repository"]!="hashicorp__vault" or not production_candidate(x["path"]):continue
        path=x["path"]
        item=join(x,index.requirements(path) if path in index.units else {},settings,owners(path,raw))
        item.update(path=path,line=x["line"],baseline=current[x["id"]],proposal=None)
        if current[x["id"]]=="unknown":item["proposal"]=index.trace(path,x["line"],x["column"])
        result.append(item)
    todo=[r for r in result if r["baseline"]=="unknown"]
    if len(todo)!=55:raise ValueError("Scope drift")
    (OUT/"vault-enrichment.json").write_bytes(canonical(result))
    (OUT/"go-index.json").write_bytes(canonical(dict(aliases=index.aliases,modules={str(p):v for p,v in index.modules.items()})))
    summary=dict(modules=len(index.modules),packages=len(index.paths),files=len(index.units),reviewed=len(todo),
                 codeowners_sha256=digest(raw.encode()),with_dependency_versions=sum(bool(r["dependencies"]) for r in result),
                 with_review_routing=sum(bool(r["reviewers"]) for r in result),confirmed_owners=sum(bool(r["owner"]) for r in result),
                 candidates=[dict(path=r["path"],line=r["line"],evidence=r["proposal"]) for r in todo if r["proposal"]])
    (STUDY/"P05_VAULT.json").write_bytes(canonical(summary))
    print(summary)


if __name__=="__main__":
    import sys
    run(read(Path(sys.argv[1])) if len(sys.argv)>1 else ())
