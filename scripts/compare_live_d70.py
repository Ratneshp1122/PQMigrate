"""Read-only comparison of the local dashboard and offline Vault report."""
import json,urllib.request
from pathlib import Path
from collections import Counter
from compare_d41 import read

def sites(r):
    return Counter((f["location"]["file_path"],f["location"]["line_number"],f["location"]["column"],
                    f["primitive_name"],f["operation"],f["detection_type"],f["role"],f["confidence"])
                   for f in (x["finding"] for x in r["records"]))


def compare():
    url="http://127.0.0.1:18080/api/"
    credentials=Path("runtime/review-account-e34cb848.json").read_text("utf-8-sig")
    req=urllib.request.Request(url+"auth/login",data=credentials.encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as response:
        token=json.load(response)["token"]
    scan=int(Path("runtime/d70-scan.txt").read_text())
    req=urllib.request.Request(url+"scans/"+str(scan),headers={"Authorization":"Bearer "+token})
    with urllib.request.urlopen(req,timeout=45) as response:
        live=json.load(response)
    folder=Path("runtime/d70-after/hashicorp__vault")
    offline=read(folder/"report.json")
    prov=read(folder/"provenance.json")
    keys=["source_commit","analyzer_tree_sha256","snapshot_sha256"]
    expected=sites(offline)
    actual=sites(live["report"])
    counts=live["scan"]["coverage"]
    result={"scan":scan,"status":live["scan"]["status"],"coverage":counts,
            "records":sum(actual.values()),"extra":sum((actual-expected).values()),
            "missing":sum((expected-actual).values()),"files":live["scan"]["filesScanned"],
            "errors":live["report"]["errors"],**{k:live["provenance"][k] for k in keys}}
    if (actual!=expected or any(prov[k]!=result[k] for k in keys)
        or counts["linked"]!=offline["role_coverage"]["eligible"]
        or counts["answered"]!=offline["role_coverage"]["answered"]
        or result["status"]!="COMPLETE" or result["errors"]):
        raise SystemExit("Dashboard mismatch "+str(result))
    Path("docs/research/study44/D70_LIVE.json").write_text(json.dumps(result,indent=2)+"\n","utf8")
    print(result)

if __name__=="__main__":
    compare()

