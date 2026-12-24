"""Straight-line local JCA lifetimes. Forget state across control flow or escape."""
import re


def text(n):
    return n.text.decode("utf8") if n else ""


def operations(root, configurations):
    factories = {(r[0], r[1]): r for r in configurations}
    pending = [root]
    while pending:
        block = pending.pop()
        pending.extend(block.named_children)
        if block.type != "block":
            continue
        state = {}
        for stmt in block.named_children:
            if stmt.type.endswith("comment"):
                continue
            decl = stmt.child_by_field_name("declarator")
            if decl and len(stmt.children_by_field_name("declarator")) != 1:
                state.clear()
                continue
            expr = decl.child_by_field_name("value") if decl else None
            if stmt.type in {"expression_statement","return_statement"} and stmt.named_children:
                expr = stmt.named_children[0]
                if expr.type == "assignment_expression":
                    state.pop(text(expr.child_by_field_name("left")), None)
                    expr = expr.child_by_field_name("right")
            if not expr or expr.type != "method_invocation":
                state.clear()
                continue
            pos = (expr.start_point.row+1,expr.start_point.column)
            if decl and pos in factories:
                row = factories[pos]
                state[text(decl.child_by_field_name("name"))] = (row, None)
                continue
            name = text(expr.child_by_field_name("object"))
            method = text(expr.child_by_field_name("name"))
            if name not in state:
                state.clear()
                continue
            row, mode = state[name]
            args = expr.child_by_field_name("arguments").named_children
            family = row[5].split(".")[-2]
            if family == "Signature" and method in {"initSign","initVerify"}:
                state[name] = (row, {"initSign":"sign","initVerify":"verify"}[method])
            elif family == "Cipher" and method == "init" and len(args) >= 2:
                flag = text(args[0]).removeprefix("javax.crypto.")
                state[name] = (row, {"Cipher.ENCRYPT_MODE":"encrypt","Cipher.DECRYPT_MODE":"decrypt"}.get(flag))
            elif family == "KeyAgreement" and method == "init":
                state[name] = (row, "init")
            elif family == "KeyAgreement" and mode == "init" and method == "doPhase":
                state[name] = (row, "exchange")
            elif method in {"update","updateAAD"}:
                continue
            else:
                op = {("Signature","sign","sign"):"sign", ("Signature","verify","verify"):"verify",
                      ("Cipher","encrypt","doFinal"):"encrypt", ("Cipher","decrypt","doFinal"):"decrypt",
                      ("KeyAgreement","exchange","generateSecret"):"exchange",
                      ("MessageDigest",None,"digest"):"hash",
                      ("KeyPairGenerator",None,"generateKeyPair"):"generate"}.get((family,mode,method))
                if op:
                    role = "encryption" if family=="Cipher" and row[2].startswith("AES") else row[4]
                    yield [*pos,row[2],op,role,f"{name}.{method} using {family} configured at line {row[0]}"]
                else:
                    state[name] = (row, None)

def key_uses(root, rows):
    """Follow a fresh local pair through accessors to same-block JCA initializers.

    Require an identified engine and the correct accessor. Any rebind, control
    boundary with a use, or contradictory use leaves the pair undecided.
    """
    setups = {(r[0], r[1]): r for r in rows if r[3] == "configure"}
    targets = {(r[0], r[1]): r for r in rows if r[3] == "generate"}
    if not targets:
        return
    pending = [root]
    while pending:
        block = pending.pop()
        pending.extend(block.named_children)
        if block.type != "block":
            continue
        keys, engines, uses, conflicts = {}, {}, {}, set()
        aliases = {}
        for statement in block.named_children:
            if statement.type.endswith("comment"):
                continue
            decl = statement.child_by_field_name("declarator")
            var = text(decl.child_by_field_name("name")) if decl else ""
            expr = decl.child_by_field_name("value") if decl else None
            if statement.type == "expression_statement" and statement.named_children:
                expr = statement.named_children[0]
            if expr and expr.type == "assignment_expression":
                left = expr.child_by_field_name("left")
                var = text(left) if left.type=="identifier" else ""
                expr = expr.child_by_field_name("right")
            if var:
                engines.pop(var,None)
                aliases.pop(var,None)
                if var in keys:
                    conflicts.add(var)
            if not expr or expr.type != "method_invocation":
                if statement.type not in {"local_variable_declaration","expression_statement"}:
                    engines.clear()
                    for key in keys:
                        if re.search(r"\b"+re.escape(key)+r"\b",text(statement)):
                            conflicts.add(key)
                continue
            pos = (expr.start_point.row+1,expr.start_point.column)
            if pos in setups and var:
                engines[var] = setups[pos][5].split(".")[-2]
            if pos in targets and var and decl:
                keys[var] = targets[pos]
                uses[var] = []
                continue
            receiver = text(expr.child_by_field_name("object"))
            if decl and receiver in keys and text(expr.child_by_field_name("name")) in {"getPrivate","getPublic"}:
                if not expr.child_by_field_name("arguments").named_children:
                    aliases[var] = (receiver,text(expr))
            for a in expr.child_by_field_name("arguments").named_children:
                if text(a) in aliases and text(expr.child_by_field_name("name")) not in {"initSign","initVerify","init","doPhase"}:
                    conflicts.add(aliases[text(a)][0])
            method = text(expr.child_by_field_name("name"))
            family = engines.get(receiver)
            args = expr.child_by_field_name("arguments").named_children
            if not args:
                continue
            for key in keys:
                relevant = [(i,aliases.get(text(a),(None,text(a)))[1]) for i,a in enumerate(args)
                            if aliases.get(text(a),(None,))[0]==key or re.search(r"\b"+re.escape(key)+r"\b",text(a))]
                for index,argument in relevant:
                    if method not in {"init","initSign","initVerify","doPhase"}:
                        continue
                    role = {("Signature","initSign",0,key+".getPrivate()"):"signature",
                            ("Signature","initVerify",0,key+".getPublic()"):"signature",
                            ("KeyAgreement","init",0,key+".getPrivate()"):"key_establishment",
                            ("KeyAgreement","doPhase",0,key+".getPublic()"):"key_establishment"}.get(
                                (family,method,index,argument))
                    if role:
                        uses[key].append((role,pos[0],method))
                    else:
                        conflicts.add(key)
        for key,row in keys.items():
            if key in conflicts or len({u[0] for u in uses[key]}) != 1:
                continue
            role, line, method = uses[key][0]
            row[4] = role
            row[5] += f"; inferred from {method} at line {line}"

