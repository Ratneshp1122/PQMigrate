"""Third paired inventory baseline. Named call nodes only, no receiver inference."""
from importlib.metadata import version
import re
from ast_grep_py import SgRoot
from research80.external import EXT,read,rows,STUDY,snapshot,safe,digest,json,Path,time
RULE=r"(?i)\b(sign|verify|encrypt|decrypt|generate_key|generateKeyPair|getInstance|createSign|createVerify|createHash|createHmac|sha256|sha512|SignPSS|VerifyPSS|GenerateKey|SignPKCS1v15|VerifyPKCS1v15|NewCipher|doFinal|new_from_slice|deriveKey|exchange|encapsulate|decapsulate)\s*\("
LANG={".py":"python",".go":"go",".rs":"rust",".java":"java",".ts":"typescript",".tsx":"tsx"}
def run(row):
    name,group=row["repository"],row["group"]
    folder=Path("runtime/d70s-"+group)/name
    root=snapshot(group,name)
    prov=read(folder/"provenance.json")
    if prov["snapshot_sha256"]!=row["snapshot"]:raise ValueError("Revision mismatch")
    files={}
    hits=set()
    errors=0
    n=0
    start=time.monotonic()
    for item in prov["source_files"]:
        path=item["path"]
        suffix=Path(path).suffix.lower()
        if suffix not in EXT:continue
        data=safe(root,path).read_bytes()
        if digest(data)!=item["sha256"]:raise ValueError("Changed input")
        files[path]=item["sha256"]
        if time.monotonic()-start>=300:continue
        lang=LANG.get(suffix,"javascript")
        kind={"python":"call","java":"method_invocation"}.get(lang,"call_expression")
        try:
            tree=SgRoot(data.decode("utf8"),lang).root()
            errors+=int(tree.find(kind="ERROR") is not None)
            for call in tree.find_all(kind=kind):
                if re.search(RULE,call.text().split("(",1)[0]+"("):
                    hits.add((path,call.range().start.line+1))
            n+=1
        except (ValueError,UnicodeError,RuntimeError):errors+=1
    pq=set()
    for r in read(folder/"report.json")["records"]:
        loc=r["finding"]["location"]
        if loc["file_path"] in files:pq.add((loc["file_path"],loc["line_number"]))
    seconds=round(time.monotonic()-start,2)
    return dict(repository=name,commit=row["commit"],manifest=digest(json.dumps(files,sort_keys=True).encode()),files=len(files),
                scanned=n,errors=errors,seconds=seconds,status="timeout" if seconds>=300 else "partial" if errors else "reported",
                lines=len(hits) if seconds<300 else None,common_lines=len(hits & pq) if seconds<300 else None)
if __name__=="__main__":
    entries=[r for r in rows(STUDY/"D70s_REPLAY.csv") if r["group"]=="batch" or r["repository"]=="hashicorp__vault"]
    results=[]
    for entry in entries:
        results.append(run(entry))
        print(entry["repository"],results[-1]["status"],flush=True)
    (STUDY/"D99_AST.json").write_text(json.dumps(dict(version=version("ast-grep-py"),rule=RULE,results=results),indent=2))
