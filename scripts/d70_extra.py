"""Run extra development scopes and preserve all incomplete outcomes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,sys,csv,json,subprocess

version="70s" if "--70s" in sys.argv else "70r" if "--70r" in sys.argv else "70"


def scan(meta):
    name=meta.parent.name
    pin=json.loads(meta.read_text())
    output=Path(f"runtime/d{version}-extra")/name
    output.mkdir(parents=True,exist_ok=True)
    row=dict(repository=name,commit=pin["source_commit"],status="failure",files=0,operations=0,answers=0,leads=0,errors="",engine="")
    try:
        env=dict(os.environ,PRIVATE_ONLY="true",PQMIGRATE_CACHE_DIR=str(output.resolve()))
        env.pop("PQMIGRATE_CBOM_FILE",None)
        with (output/"scan.log").open("w") as log:
            subprocess.run([sys.executable,"-X","utf8",f"runtime/d{version}-engine/worker/scan_runner.py",str(meta.parent/"repository"),str(output),str(meta)],check=True,timeout=1400,env=env,stdout=log,stderr=log)
        report=json.loads((output/"report.json").read_text("utf8"))
        prov=json.loads((output/"provenance.json").read_text("utf8"))
        row.update(files=report["files_scanned"],operations=report["role_coverage"]["eligible"],answers=report["role_coverage"]["answered"],
            leads=len(report["language_inventory"]["leads"]),errors=" | ".join(report["errors"])[:1200],
            status="partial" if report["errors"] else "complete",engine=prov["analyzer_tree_sha256"])
    except Exception as e:
        row["errors"]=type(e).__name__+" (see scan.log)"
    print(name,row["status"],flush=True)
    return row

if __name__=="__main__":
    with ThreadPoolExecutor(1 if version in {"70r","70s"} else 3) as pool:
        results=list(pool.map(scan,sorted(Path("runtime/d70-input").glob("*/meta.json"))))
    with open(f"docs/research/study44/D{version}_EXTRA.csv","w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]))
        w.writeheader();w.writerows(results)
