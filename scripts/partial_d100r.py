"""Secondary diagnostic. Exclude oversized files explicitly without claiming a full replay."""
from pathlib import Path
import os,sys,subprocess,json,hashlib,tempfile,shutil,csv
from compare_d41 import read,save,sites
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from worker.service import analysis_environment

root=Path("docs/research/study44")
def partial(name):
    base=Path("runtime/d70-input")/name
    out=Path("runtime/d100r/size-review")/name
    out.mkdir(parents=True,exist_ok=True)
    excluded=[]
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(tmp)
        repo=base/"repository"
        for folder,dirs,files in os.walk(repo):
            dirs[:]=[d for d in dirs if d!=".git" and not (Path(folder)/d).is_symlink()]
            for item in files:
                path=Path(folder)/item
                if path.is_symlink() or not path.is_file():continue
                rel=path.relative_to(repo)
                if path.stat().st_size>2000000:
                    excluded.append(dict(path=rel.as_posix(),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                    continue
                dest=source/rel
                dest.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(path,dest)
        with (out/"scan.log").open("w") as log:
            subprocess.run([sys.executable,"runtime/d100r/engine/worker/scan_runner.py",tmp,str(out),str(base/"meta.json")],
                env=dict(analysis_environment(),PRIVATE_ONLY="true",PQMIGRATE_CACHE_DIR=str(out.resolve())),timeout=600,check=True,stdout=log,stderr=log)
        report=read(out/"report.json")
        return dict(repository=name,omitted=excluded,files=report["files_scanned"],status="partial",sites=len(sites(report)),
                    errors=report["errors"],snapshot=read(out/"provenance.json")["snapshot_sha256"])
if __name__=="__main__":
    blocked=[r["repository"] for r in csv.DictReader((root/"D80_REPLAY.csv").open()) if r["status"]=="blocked_size_limit"]
    (root/"D100R_OMISSIONS.json").write_text(json.dumps([partial(n) for n in blocked],indent=2))
