"""Refresh pinned local scans and check full finding multisets against the replay."""
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path
from compare_live_d70 import sites

version="70s" if "--70s" in sys.argv else "70r"
if "--70s" in sys.argv:
    sys.argv.remove("--70s")
root=Path("runtime")
docs=Path("docs/research/study44")
targets={"vault":("after","hashicorp__vault","HashiCorp Vault","vault"),
         "bcjava":("batch","bcgit__bc-java","Bouncy Castle Java","bcjava")}


def pins():
    with (docs/"D70_REPLAY.csv").open() as stream:
        return {r["repository"]:r["commit"] for r in csv.DictReader(stream)}


def prepare():
    data=json.loads((root/("d70r-targets.json" if version=="70s" else "d70-targets.json")).read_text("utf-8-sig"))
    for key,(_,name,label,mount) in targets.items():
        data["targets"].append(dict(id=key+f"-d{version}",name=label+f" (D{version} pinned)",
            sourceCommit=pins()[name],path="/sources/"+mount,
            sourceUrl="https://github.com/"+name.replace("__","/")+".git",
            description="Development snapshot for paired role comparison"))
    (root/f"d{version}-targets.json").write_text(json.dumps(data,indent=2),"utf8")


def request(path,token=None,body=None):
    headers={"Content-Type":"application/json"}
    if token:
        headers["Authorization"]="Bearer "+token
    req=urllib.request.Request("http://127.0.0.1:18080/api/"+path,headers=headers,
                               data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req,timeout=90) as stream:
        return json.load(stream)


def run(key,submit):
    group,name,_,_=targets[key]
    token=request("auth/login",body=json.loads((root/"review-account-e34cb848.json").read_text("utf-8-sig")))["token"]
    marker=root/f"d{version}-{key}-scan.txt"
    if submit and not marker.exists():
        marker.write_text(str(request("scans",token,{"targetId":key+f"-d{version}"})["id"]))
    sid=marker.read_text().strip()
    print(key,sid,flush=True)
    for attempt in range(240):
        data=request("scans/"+sid,token)
        info=data["scan"]
        if info["status"] not in {"QUEUED","RUNNING"}:
            break
        if attempt%6==0:
            print(info["stage"],info["progressFiles"],flush=True)
        time.sleep(10)
    if info["status"]!="COMPLETE":
        raise RuntimeError((info["status"],info.get("failureReason")))
    if submit:
        print(info["coverage"],flush=True)
        return
    folder=root/(f"d{version}-"+group)/name
    offline=json.loads((folder/"report.json").read_text("utf8"))
    prov=json.loads((folder/"provenance.json").read_text("utf8"))
    actual,expected=sites(data["report"]),sites(offline)
    keys=["snapshot_sha256","analyzer_tree_sha256"]
    counts=info["coverage"]
    if (actual!=expected or any(prov[k]!=data["provenance"][k] for k in keys)
        or data["provenance"]["source_commit"]!=pins()[name] or data["report"]["errors"]
        or counts["linked"]!=offline["role_coverage"]["eligible"]
        or counts["answered"]!=offline["role_coverage"]["answered"]):
        raise ValueError("Dashboard mismatch for "+key)
    summary=dict(scan=int(sid),repository=name,coverage=counts,records=sum(actual.values()),
                 files=info["filesScanned"],status=info["status"],missing=0,extra=0,
                 **{k:data["provenance"][k] for k in keys+["source_commit"]})
    print(summary,flush=True)
    (docs/f"D{version}_LIVE_{key}.json").write_text(json.dumps(summary,indent=2)+"\n","utf8")


if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare()
    elif sys.argv[1] in {"submit","compare"}:
        for key in sys.argv[2:] or targets:
            run(key,sys.argv[1]=="submit")
