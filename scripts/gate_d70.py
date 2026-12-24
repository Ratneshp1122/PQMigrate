from pathlib import Path
import json, csv, sys
from collections import Counter
from compare_d41 import sites,read,save,review
from compare_d50 import guard

def evaluate(version):
    rows,changes,issues=[],[],[]
    for group in ("batch","after"):
        base_version={"70s":"70r","70r":"70"}.get(version,"50")
        old=sorted(Path("runtime/d"+base_version+"-"+group).glob("*/report.json"))
        if len(old)!=(11 if group=="batch" else 9):
            raise ValueError("missing baseline scopes")
        for path in old:
            left=path.parent
            right=Path("runtime/d"+version+"-"+group)/left.name
            row=review(left.name,left,right,group,changes)
            current=read(right/"report.json")
            base=sites(read(path))
            new=sites(current)
            guard(base,new)
            prior=sites(read(Path("runtime/d42-"+group)/left.name/"report.json"))
            if version in {"70r","70s"}: guard(prior,new)
            row["fixed_sites"]=len(prior)
            row["fixed_answers"]=sum(new[k]["role"]!="unknown" for k in prior)
            rows.append(row)
            issues.extend([dict(repository=left.name,error=e) for e in current["errors"]])
        print(group,dict(sum((Counter({k:v for k,v in r.items() if type(v)==int}) for r in rows if r["group"]==group),Counter())))
    if len({r["engine"] for r in rows})!=1:
        raise ValueError("engine changed")
    folder=Path("docs/research/study44")
    save(folder/f"D{version}_REPLAY.csv",rows)
    if changes:save(folder/f"D{version}_CHANGES.csv",changes)
    (folder/f"D{version}_ERRORS.json").write_text(json.dumps(issues,indent=2),"utf8")

if __name__=="__main__":
    evaluate(sys.argv[1])
