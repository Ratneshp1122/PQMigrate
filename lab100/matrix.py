"""Generated regression matrix, kept strictly outside independent research."""
from itertools import product
from hashlib import sha256
from pathlib import Path
import json,ast,collections
import sys, types
if "pqc_migration_tool" not in sys.modules:
    pkg=types.ModuleType("pqc_migration_tool")
    pkg.__path__=[str(Path(__file__).resolve().parents[1])]
    sys.modules[pkg.__name__]=pkg
from pqc_migration_tool.resolver.context_inference import infer_rsa_operations

def scenarios():
    module="cryptography.hazmat.primitives.asymmetric"
    for op,style,mode,flow,block,render in product(["sign","verify","encrypt","decrypt"],range(4),["typed","duck","other","shadow"],range(4),range(2),range(2)):
        cls="RSAPrivateKey" if op in ("sign","decrypt") else "RSAPublicKey"
        imp,ref=[(f"from {module} import rsa","rsa."+cls),(f"from {module} import rsa as backend","backend."+cls),
                 (f"from {module}.rsa import {cls}",cls),(f"from {module}.rsa import {cls} as Key","Key")][style]
        annotation={"typed":": "+ref,"duck":"","other":": UserRecord","shadow":": "+ref}[mode]
        prelude="class UserRecord: pass\n"
        steps=["","tmp = obj\n","tmp = obj\nactive = tmp\n","active = obj\nif flag:\n    active = obj\n"][flow]
        receiver=["obj","tmp","active","active"][flow]
        if mode=="shadow":steps="obj = UserRecord()\n"+steps
        args=dict(sign="message, pad, hash_fn",verify="signature, message, pad, hash_fn",
                  encrypt="message, pad",decrypt="ciphertext, pad")[op]
        call=f"{receiver}.{op}({args})"
        if render:call=f"{receiver}.{op}(\n    {args},\n)"
        statements=steps+("if flag:\n    " if block else "")+"return "+call
        source=imp+"\n"+prelude+f"def process(obj{annotation}, flag, message, pad, hash_fn, signature, ciphertext):\n"+"\n".join("    "+line for line in statements.splitlines())+"\n"
        yield dict(id=sha256(source.encode()).hexdigest(),source=source,operation=op,mode=mode,style=style,flow=flow,
                   block=block,render=render,expected=({"sign":"signature","verify":"signature","encrypt":"encryption","decrypt":"encryption"}[op] if mode=="typed" else "unknown"))

def check(case):
    source=case["source"]
    ast.parse(source)
    hits=[r.role.value for r in infer_rsa_operations(source,"matrix.py") if r.operation.value==case["operation"]]
    return hits or ["unknown"]

def run():
    cases=list(scenarios())
    assert len({c["id"] for c in cases})==len(cases)==1024
    stats=collections.Counter()
    results={}
    for x in cases:
        predictions=check(x)
        result="matched" if predictions==[x["expected"]] else "abstained" if predictions==["unknown"] else "unexpected"
        stats[x["mode"]+"/"+result]+=1
        results[x["id"]]=predictions
    print(stats)
    Path("runtime/d100/fixtures.json").write_text(json.dumps(cases))
    Path("docs/research/study44/D99_MATRIX.json").write_text(json.dumps(dict(scope="1024 synthetic combinations of seven axes. Developer expectations only. No independent labels.",results=results,stats=stats),sort_keys=True,indent=2))
if __name__=="__main__":run()
