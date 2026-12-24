"""Possible call edges only. Never transfer a role from the function name."""
import ast


def wrapper_edges(path,raw,sites):
    try:
        module=ast.parse(raw)
    except (SyntaxError,ValueError,RecursionError):
        return
    defs={}
    for node in module.body:
        if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and not node.decorator_list:
            defs.setdefault(node.name,[]).append(node)
    blocked={n.id for n in ast.walk(module) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
    blocked.update(n.arg for n in ast.walk(module) if isinstance(n,ast.arg))
    blocked.update(n.asname or n.name.split(".")[0] for n in ast.walk(module) if isinstance(n,ast.alias))
    for name,options in defs.items():
        if name in blocked or len(options)!=1:
            continue
        fn=options[0]
        if any(isinstance(n,(ast.ClassDef,ast.Lambda,ast.FunctionDef,ast.AsyncFunctionDef)) and n!=fn for n in ast.walk(fn)):
            continue
        matches=[site for line,site in sites if fn.lineno<=line<=fn.end_lineno]
        if not matches:
            continue
        symbol=f"python:{path}:{name}"
        for site in matches:
            yield symbol,"contains_operation",site
        for n in ast.walk(module):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id==name:
                yield f"caller:{path}:{n.lineno}:{n.col_offset}","possible_call",symbol
