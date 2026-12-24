"""Read aggregate buckets with an operator-supplied local registry. Never log raw input."""
import sys, json, re, argparse
from pathlib import Path
from .industry import build,ingest,stamp,digest

def unique(pairs):
    d=dict(pairs)
    if len(d)!=len(pairs):raise ValueError("duplicate fields")
    return d

def load(path):
    if path.stat().st_size>1048576:raise ValueError("file too large")
    return json.loads(path.read_bytes(),object_pairs_hook=unique)

def process(registry,rows,now,prior=None):
    services=registry["services"]
    issuers=registry["issuers"]
    if not all(re.fullmatch(r"svc-[A-Za-z0-9_-]{1,32}",k) for k in services):raise ValueError("service aliases")
    if not all(re.fullmatch(r"issuer-[A-Za-z0-9_-]{1,32}",k) for k in issuers):raise ValueError("issuer aliases")
    if type(rows)!=list or len(rows)>1000:raise ValueError("bucket limit")
    stream=ingest(rows,services,issuers,stamp(now))
    report=build(services,issuers,stream)
    report.update(events=stream,as_of=now)
    changes=[]
    if prior is not None:
        if digest({k:v for k,v in prior.items() if k!="snapshot"})!=prior["snapshot"] or stamp(prior["as_of"])>stamp(now):
            raise ValueError("invalid prior snapshot")
        before={x["service"]:x["fingerprint"] for x in prior["matrix"]}
        after={x["service"]:x["fingerprint"] for x in report["matrix"]}
        for k in sorted(before.keys()|after.keys()):
            if before.get(k)!=after.get(k):
                changes.append(dict(service=k,state="open",before=before.get(k),after=after.get(k),reason="evidence drift",time=now,actor="aggregate import"))
    report["reopen"]=changes
    report["snapshot"]=digest(report)
    return report

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("registry",type=Path)
    cli.add_argument("aggregates",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--as-of",required=True)
    cli.add_argument("--previous",type=Path)
    args=cli.parse_args()
    try:
        result=process(load(args.registry),load(args.aggregates),args.as_of,load(args.previous) if args.previous else None)
        with args.output.open("x",encoding="utf8") as f:json.dump(result,f,indent=2)
    except (OSError,TypeError,KeyError,ValueError,OverflowError,RecursionError):
        raise SystemExit("Aggregate rejected. Check schema, aliases, timestamps and output path.") from None

if __name__=="__main__":main()
