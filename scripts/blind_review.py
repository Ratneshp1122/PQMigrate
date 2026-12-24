"""Prepare prediction-free source packets and compare independent enumerations.

Only use approved source files. Each CSV must include every reviewed file, with
one row per operation or one explicit negative. Line numbers start at one and
columns are zero-based UTF-8 byte offsets, as in the worker.
"""
import argparse
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

FIELDS = ["repository", "commit", "path", "sha256", "line", "column", "operation", "role", "evidence"]
ROLES = {"signature","key_establishment","key_transport","encryption","authentication",
         "hash","mac","certificate_identity","unknown"}
OPS = {"sign","verify","encrypt","decrypt","generate","parse","exchange","encapsulate",
       "decapsulate","configure","unknown","hash","derive"}


def write(path, fields, rows):
    with path.open("x", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def prepare(manifest, destination):
    spec = json.loads(manifest.read_text("utf8"))
    excluded = set(spec["development_families"])
    if not excluded:
        raise ValueError("Development families must be enumerated")
    rows, seen = [], set()
    for item in spec["holdout"]:
        repo, rev, family = item["repository"], item["commit"], item["family"]
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch("[0-9a-f]{40}",rev):
            raise ValueError("Invalid repository or revision")
        if not family or family in excluded:
            raise ValueError("Development family in holdout")
        root = (manifest.parent/item["root"]).resolve(strict=True)
        for name, expected in item["files"].items():
            rel = PurePosixPath(name)
            path = (root/name).resolve(strict=True)
            if not path.is_relative_to(root) or rel.is_absolute() or ".." in rel.parts or "\\" in name:
                raise ValueError("Path outside sample")
            if path.suffix not in {".go",".py",".java",".js",".mjs",".cjs",".ts",".tsx",".rs"}:
                raise ValueError("Only approved source files belong in the packet")
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected or expected in seen:
                raise ValueError("Hash mismatch or repeated file")
            seen.add(expected)
            rows.append(dict(repository=repo, commit=rev, path=name, sha256=expected))
    if not rows:
        raise ValueError("No holdout files")
    destination.mkdir(parents=True, exist_ok=False)
    for name in ("reviewer-a.csv","reviewer-b.csv"):
        write(destination/name, FIELDS, rows)
    # Only distribute individual blank sheets and the explicitly approved sources.
    write(destination/"frozen-files.csv", FIELDS[:4], rows)


def read_sheet(path, expected):
    labels, files, negatives = {}, set(), set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            file = tuple(row[k] for k in FIELDS[:4])
            if file not in expected or not row["evidence"].strip():
                raise ValueError("Unexpected file or missing evidence")
            if row["operation"] == "none":
                if file in files or any(row[k] for k in ("line","column","role")):
                    raise ValueError("Conflicting negative")
                negatives.add(file)
            else:
                if file in negatives or row["operation"] not in OPS or row["role"] not in ROLES:
                    raise ValueError("Invalid operation or role")
                site = file+(int(row["line"]),int(row["column"]))
                if site in labels or site[-2]<1 or site[-1]<0:
                    raise ValueError("Duplicate or invalid location")
                labels[site] = (row["operation"], row["role"])
            files.add(file)
    if files != expected:
        raise ValueError("Incomplete file review")
    return labels


def compare(folder):
    with (folder/"frozen-files.csv").open(encoding="utf8") as f:
        expected = {tuple(row[k] for k in FIELDS[:4]) for row in csv.DictReader(f)}
    a,b = [read_sheet(folder/f"reviewer-{name}.csv", expected) for name in ("a","b")]
    sites = sorted(a.keys() | b.keys())
    shared = sorted(a.keys() & b.keys())
    pairs = [(a[s][1],b[s][1]) for s in shared]
    n = len(pairs)
    x,y = Counter(i for i,j in pairs), Counter(j for i,j in pairs)
    agree = sum(i==j for i,j in pairs)/n if n else None
    chance = sum(x[k]*y[k] for k in x)/(n*n) if n else None
    kappa = (agree-chance)/(1-chance) if n and chance<1 else None
    fields = FIELDS[:6]+["a_operation","a_role","b_operation","b_role","final_operation","final_role","reason"]
    disputes = [dict(zip(fields, s+a.get(s,("absent",""))+b.get(s,("absent",""))))
                for s in sites if a.get(s)!=b.get(s)]
    write(folder/"disagreements.csv", fields, disputes)
    return {"reviewed_files":len(expected),"union_sites":len(sites),"shared_sites":n,
            "a_only":len(a)-n,"b_only":len(b)-n,"disagreements":len(disputes),
            "role_agreement_on_shared_sites":agree,"role_kappa_on_shared_sites":kappa}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--prepare", type=Path)
    args = parser.parse_args()
    if args.prepare:
        prepare(args.prepare,args.folder)
    else:
        print(json.dumps(compare(args.folder),indent=2))
