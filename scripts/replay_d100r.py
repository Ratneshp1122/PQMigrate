"""Rerun pinned D80 inputs and account for the D42 cohort separately."""
import csv,json,os,sys,subprocess,shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from compare_d41 import read,save,sites
from compare_d50 import guard

ROOT=Path("docs/research/study44")
BASE=Path("runtime/d100r")
def run(row):
    group,name=row["group"],row["repository"]
    old=Path("runtime/d70s-"+group)/name
    out=BASE/group/name
    out.mkdir(parents=True,exist_ok=True)
    src=Path("runtime/d41-input")/name/"repository"
    pin=old/"pin.json"
    if group=="batch":src=Path("runtime/d41-batch")/name/"source"
    elif group=="extra":
        src=Path("runtime/d70-input")/name/"repository"
        pin=src.parent/"meta.json"
    elif name=="paramiko__paramiko":src=Path("../study44-workspace/repos")/name
    env=dict(os.environ,PRIVATE_ONLY="true",PQMIGRATE_CACHE_DIR=str(out.resolve()))
    for k in ["PQMIGRATE_CBOM_FILE","PQMIGRATE_KEY_METADATA","PQMIGRATE_BUSINESS_CONTEXT"]:env.pop(k,None)
    if "--check" not in sys.argv:
        with (out/"scan.log").open("w") as log:
            proc=subprocess.run([sys.executable,"-X","utf8",str(BASE/"engine/worker/scan_runner.py"),str(src),str(out),str(pin)],env=env,stdout=log,stderr=log,timeout=3600)
        if proc.returncode and (old/"report.json").exists():raise RuntimeError(name)
    if not (old/"report.json").exists():
        if "2 MB" not in (out/"scan.log").read_text("utf8") or (out/"report.json").exists():raise RuntimeError(name)
        return dict(row,before=0,fixed=0,previous=0,current=0,engine="",snapshot=""),[]
    a,b=[read(x/"report.json") for x in (old,out)]
    x,y=[read(d/"provenance.json") for d in (old,out)]
    if any(x.get(k)!=y.get(k) for k in ("source_commit","source_files")) or a["errors"]!=b["errors"]:raise ValueError(name+" drift")
    left,right=sites(a),sites(b)
    guard(left,right)
    if left.keys()!=right.keys():raise ValueError("Changed sites")
    fixed=sites(read(Path("runtime/d42-"+group)/name/"report.json")) if group!="extra" else {}
    if fixed:guard(fixed,right)
    def count(keys,report):return sum(report[k]["role"]!="unknown" for k in keys)
    if count(left,left)!=int(row["answered"]) or len(left)!=int(row["sites"]):raise ValueError("Count drift")
    changes=[dict(group=group,repository=name,path=k[0],line=k[1],column=k[2],primitive=k[3],operation=k[4],old=left[k]["role"],
        new=right[k]["role"],fixed=k in fixed,proof=right[k]["context_evidence"]) for k in sorted(right) if left[k]["role"]!=right[k]["role"]]
    print(group,name,len(changes),flush=True)
    return dict(row,before=len(left)-sum(v["role"]=="unknown" for v in left.values()),answered=count(right,right),fixed=len(fixed),
        previous=count(fixed,left),current=count(fixed,right),engine=y["analyzer_tree_sha256"],snapshot=y["snapshot_sha256"]),changes

if __name__=="__main__":
    if "--check" not in sys.argv:
        dest=BASE/"engine"
        dest.mkdir(parents=True,exist_ok=False)
        for folder in ("scanner","resolver","mapper","risk","report","schema","exporters","knowledge","worker"):
            shutil.copytree(folder,dest/folder,ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy("__init__.py",dest)
    rows=list(csv.DictReader((ROOT/"D80_REPLAY.csv").open()))
    assert len(rows)==len({(r["group"],r["repository"]) for r in rows})==57
    with ThreadPoolExecutor(3) as pool:
        results=list(pool.map(run,sorted(rows,key=lambda r:-int(r["sites"]))))
    data=[r for r,c in results]
    assert len({r["engine"] for r in data if r["engine"]})==1
    original=[r for r in data if r["group"]=="batch"]
    assert sum(r["fixed"] for r in original)==623 and sum(r["previous"] for r in original)==314
    print("Original",sum(r["current"] for r in original))
    save(ROOT/"D100R_REPLAY.csv",data)
    save(ROOT/"D100R_CHANGES.csv",[x for r,c in results for x in c])
