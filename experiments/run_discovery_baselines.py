"""Unscored Python discovery baseline outputs; never execute target code."""
import argparse, ast, hashlib, json, platform, re, time
from pathlib import Path
from pqc_migration_tool.resolver.context_inference import infer_rsa_operations
METHODS = {"sign", "verify", "encrypt", "decrypt"}

def predict(source, engine):
    if engine == "regex_call":
        return [{"line": source.count("\n", 0, m.start()) + 1, "column": m.start()-source.rfind("\n", 0, m.start())-1, "operation":m.group(1), "role":None} for m in re.finditer(r"\.\s*(sign|verify|encrypt|decrypt)\s*\(", source)]
    tree = ast.parse(source)
    if engine == "import_lookup":
        return [{"line":n.lineno,"column":n.col_offset,"operation":None,"role":None} for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom)) and any(x in ast.unparse(n) for x in ("cryptography", "Crypto", "jwt", "rsa", "hashlib", "hmac"))]
    if engine == "ast_method":
        return [{"line":n.lineno,"column":n.col_offset,"operation":n.func.attr,"role":None} for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in METHODS]
    return [{"line":r.evidence_line,"column":r.evidence_col,"operation":r.operation.value,"role":r.role.value} for r in infer_rsa_operations(source,tree=tree)]

def run(root):
    rows=[]
    for path in sorted(root.rglob("*.py")):
        if path.is_symlink(): continue
        raw=path.read_bytes()
        for engine in ("import_lookup","regex_call","ast_method","full_rsa"):
            start=time.perf_counter()
            row={"path":path.relative_to(root).as_posix(),"source_sha256":hashlib.sha256(raw).hexdigest(),"engine":engine,"scope":"inventory_leads" if engine=="import_lookup" else "call_candidates"}
            try: row.update(status="ok",predictions=predict(raw.decode("utf-8-sig"),engine))
            except SyntaxError as e: row.update(status="parse_failure",error=str(e),predictions=[])
            except Exception as e: row.update(status="failure",error=str(e),predictions=[])
            row["elapsed_seconds"]=time.perf_counter()-start;rows.append(row)
    return {"schema":"discovery-development-v1","claim":"Unscored development outputs; no real-code accuracy or role equivalence claim. Regex locations identify the dot, AST/full identify call starts; scoring needs span normalization.","python":platform.python_version(),"runner_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"rows":rows}

if __name__ == "__main__":
    ap=argparse.ArgumentParser();ap.add_argument("root",type=Path);ap.add_argument("output",type=Path);a=ap.parse_args()
    with a.output.open("x",encoding="utf8") as f:json.dump(run(a.root),f,indent=2)
