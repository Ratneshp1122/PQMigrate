"""Check parity and produce a source-free review ledger for D70r."""
import csv
import sys
version="70s" if "--70s" in sys.argv else "70r"
baseline_version="70r" if version=="70s" else "70"
import json
from collections import Counter
from pathlib import Path

from compare_d41 import read, save, sites
from compare_d50 import guard
from export_role_replay import study


def plans(report):
    result={}
    for row in report["records"]:
        f=row["finding"]
        if f["detection_type"]!="linked_operation" or f["operation"]=="configure":
            continue
        loc=f["location"]
        key=(loc["file_path"],loc["line_number"],loc["column"],f["primitive_name"],f["operation"])
        result[key]=row["plan"]
    return result


def main():
    with (study/f"D{version}_REPLAY.csv").open() as src:
        rows=list(csv.DictReader(src))
    if len(rows)!=20:
        raise ValueError("Missing primary scans")
    engine=rows[0]["engine"]
    extra=Counter()
    failures={}
    with (study/f"D{version}_EXTRA.csv").open() as src:
        supplemental=list(csv.DictReader(src))
    with (study/f"D{baseline_version}_EXTRA.csv").open() as src:
        baseline={r["repository"]:r for r in csv.DictReader(src)}
    if len(supplemental)!=37 or {r["repository"] for r in supplemental}!=set(baseline):
        raise ValueError("Missing supplemental scans")
    for r in supplemental:
        name=r["repository"]
        if r["commit"]!=baseline[name]["commit"]:
            raise ValueError("Supplemental pin changed")
        extra[r["status"]]+=1
        if r["status"]=="failure":
            log=(Path(f"runtime/d{version}-extra")/name/"scan.log").read_text("utf8")
            failures[name]="file > 2 MB" if "2 MB" in log else "see scan.log"
        else:
            rows.append(dict(group="extra",repository=name))
    checks={}
    pending=[]
    reviews=[]
    for r in rows:
        group,name=r["group"],r["repository"]
        left,right=[Path(f"runtime/d{v}-{group}")/name for v in (baseline_version,version)]
        a,b=[read(x/"provenance.json") for x in (left,right)]
        if a["source_files"]!=b["source_files"] or b["analyzer_tree_sha256"]!=engine:
            raise ValueError((group,name,"different inputs or engine"))
        previous,current=[read(x/"report.json") for x in (left,right)]
        before,now=sites(previous),sites(current)
        guard(before,now)
        if before.keys()!=now.keys():
            raise ValueError("Site set changed")
        old_plans,new_plans=plans(previous),plans(current)
        stats=checks.setdefault(group,Counter())
        stats["scopes"]+=1
        stats["operations"]+=len(now)
        stats["errors"]+=len(current["errors"])
        stats["recoveries"]+=len(b.get("parser_recoveries",[]))
        original=sites(read(Path("runtime/d42-"+group)/name/"report.json")) if group!="extra" else {}
        for key,obs in now.items():
            f,l,c,p,op=key
            if before[key]["role"]!="unknown":
                stats["preserved_answers"]+=1
                if old_plans[key]["target_algorithm"]!=new_plans[key]["target_algorithm"]:
                    stats["previous_target_changes"]+=1
                continue
            item=dict(group=group,repository=name,path=f,line=l,column=c,primitive=p,operation=op,
                      original_site=key in original)
            if obs["role"]=="unknown":
                stats["unanswered"]+=1
                pending.append(item)
                continue
            stats["gains"]+=1
            plan=new_plans[key]
            if obs["confidence"]!="inferred" or not obs["context_evidence"]:
                raise ValueError(("Check proof",item,obs["confidence"]))
            if plan["patch_available"]:
                stats["patch_available"]+=1
            reviews.append(dict(**item,role=obs["role"],evidence=obs["context_evidence"],
                                target=plan["target_algorithm"],manual=plan["requires_manual_intervention"],
                                patch_available=plan["patch_available"],review_status="pending"))
    report=dict(engine=engine,groups=checks,extra=extra,failures=failures,
                new_roles=Counter(x["role"] for x in reviews))
    print(report)
    save(study/f"D{version}_UNANSWERED.csv",pending)
    save(study/f"D{version}_REVIEW.csv",reviews)
    (study/f"D{version}_AUDIT.json").write_text(json.dumps(report,indent=2)+"\n","utf8")


if __name__=="__main__":
    main()
