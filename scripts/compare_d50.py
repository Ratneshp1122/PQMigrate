"""Paired before/after coverage. Never silently drop old calls or dilute the cohort."""
from pathlib import Path
from collections import Counter
import json

if __package__:
    from .compare_d41 import review, sites, read, save
else:
    from compare_d41 import review, sites, read, save


def guard(old,new):
    for key, row in old.items():
        if key not in new:
            raise ValueError(f"Removed site {key}")
        if row["role"]!="unknown" and (row["role"]!=new[key]["role"] or
                                      row["confidence"]!=new[key]["confidence"]):
            raise ValueError(f"Changed answer {key}")


def compare():
    folder=Path("docs/research/study44")
    changes, rows, added, unknown = [], [], [], []
    for group,count in [("batch",11),("after",9)]:
        sources=sorted(Path("runtime/d42-"+group).glob("*/report.json"))
        if len(sources)!=count:
            raise ValueError("Missing baseline")
        for report in sources:
            left=report.parent
            right=Path("runtime/d50-"+group)/left.name
            row=review(left.name,left,right,group,changes)
            a,b=sites(read(report)),sites(read(right/"report.json"))
            guard(a,b)
            for key in sorted(b):
                item=b[key]
                record=dict(group=group,repo=left.name,path=key[0],line=key[1],column=key[2],
                            primitive=key[3],operation=key[4],role=item["role"],evidence=item["context_evidence"])
                if key not in a:
                    added.append(record)
                if item["role"]=="unknown":
                    unknown.append(record)
            row["fixed_answers"]=row["old_answers"]+row["gained"]
            rows.append(row)
        print(group,dict(sum((Counter({k:v for k,v in row.items() if type(v)==int})
                              for row in rows if row["group"]==group),Counter())))
    if len({r["engine"] for r in rows})!=1 or any(r["errors_after"] for r in rows):
        raise ValueError("Engine mismatch or incomplete scan")
    for name,table in [("REPLAY",rows),("ROLE_CHANGES",changes),("ADDED",added),("UNKNOWN",unknown)]:
        if table:
            save(folder/f"D50_{name}.csv",table)


if __name__=="__main__":
    compare()
