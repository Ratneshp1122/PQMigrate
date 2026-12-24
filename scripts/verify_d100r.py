"""Read-only consistency check of the new study outputs and working build."""
import csv,io,json,hashlib,zipfile
from pathlib import Path
from replay_d100r import ROOT,BASE,read,sites,guard
from publish_d100r import require,digest,rows

def verify():
    summary=read(ROOT/"D100R_STATUS.json")
    replay=rows("D100R_REPLAY.csv")
    ext=rows("D100R_PUBLIC.csv")
    data=read(Path("frontend/src/pages/evidence100.json"))
    dash=read(Path("frontend/src/roleReplay.json"))
    require(dash["rows"]==summary["segment"] and data["references"]["scanner"]==summary,"Dashboard mismatch")
    assets=Path("frontend/dist/assets")
    for pattern,match in [("EvidencePage-*.js",data["id"]),("DashboardPage-*.js",summary["engine"])]:
        bundle,=list(assets.glob(pattern))
        require(match in bundle.read_text("utf8"),"Missing built study")
    views={v["title"]:v["rows"] for v in data["views"]}
    offline=(ROOT/"D100R_OFFLINE.html").read_text("utf8")
    require(len(views)==15 and all(title in offline for title in views),"Offline pages")
    for k,h in views["Reports"]:require(digest(ROOT/k)==h and h in offline,"Checksum mismatch")
    require(len(views["Repositories"])==len(ext)+len(replay),"Missing rows")
    for source,display in zip(replay+ext,views["Repositories"]):
        if not source["engine"]:continue
        if "group" in source:
            out=BASE/source["group"]/source["repository"]
            old=Path("runtime/d70s-"+source["group"])/source["repository"]
            a=sites(read(old/"report.json"))
            b=sites(read(out/"report.json"))
            guard(a,b)
            require(a.keys()==b.keys() and read(old/"provenance.json")["source_files"]==read(out/"provenance.json")["source_files"],"Replay drift")
        else:
            out=BASE/"public"/source["repository"].replace("/","__")/"output"
            b=sites(read(out/"report.json"))
        require(read(out/"provenance.json")["analyzer_tree_sha256"]==summary["engine"],"Engine drift")
        require(display[3:]==[str(sum(x["role"]!="unknown" for x in b.values())),str(len(b))],"Stale dashboard")
    sets=[]
    for who in "AB":
        with zipfile.ZipFile(BASE/f"Reviewer-{who}-623.zip") as z:
            items=list(csv.DictReader(io.StringIO(z.read("answers.csv").decode())))
            require(all(not any(r[k] for k in ("role","operation","presence","reason","notes","evidence")) for r in items),"Unblinded packet")
            sets.append([r["case_id"] for r in items])
    require(sets[0]!=sets[1] and set(sets[0])==set(sets[1]) and len(set(sets[0]))==623,"Packet mismatch")
    print("OK. Reproduced source-site guards, counts, engine hashes, 15 views and both blind packets.")

if __name__=="__main__":verify()
