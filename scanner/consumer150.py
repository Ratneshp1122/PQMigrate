"""Bounded, source-only consumer evidence. Never infer a private-key role from a field name."""
import re
from pathlib import Path
from tree_sitter import Parser,Language
import tree_sitter_go
from .java_typed import walk,text

def parse(data):
    return Parser(Language(tree_sitter_go.language())).parse(data).root_node

def field(node,name):
    return node.child_by_field_name(name)

def cert_fields(root):
    return {text(field(x,'field')) for x in walk(root) if x.type=='selector_expression'}

def traces(root):
    """Trace first straight-line call after a parse. No propagation past assignment or branch."""
    if root.has_error:return
    imports={}
    for n in walk(root):
        if n.type=='import_spec':
            pkg=text(field(n,'path')).strip('"')
            imports[text(field(n,'name')) or pkg.split('/')[-1]]=pkg
    for block in walk(root):
        if block.type!='statement_list':continue
        state={}
        for stmt in block.named_children:
            if stmt.type=='comment':continue
            if stmt.type=='if_statement' and state and re.fullmatch(
                r'if\s+\w+\s*!=\s*nil\s*\{\s*return[^{};]*\s*\}',text(stmt)):
                continue
            if stmt.type=='short_var_declaration':
                lhs=field(stmt,'left').named_children
                rhs=field(stmt,'right').named_children
                if len(rhs)==1:
                    v=rhs[0]
                    if v.type=='call_expression' and len(lhs)==2:
                        fn=text(field(v,'function')).split('.')
                        if len(fn)==2 and imports.get(fn[0])=='crypto/x509' and fn[1].startswith('Parse'):
                            state={text(lhs[0]):(v.start_point.row+1,fn[1])}
                            continue
                    if len(lhs)==1 and v.type=='identifier' and text(v) in state:
                        state[text(lhs[0])]=state[text(v)]
                        continue
            calls=[]
            if stmt.type in {'expression_statement','short_var_declaration','return_statement','assignment_statement'}:
                calls=[x for x in walk(stmt) if x.type=='call_expression']
            if len(calls)==1:
                call=calls[0]
                consumer=text(field(call,'function'))
                for i,a in enumerate(field(call,'arguments').named_children):
                    if text(a) in state and text(a)!='_' and re.fullmatch(r'\w+(?:\.\w+)?',consumer):
                        line,method=state[text(a)]
                        yield dict(line=line,source=method,consumer=consumer,argument=i,
                            package=imports.get(consumer.split('.')[0],''),use_line=call.start_point.row+1)
            state.clear()

def cross_package(tree,items):
    """Link exact module import, unique public function and typed certificate parameter as a review hint."""
    modules={}
    for item in items:
        p=Path(item['path'])
        if p.name=='go.mod':
            m=re.search(r'(?m)^module\s+([^\s]+)',(tree/p).read_text(errors='replace'))
            if m:modules[p.parent]=m[1]
    defs={}
    observations=[]
    for item in items:
        p=Path(item['path'])
        if p.suffix!='.go':continue
        data=(tree/p).read_bytes()
        if b'crypto/x509' not in data:continue
        root=parse(data)
        observations.extend(dict(x,path=p.as_posix()) for x in traces(root))
        module=next((m for m in p.parents if m in modules),None)
        if module is None or root.has_error or p.name.endswith('_test.go'):continue
        pkg=(modules[module]+'/'+p.parent.relative_to(module).as_posix()).removesuffix('/.')
        for f in root.named_children:
            if f.type!='function_declaration':continue
            name=text(field(f,'name'))
            if name[:1].isupper():
                defs.setdefault((pkg,name),[]).append((p.as_posix(),text(field(f,'parameters'))))
    for row in observations:
        targets=defs.get((row['package'],row['consumer'].split('.')[-1]),[])
        if len(targets)==1 and row['argument']==0 and re.match(r'\(\w+\s+\*x509\.Certificate\s*[,)]',targets[0][1]):
            row['candidate_path']=targets[0][0]
    return observations

def review_hints(tree,items):
    observations=cross_package(tree,items)
    for row in observations:
        row['kind']='cross-package' if row.get('candidate_path') else 'wrapper'
        row['decision']='review_only'
    return observations
