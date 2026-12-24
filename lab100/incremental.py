"""Bounded Python incremental analysis. Unknown dispatch requires a full scan."""
import ast,hashlib
from collections import defaultdict

def index(files):
    imports=defaultdict(set)
    symbols={}
    for module,source in files.items():
        tree=ast.parse(source)
        if any(isinstance(n,(ast.Import,ast.ImportFrom)) and n not in tree.body for n in ast.walk(tree)):
            raise ValueError("Full scan required for local imports")
        for node in tree.body:
            if isinstance(node,ast.ImportFrom):
                if node.level or any(a.name=="*" for a in node.names):raise ValueError("Full scan required")
                imports[node.module].add(module)
            elif isinstance(node,ast.Import):
                for a in node.names:imports[a.name].add(module)
            elif isinstance(node,(ast.FunctionDef,ast.ClassDef,ast.AsyncFunctionDef)):
                symbols[module,node.name]=hashlib.sha256(ast.dump(node).encode()).hexdigest()
        if any(isinstance(n,ast.Name) and n.id in ("__import__","importlib","eval","exec") for n in ast.walk(tree)):
            raise ValueError("Full scan required")
    return imports,symbols

def update(old,new,previous,analyze,engine_changed=False):
    if set(old)!=set(previous):raise ValueError("Incomplete cache")
    dirty={m for m in set(old)|set(new) if old.get(m)!=new.get(m)}
    try:
        a,x=index(old)
        b,y=index(new)
        changed=sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k))
        todo=list(dirty)
        while todo:
            m=todo.pop()
            for caller in (a[m]|b[m])-dirty:
                dirty.add(caller)
                todo.append(caller)
    except (ValueError,SyntaxError):
        changed=[]
        engine_changed=True
    if engine_changed:dirty=set(old)|set(new)
    result={m:previous[m] for m in new if m not in dirty}
    if new.keys() & dirty:
        fresh=analyze(new,sorted(new.keys() & dirty))
        if set(fresh)!=new.keys() & dirty:raise ValueError("Partial rescan")
        result.update(fresh)
    return result,dict(invalidated=sorted(dirty),symbols=changed,full=engine_changed)
