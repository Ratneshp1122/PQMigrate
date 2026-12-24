"""D79. WSL-only paired inventory comparison, with local rules and no target execution."""
import csv,hashlib,json,os,signal,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
from research75.dataset import read,rows,STUDY,snapshot,safe,digest

ROOT=Path.cwd()
OUT=ROOT/"runtime/d79"
RULES=["experiments/semgrep-discovery.yml","experiments/study44/semgrep-multilingual-discovery.yml"]
EXT={".py",".js",".ts",".tsx",".jsx",".go",".java",".rs",".mjs",".cjs"}
ARCHIVE="a9e05cf3a78cdb3a2a5cb7fb55fcc2e8d53a6d35519e1b15444432065716a0cc"


def execute(cmd,work,env):
    start=time.monotonic()
    proc=subprocess.Popen(cmd,cwd=work,env=env,start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        stdout,stderr=proc.communicate(timeout=300)
        code=proc.returncode
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid,signal.SIGKILL)
        stdout,stderr=proc.communicate()
        code=124
    return code,stdout,round(time.monotonic()-start,2)


def compare(entry,tmp,sem,crypto,env):
    name=entry['repository']
    group=entry['group']
    folder=Path(f"runtime/d70s-{group}")/name
    prov=read(folder/"provenance.json")
    if prov["snapshot_sha256"]!=entry["snapshot"]:raise ValueError("Pin mismatch")
    root=snapshot(group,name)
    dest=tmp/name
    dest.mkdir()
    files={}
    for item in prov["source_files"]:
        p=item["path"]
        if Path(p).suffix.lower() not in EXT:continue
        data=safe(root,p).read_bytes()
        if digest(data)!=item["sha256"]:raise ValueError("Source mismatch")
        file=safe(dest,p)
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(data)
        files[p]=item["sha256"]
    (dest/".semgrepignore").write_text("# scan every materialized source\n")
    result=dict(repository=name,commit=entry["commit"],files=len(files),manifest=digest(json.dumps(files,sort_keys=True).encode()))
    pq=set()
    for r in read(folder/"report.json")["records"]:
        loc=r["finding"]["location"]
        if loc["file_path"] in files:pq.add((loc["file_path"],loc["line_number"]))
    result["pqmigrate_lines"]=len(pq)
    cfg=[v for path in RULES for v in ("--config",str(ROOT/path))]
    for label,cmd in [("semgrep",sem+["scan",*cfg,"--metrics=off","--disable-version-check","--json","--jobs","1","--no-git-ignore","--project-root",str(dest),str(dest)]),
                      ("cryptoscan",[str(crypto),"scan",str(dest),"--format","json","--output",str(tmp/"crypto.json")])]:
        toolenv=env.copy()
        if label=="semgrep":toolenv["PYTHONPATH"]=str(Path(sem[-1]).parents[1]/"lib/python3.13/site-packages")
        code,raw,elapsed=execute(cmd,tmp,toolenv)
        status="timeout" if code==124 else "failed"
        hits=set()
        errors=scanned=None
        if label=="cryptoscan" and (tmp/"crypto.json").exists():
            raw=(tmp/"crypto.json").read_bytes()
            (tmp/"crypto.json").unlink()
        try:
            data=json.loads(raw)
            if label=="semgrep":
                points=[(r["path"],r["start"]["line"]) for r in data["results"]]
                errors=len(data["errors"])
                scanned=len(data["paths"]["scanned"])
            else:
                points=[(r["file"],r["line"]) for r in data["findings"] or []]
                errors=len(data.get("errors") or [])
                if data["tool"]["version"]!="1.5.0":raise ValueError("Unexpected version")
            for filename,line in points:
                path=Path(filename)
                if path.is_absolute():path=path.relative_to(dest)
                elif path.parts and path.parts[0]==name:path=Path(*path.parts[1:])
                if path.as_posix() in files:hits.add((path.as_posix(),int(line)))
            if code==0:status="partial" if errors or (scanned is not None and scanned<len(files)) else "reported"
        except (TypeError,ValueError,KeyError):pass
        result[label]=dict(status=status,exit=code,seconds=elapsed,scanned=scanned,errors=errors,
                           lines=len(hits) if status in ("reported","partial") else None,
                           common_lines=len(hits & pq) if status in ("reported","partial") else None)
    (OUT/(name+".json")).write_text(json.dumps(result))
    print(name,result["semgrep"],result["cryptoscan"],flush=True)
    return result


def run():
    OUT.mkdir(exist_ok=True,parents=True)
    semroot=Path(os.environ["D79_SEMGREP"]).resolve()
    archive=Path(os.environ["D79_CRYPTOSCAN"])
    if digest(archive.read_bytes())!=ARCHIVE:raise ValueError("Archive mismatch")
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        env=dict(PATH="/usr/bin:/bin",HOME=temp,SEMGREP_SEND_METRICS="off",SEMGREP_ENABLE_VERSION_CHECK="0",
                 LC_ALL="C.UTF-8",PYTHONDONTWRITEBYTECODE="1")
        sem=["/usr/bin/python3.13",str(semroot/"bin/pysemgrep")]
        version=execute(sem+["--version"],tmp,dict(env,PYTHONPATH=str(semroot/"lib/python3.13/site-packages")))[1].decode().strip()
        if version!="1.183.0":raise RuntimeError("Semgrep unavailable or wrong version")
        crypto=tmp/"cryptoscan"
        with tarfile.open(archive) as t:crypto.write_bytes(t.extractfile("cryptoscan").read())
        crypto.chmod(0o700)
        selected=[r for r in rows(STUDY/"D70s_REPLAY.csv") if r["group"]=="batch" or r["repository"]=="hashicorp__vault"]
        results=[]
        for entry in sorted(selected,key=lambda x:int(x["files"])):
            results.append(compare(entry,tmp,sem,crypto,env))
        data=dict(semgrep=version,cryptoscan="1.5.0",rules={p:digest(Path(p).read_bytes()) for p in RULES},
                  timeout_seconds=300,unit="distinct candidate source lines, inventory only",results=results)
        (STUDY/"D79_INVENTORY.json").write_text(json.dumps(data,indent=2)+"\n")


if __name__=="__main__":run()
