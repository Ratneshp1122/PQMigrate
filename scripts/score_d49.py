"""Score only preselected target lines. No label feedback into the scanner."""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter


def score(gold, report):
    candidates = {}
    for item in report["records"]:
        f = item["finding"]
        if f["detection_type"]!="linked_operation" or f["operation"]=="configure":
            continue
        loc = f["location"]
        key = (loc["file_path"].replace(chr(92),"/"),int(loc["line_number"]))
        candidates.setdefault(key,[]).append((f["operation"],f["role"]))
    c = Counter(tp=0,fp=0,fn=0,tn=0,role_tp=0,role_fp=0,role_fn=0,unsupported=0)
    rows = []
    seen = set()
    for target in gold:
        key = (target["path"],int(target["line"]))
        if key in seen:
            raise ValueError("Repeated target")
        seen.add(key)
        preds = candidates.get(key,[])
        op, role = target["operation"],target["role"]
        positive = op!="none"
        hit = positive and any(p[0]==op for p in preds)
        c["tp"] += int(hit)
        c["fp"] += len(preds)-int(hit)
        c["fn"] += int(positive and not hit)
        c["tn"] += int(not positive and not preds)
        known = positive and role!="unknown"
        correct = known and (op,role) in preds
        answers = sum(p[1]!="unknown" for p in preds)
        c["role_tp"] += int(correct)
        c["role_fp"] += answers-int(correct)
        c["role_fn"] += int(known and not correct)
        c["unsupported"] += answers if role=="unknown" else 0
        rows.append(dict(**target, predictions=preds))
    result = dict(c, cases=len(rows),errors=report["errors"],targets=rows)
    for prefix in ("","role_"):
        for metric,wrong in (("precision","fp"),("recall","fn")):
            tp = c[prefix+"tp"]
            total = tp+c[prefix+wrong]
            result[prefix+metric] = tp/total if total else None
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


if __name__=="__main__":
    root = Path("../PQMigrate-Blind")
    manifest = root/"SHA256SUMS"
    if digest(manifest)!="9753F6212ED3AAAFDCEF267FAE8F08A8C55D905BF11A378D1E30BD2D9D8FC017":
        raise SystemExit("Changed manifest")
    run = Path("runtime/d49-blind")
    prov = json.loads((run/"provenance.json").read_text("utf8"))
    sources = {"src/"+f["path"]:f["sha256"].upper() for f in prov["source_files"]}
    for line in manifest.read_text("utf-8-sig").splitlines():
        expected, path = line.split(maxsplit=1)
        if digest(root/path)!=expected or (path.startswith("src/") and sources.get(path)!=expected):
            raise SystemExit("Changed or missing file "+path)
    with (root/"gold.csv").open(encoding="utf-8-sig") as stream:
        result = score(csv.DictReader(stream),json.loads((run/"report.json").read_text("utf8")))
    result["engine"] = prov["analyzer_tree_sha256"]
    Path("docs/research/study44/D49_BLIND.json").write_text(json.dumps(result,indent=2)+"\n","utf8")
    print({k:v for k,v in result.items() if k!="targets"})
