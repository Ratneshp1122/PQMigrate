"""Summarize Study44 developer replays without treating source observations as gold.

Usage: python scripts/review_batch.py runtime/d30-pilot2
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/"review-artifacts/study44/batch01-initial"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def summarize(folder):
    for meta in sorted(BATCH.glob("*/record.json")):
        record = read(meta)
        directory = folder/meta.parent.name
        row = {"repository": record["repository"], "reference_commit": record["commit"],
               "ledger_check":"unavailable", "status": "missing", "files": None, "leads": None, "candidates": None,
               "linked": None, "configuration": None, "role_answers": None, "errors": None,
               "engine_sha256": "", "snapshot_sha256": "", "report_sha256": ""}
        path = directory/"report.json"
        required = ["report.cbom.json","report.sarif.json","provenance.json","report.json"]
        if all((directory/name).is_file() for name in required):
            report, provenance = read(path), read(directory/"provenance.json")
            ledger = {f["path"]:f["sha256"] for f in read(meta.parent/"file-ledger.json") if f["included"]}
            seen = {f["path"]:f["sha256"] for f in provenance["source_files"]}
            row["ledger_check"] = ("exact" if seen==ledger else
                "subset" if seen and seen.items() <= ledger.items() else "mismatch")
            findings = [entry["finding"] for entry in report["records"]]
            if report["total_findings"] != len(findings):
                raise ValueError(f"Corrupt finding count in {path}")
            counts = Counter(f["detection_type"] for f in findings)
            linked = [f for f in findings if f["detection_type"]=="linked_operation"]
            status = "partial" if report["errors"] else "complete"
            if not report["files_scanned"]:
                status = "unsupported_or_empty"
            row.update(status=status, files=report["files_scanned"], leads=counts["import_lead"],
                       candidates=counts["operation_candidate"], linked=len(linked),
                       configuration=sum(f["operation"]=="configure" for f in linked),
                       role_answers=sum(f["role"]!="unknown" for f in linked),
                       errors=len(report["errors"]), engine_sha256=provenance["analyzer_tree_sha256"],
                       snapshot_sha256=provenance["snapshot_sha256"],
                       report_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        yield row


if __name__ == "__main__":
    rows = list(summarize(Path(sys.argv[1])))
    if len(rows) != 11:
        raise SystemExit("Expected 11 reference records")
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    if any(r["status"]=="missing" for r in rows) or len({r["engine_sha256"] for r in rows}) != 1:
        raise SystemExit("Incomplete batch or inconsistent analyzer revisions")
