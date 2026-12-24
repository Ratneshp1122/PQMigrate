"""Score a separately sealed, human-reviewed benchmark without changing release status."""
from .evaluation import evaluate,research_gate
from .packet import ROOT,rows,digest
import json,argparse
from pathlib import Path

def run():
    cli=argparse.ArgumentParser()
    cli.add_argument("seal",type=Path)
    cli.add_argument("cases",type=Path)
    cli.add_argument("predictions",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    seal=json.loads(args.seal.read_bytes())
    if seal["case_sha256"]!=digest(args.cases) or seal["prediction_sha256"]!=digest(args.predictions):
        raise ValueError("Evidence mismatch")
    cases=json.loads(args.cases.read_bytes())
    pred=json.loads(args.predictions.read_bytes())
    if len(pred)!=len(cases) or {x["id"] for x in pred}!=set(seal["ids"]):raise ValueError("Unmatched predictions")
    allowed={"id","failed","detected","answer","advised"}
    if any(set(x)!=allowed for x in pred):raise ValueError("Unexpected prediction schema")
    predicted={x["id"]:x for x in pred}
    exposed=set()
    for r in rows("D70s_REPLAY.csv")+rows("D70s_EXTRA.csv"):exposed.add(r["repository"])
    if (ROOT/"D100R_PUBLIC.csv").exists():
        for row in rows("D100R_PUBLIC.csv"):
            repo=row["repository"]
            exposed.update({repo,repo.replace("/","__"),repo.lower(),repo.lower().replace("/","__")})
            if row["engine"]:
                prov=Path("runtime/d100r/public")/repo.replace("/","__")/"output/provenance.json"
                doc=json.loads(prov.read_bytes())
                if doc["snapshot_sha256"]!=row["snapshot"]:raise ValueError("Extension drift")
                exposed.update(r["sha256"] for r in doc["source_files"])
    for line in Path("runtime/d75/industry-v1/assets.jsonl").read_bytes().splitlines():
        x=json.loads(line)
        exposed.update([x["repository"],x["family"],x["source_sha256"]])
    exposed.update(seal["additional_exposed"])
    if any(x["repository"].lower().replace("__","/") in {v.lower().replace("__","/") for v in exposed if len(v)!=64} for x in cases):raise ValueError("Exposed repository")
    combined=[{**x,**predicted[x["id"]]} for x in cases]
    report=evaluate(combined,exposed,seal["ids"])
    original=314/623
    if (ROOT/"D100R_STATUS.json").exists():
        current=json.loads((ROOT/"D100R_STATUS.json").read_bytes())["original"]
        original=current["answered"]/current["total"]
    with args.output.open("x") as f:
        json.dump(dict(seal=digest(args.seal),evaluation=research_gate(report,original),requires_manual_audit=True),f,indent=2)
if __name__=="__main__":run()
