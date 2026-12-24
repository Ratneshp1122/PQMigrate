"""Experimental, advisory Python alias analysis. Never modifies files or existing answers."""
import ast,copy
from .matrix import infer_rsa_operations

def candidate(source):
    tree=ast.parse(source)
    resolved=infer_rsa_operations(source,"review.py")
    if any(r.role.value!="unknown" for r in resolved):return resolved
    functions=[n for n in tree.body if isinstance(n,ast.FunctionDef)]
    if len(functions)!=1:return resolved
    fn=functions[0]
    if fn.decorator_list or fn.args.vararg or fn.args.kwarg or fn.args.defaults or fn.args.kwonlyargs:return resolved
    params={a.arg for a in fn.args.args if a.annotation is not None}
    if len(params)!=1:return resolved
    origin=next(iter(params))
    aliases={origin:0}
    bound={a.arg for a in fn.args.args+fn.args.posonlyargs}
    for stmt in fn.body[:-1]:
        branch=isinstance(stmt,ast.If)
        if branch:
            if stmt.orelse or not isinstance(stmt.test,ast.Name) or len(stmt.body)!=1:return resolved
            stmt=stmt.body[0]
        if not (isinstance(stmt,ast.Assign) and len(stmt.targets)==1 and isinstance(stmt.targets[0],ast.Name)
                and isinstance(stmt.value,ast.Name) and stmt.value.id in aliases):return resolved
        lhs,rhs=stmt.targets[0].id,stmt.value.id
        if branch:
            if lhs not in aliases or lhs==origin:return resolved
            continue
        if lhs in bound or aliases[rhs]>=2:return resolved
        bound.add(lhs)
        aliases[lhs]=aliases[rhs]+1
    ret=fn.body[-1]
    if isinstance(ret,ast.If):
        if ret.orelse or len(ret.body)!=1 or not isinstance(ret.test,ast.Name):return resolved
        ret=ret.body[0]
    if not isinstance(ret,ast.Return) or not isinstance(ret.value,ast.Call):return resolved
    call=ret.value
    if not isinstance(call.func,ast.Attribute) or not isinstance(call.func.value,ast.Name):return resolved
    if not aliases.get(call.func.value.id) or call.keywords or any(not isinstance(a,(ast.Constant,ast.Name)) for a in call.args):return resolved
    if any(isinstance(x,(ast.Global,ast.Nonlocal,ast.Delete,ast.NamedExpr)) for x in ast.walk(fn)):return resolved
    call.func.value.id=origin
    return infer_rsa_operations(source,"review.py",tree=tree)
