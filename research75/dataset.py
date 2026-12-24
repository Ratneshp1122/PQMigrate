"""D71/P01/P02. Local data contract; no source text in the shared manifest."""
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

STUDY=Path("docs/research/study44")
OUT=Path("runtime/d75")
ENGINE="27b5f45cc161644f9d4c650971426431a0fe8c77d36efdb72a255f8029c7536d"
REV="dataset-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()


def read(p):
    return json.loads(p.read_text("utf8"))


def rows(p):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def freeze(folder,files):
    folder.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        target=folder/name
        if target.exists() and target.read_bytes()!=data:
            raise ValueError("Immutable version conflict: "+name)
    for name,data in files.items():
        target=folder/name
        if not target.exists():
            with target.open("xb") as f:
                f.write(data)


def asset_id(repo,ir):
    return digest(canonical([repo.lower(),ir["site"],ir["primitive"],ir["operation"]]))


def capability(registry,provider,version,as_of):
    if not provider or not version or version=="unknown":
        return None
    found=[e for e in registry["entries"] if (e["provider"],e["version"])==(provider,version)
           and e.get("source") and date.fromisoformat(e["observed"])<=as_of<=date.fromisoformat(e["expires"])]
    return found[0] if len(found)==1 else None


def snapshot(group,name):
    if group=="batch": return Path("runtime/d41-batch")/name/"source"
    if group=="extra": return Path("runtime/d70-input")/name/"repository"
    if name=="paramiko__paramiko": return Path("../study44-workspace/repos")/name
    return Path("runtime/d41-input")/name/"repository"


def safe(root,relative):
    f=(root/relative).resolve()
    if not f.is_relative_to(root.resolve()):
        raise ValueError("Outside snapshot")
    return f


def family(repo):
    return {"square__go-jose":"go-jose__go-jose"}.get(repo,repo).lower()


def packets(folder):
    submitted=[]
    for tag,file in [("A","annotator-a.csv"),("B","annotator-b-reviewed.csv")]:
        data=rows(folder/file)
        if len({x["candidate_id"] for x in data})!=len(data):
            raise ValueError("Duplicate review")
        submitted.append({x["candidate_id"]:x for x in data})
    a,b=submitted
    if a.keys()!=b.keys(): raise ValueError("Mismatched packets")
    result=[]
    for k,x in sorted(a.items()):
        meta={field:x[field] for field in ("candidate_id","repository","commit","path","line","source_sha256")}
        if any(b[k][n]!=v for n,v in meta.items()): raise ValueError("Candidate drift")
        result.append(dict(**meta,submissions=[{n:r[n] for n in r if n.startswith("gold_")} for r in (x,b[k])],
                           human_label=None,status="unadjudicated",split="quarantine"))
    return result


def build():
    registry=read(Path("research75/providers.json"))
    paths=rows(STUDY/"D70s_REPLAY.csv")
    paths += [dict(r,group="extra") for r in rows(STUDY/"D70s_EXTRA.csv")]
    cases,observations,scopes,seen=[],[],[],set()
    historical=packets(Path("../pqmigrate-real-code-study"))
    for item in paths:
        group,name=item["group"],item["repository"]
        scope=group+"/"+name
        if item.get("status")=="failure":
            scopes.append(dict(scope=scope,commit=item["commit"],status="blocked"))
            continue
        root=Path(f"runtime/d70s-{group}")/name
        prov=read(root/"provenance.json")
        if prov["analyzer_tree_sha256"]!=ENGINE or prov.get("source_commit") not in (None,item["commit"]):
            raise ValueError(scope)
        data=read(root/"report.json")
        if len(data["records"])!=int(item.get("records",len(data["records"]))): raise ValueError(scope)
        refs={prop["value"]:c["bom-ref"] for c in read(root/"report.cbom.json")["components"]
              for prop in c.get("properties",[]) if prop["name"]=="pqmigrate:finding-id"}
        scopes.append(dict(scope=scope,status="partial" if data["errors"] else "complete",
                           snapshot=prov["snapshot_sha256"],commit=item["commit"],
                           report=digest((root/"report.json").read_bytes())))
        repo=snapshot(group,name)
        licenses=[dict(path=n.name,sha256=digest(n.read_bytes())) for n in sorted(repo.iterdir())
                  if n.name.lower().startswith(("license","copying")) and not n.is_symlink() and n.is_file()]
        for record in data["records"]:
            ir=record["operation_ir"]
            if not ir["eligible"]:continue
            f=record["finding"]
            loc=f["location"]
            asset=asset_id(name,ir)
            uid=digest(canonical([asset,item["commit"],record["source_evidence"]["file_sha256"]]))
            if uid in seen: continue
            seen.add(uid)
            provider="Go standard library" if "(Go stdlib)" in ir["primitive"] else None
            cases.append(dict(id=uid,asset=asset,repository=name,scope=scope,family=family(name),
                commit=item["commit"],path=loc["file_path"],line=loc["line_number"],column=loc["column"],
                source_sha256=record["source_evidence"]["file_sha256"],language=ir["language"],
                algorithm=ir["primitive"],operation=ir["operation"],context=f.get("protocol_context"),
                provider=provider,version=None,capability=capability(registry,provider,None,date(2026,12,24)),
                cbom_ref=refs.get(f["id"]),key_provenance=None,license_files=licenses,license_status="review_required",
                split="exposed_development",human_label=None,ambiguity="unreviewed"))
            observations.append(dict(id=uid,role=ir["role"],confidence=ir["confidence"],evidence=ir["evidence"],
                                     status="scanner_only",engine=ENGINE))
    pilot=[json.loads(l) for l in Path("benchmarks/pqmigratebench_v0_1.jsonl").read_text("utf8").splitlines()]
    if len(paths)!=57 or len(historical)!=500 or len(pilot)!=72: raise ValueError("Input count drift")
    files={name+".jsonl":b"".join(canonical(x)+b"\n" for x in items)
           for name,items in dict(assets=cases,predictions=observations,synthetic=pilot,independent=historical,
                                  developer=[],adjudicated=[],holdout=[]).items()}
    files["pins.json"]=canonical(scopes)
    files["providers.json"]=canonical(registry)
    summary=dict(version=REV,engine=ENGINE,scopes=dict(Counter(r["status"] for r in scopes)),
                 assets=len(cases),cbom=sum(bool(c["cbom_ref"]) for c in cases),families=len({c["family"] for c in cases}),
                 synthetic=len(pilot),human_pairs=len(historical),adjudicated=0,unseen=0,
                 hashes={k:digest(v) for k,v in files.items()})
    files["manifest.json"]=canonical(summary)
    freeze(OUT/REV,files)
    (STUDY/"D71_MANIFEST.json").write_text(json.dumps(summary,indent=2)+"\n","utf8")
    print({k:v for k,v in summary.items() if k!="hashes"})


def load(name):
    root=OUT/REV
    data=(root/(name+".jsonl")).read_bytes()
    if digest(data)!=read(root/"manifest.json")["hashes"][name+".jsonl"]:raise ValueError("Dataset drift")
    return [json.loads(line) for line in data.splitlines()]


if __name__=="__main__":
    build()
