"""Frozen, exact-start evaluation of normalized tool CSVs. No model fitting."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import csv
import json
import random
if __package__:
    from .blind_review import FIELDS, read_sheet
else:
    from blind_review import FIELDS, read_sheet


def ratios(c):
    def rate(k,n):
        return c[k]/c[n] if c[n] else None
    return {"tpr":rate("tp","gold"),"precision":rate("tp","predictions"),
            "answer_coverage":rate("answered","gold"),
            "conditional_role_accuracy":rate("correct","determinate_answers"),
            "end_to_end_role_accuracy":rate("correct","determinate"),
            "abstention":rate("abstained","tp"),"failure_rate":rate("failures","files")}


def measure(files, gold, predictions, failures):
    byrepo, bylang = defaultdict(Counter), defaultdict(Counter)
    counts = {file:Counter(files=1, failures=int(file in failures)) for file in files}
    for site in gold.keys() | predictions.keys():
        c = counts[site[:4]]
        actual = gold.get(site)
        guess = predictions.get(site)
        c["gold"] += int(bool(actual))
        c["predictions"] += int(bool(guess))
        determinate = actual is not None and actual[1]!="unknown"
        c["determinate"] += int(determinate)
        if not actual or not guess:
            c["fp" if guess else "fn"] += 1
            continue
        c["tp"] += 1
        c["operation_mismatch"] += int(actual[0]!=guess[0])
        answered = guess[1]!="unknown"
        c["answered" if answered else "abstained"] += 1
        c["determinate_answers"] += int(determinate and answered)
        c["correct"] += int(determinate and actual[1]==guess[1])
    for file,c in counts.items():
        byrepo[file[0]].update(c)
        bylang[Path(file[2]).suffix].update(c)
    def summary(c):
        return {"counts":dict(c),"metrics":ratios(c)}
    total = sum(counts.values(),Counter())
    intervals = {}
    if len(byrepo)>=10:
        rng = random.Random(314159)
        clusters = [byrepo[k] for k in sorted(byrepo)]
        draws = [ratios(sum(rng.choices(clusters,k=len(clusters)),Counter())) for _ in range(2000)]
        for k in ratios(total):
            values = sorted(d[k] for d in draws if d[k] is not None)
            if len(values)>=1900:
                intervals[k] = [values[int(.025*len(values))],values[int(.975*len(values))]]
    return {**summary(total),"repository":{k:summary(v) for k,v in byrepo.items()},
            "language_extension":{k:summary(v) for k,v in bylang.items()},
            "repository_bootstrap_95":intervals}


def evaluate(folder, tools):
    def rows(path):
        with path.open(encoding="utf-8-sig",newline="") as f:
            return list(csv.DictReader(f))
    def key(row):
        return tuple(row[k] for k in FIELDS[:4])
    files = {key(row) for row in rows(folder/"frozen-files.csv")}
    if not files:
        raise ValueError("Empty sample")
    a,b,gold = [read_sheet(folder/name,files) for name in
                ("reviewer-a.csv","reviewer-b.csv","gold.csv")]
    disputes = {s for s in a.keys()|b.keys() if a.get(s)!=b.get(s)}
    for row in rows(folder/"disagreements.csv"):
        site = key(row)+(int(row["line"]),int(row["column"]))
        label = (row["final_operation"],row["final_role"])
        if site not in disputes or not row["reason"].strip() or gold.get(site,("none",""))!=label:
            raise ValueError("Unresolved disagreement or gold mismatch")
        disputes.remove(site)
    if disputes:
        raise ValueError("Missing adjudication")
    agreed = {site for site in a.keys() & b.keys() if a[site]==b[site]}
    if any(gold.get(s)!=a[s] for s in agreed) or gold.keys() - (a.keys() | b.keys()):
        raise ValueError("Gold changes outside adjudication require a new review")
    output = {}
    for path in tools:
        if path.stem in output:
            raise ValueError("Duplicate tool identifier")
        predicted = read_sheet(path,files)
        failures = {}
        for row in rows(path):
            status = row["status"]
            if status not in {"ok","unsupported","timeout","parse_error","error"}:
                raise ValueError("Missing run status")
            if status!="ok":
                if row["operation"]!="none":
                    raise ValueError("Failure row must use none")
                failures[key(row)]=status
        output[path.stem] = measure(files,gold,predicted,failures)
        output[path.stem]["failure_types"] = dict(Counter(failures.values()))
    return output


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("tools",type=Path,nargs="+")
    args=parser.parse_args()
    print(json.dumps(evaluate(args.folder,args.tools),sort_keys=True,indent=2))
