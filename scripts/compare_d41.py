"""Compare pinned observations without treating them as independent gold labels."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def sites(report):
    result = {}
    for record in report["records"]:
        f = record["finding"]
        if f["detection_type"] != "linked_operation" or f["operation"] == "configure":
            continue
        loc = f["location"]
        key = loc["file_path"],loc["line_number"],loc["column"],f["primitive_name"],f["operation"]
        if key in result:
            raise ValueError(f"Duplicate source site {key}")
        result[key] = f
    return result


def save(path, rows):
    with path.open("w",encoding="utf8",newline="") as stream:
        out=csv.DictWriter(stream,fieldnames=rows[0].keys(),lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def review(name, left, right, group, changes):
    a,b = [read(p/"report.json") for p in (left,right)]
    x,y = [read(p/"provenance.json") for p in (left,right)]
    if x["source_files"]!=y["source_files"] or x.get("source_commit")!=y.get("source_commit"):
        raise ValueError(f"Different source for {name}")
    before,after = sites(a),sites(b)
    common = before.keys() & after.keys()
    def known(s):
        return s["role"]!="unknown"
    for key in sorted(common):
        if before[key]["role"]!=after[key]["role"]:
            changes.append(dict(group=group,repository=name,path=key[0],line=key[1],column=key[2],
                primitive=key[3],operation=key[4],old=before[key]["role"],new=after[key]["role"],
                confidence=after[key]["confidence"],basis=after[key]["context_evidence"]))
    return dict(group=group,repository=name,commit=y.get("source_commit") or
                read(Path("review-artifacts/study44/batch01-initial")/name/"record.json")["commit"],
                files=b["files_scanned"],records=len(b["records"]),
                leads=sum(r["finding"]["detection_type"]=="import_lead" for r in b["records"]),
                candidates=sum(r["finding"]["detection_type"]=="operation_candidate" for r in b["records"]),
                configurations=sum(r["finding"]["operation"]=="configure" and r["finding"]["detection_type"]=="linked_operation" for r in b["records"]),
                old_sites=len(before),sites=len(after),shared_sites=len(common),
                old_answers=sum(map(known,before.values())),answers=sum(map(known,after.values())),
                gained=sum(not known(before[k]) and known(after[k]) for k in common),
                lost=sum(known(before[k]) and not known(after[k]) for k in common),
                removed=len(before)-len(common),added=len(after)-len(common),
                errors_before=len(a["errors"]),errors_after=len(b["errors"]),
                parser_recoveries=len(y.get("parser_recoveries",[])),
                snapshot=y["snapshot_sha256"],engine=y["analyzer_tree_sha256"])


if __name__=="__main__":
    out=Path("docs/research/study44")
    rows,changes=[],[]
    for group,prev,post,n in [("batch01","d40-final","d41-batch",11),("extension","d41-before","d41-after",9)]:
        dirs=sorted(p.parent for p in (Path("runtime")/prev).glob("*/report.json"))
        if len(dirs)!=n:
            raise SystemExit("Missing original results in "+prev)
        for left in dirs:
            row=review(left.name,left,Path("runtime")/post/left.name,group,changes)
            print(left.name,*[row[k] for k in ("files","records","old_answers","answers","sites","errors_after","parser_recoveries")])
            rows.append(row)
    if len({r["engine"] for r in rows})!=1:
        raise SystemExit("Different final engine revisions")
    save(out/"D41_REPLAY.csv",rows)
    if changes:
        save(out/"D41_ROLE_CHANGES.csv",changes)
    for group in ("batch01","extension"):
        print(group,dict(sum((Counter({k:v for k,v in r.items() if type(v)==int}) for r in rows if r["group"]==group),Counter())))
