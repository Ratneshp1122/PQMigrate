"""D70 follow-up scopes; keep failures and old labels intact."""
from pathlib import Path
import subprocess, csv, os, sys, json
from score_d49 import score, digest


version="75" if "--75" in sys.argv else "70s" if "--70s" in sys.argv else "70r" if "--70r" in sys.argv else "70"


def run(name, source, pin=None):
    target=Path(f"runtime/d{version}-validation")/name
    target.mkdir(parents=True,exist_ok=True)
    engine="70s" if version=="75" else version
    command=[sys.executable,"-X","utf8",f"runtime/d{engine}-engine/worker/scan_runner.py",str(source),str(target)]
    if pin:
        command.append(str(pin))
    with (target/"scan.log").open("w") as log:
        subprocess.run(command,check=True,stdout=log,stderr=log,timeout=1500,env=dict(os.environ,PRIVATE_ONLY="true",PQMIGRATE_CACHE_DIR=str(target.resolve())))
    return json.loads((target/"report.json").read_text("utf8")),json.loads((target/"provenance.json").read_text("utf8"))


if __name__=="__main__":
    root=Path("../PQMigrate-Blind")
    out=Path("docs/research/study44")
    report,prov=run("regression",root/"src")
    if digest(root/"SHA256SUMS")!="9753F6212ED3AAAFDCEF267FAE8F08A8C55D905BF11A378D1E30BD2D9D8FC017":
        raise ValueError("Changed manifest")
    scanned={"src/"+x["path"]:x["sha256"].upper() for x in prov["source_files"]}
    for line in (root/"SHA256SUMS").read_text("utf-8-sig").splitlines():
        expected,path=line.split(maxsplit=1)
        if digest(root/path)!=expected or (path.startswith("src/") and scanned.get(path)!=expected):
            raise ValueError("Changed source")
    with (root/"gold.csv").open(encoding="utf-8-sig") as stream:
        result=score(csv.DictReader(stream),report)
    result["engine"]=prov["analyzer_tree_sha256"]
    result["scope"]="Exposed regression cases. No independent D70 accuracy claim."
    (out/f"D{version}_REGRESSION.json").write_text(json.dumps(result,indent=2),"utf8")
    print({k:v for k,v in result.items() if k!="targets"},flush=True)
    lang={}
    for ext in sorted({Path(r["path"]).suffix for r in result["targets"]}):
        with (root/"gold.csv").open(encoding="utf-8-sig") as stream:
            stats=score([r for r in csv.DictReader(stream) if r["path"].endswith(ext)],report)
            lang[ext]={k:v for k,v in stats.items() if k not in {"targets","errors"}}
    (out/f"D{version}_BY_LANGUAGE.json").write_text(json.dumps(lang,indent=2),"utf8")
    rows=[]
    for name,subset in [("Cyan4973__xxHash","lib"),("jedisct1__libsodium","src"),("apple__swift-crypto","Sources")]:
        pool=Path("runtime/d70-input")/name
        report,prov=run(name,pool/"repository"/subset,pool/"meta.json")
        rows.append(dict(repository=name,path=subset,commit=prov["source_commit"],snapshot=prov["snapshot_sha256"],
                         files=report["language_inventory"]["files"],leads=len(report["language_inventory"]["leads"]),errors=report["errors"]))
        (out/f"D{version}_SUBSETS.json").write_text(json.dumps(rows,indent=2),"utf8")
        print(rows[-1],flush=True)

