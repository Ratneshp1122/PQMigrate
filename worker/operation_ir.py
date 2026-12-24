"""Versioned operation view shared by report, CBOM and graph consumers."""
from pathlib import Path
from collections import Counter

LANG={".go":"go",".py":"python",".java":"java",".ts":"typescript",".tsx":"typescript",
      ".js":"javascript",".mjs":"javascript",".cjs":"javascript",".rs":"rust"}


def normalize(records):
    totals=Counter()
    for row in records:
        f=row['finding']
        loc=f["location"]
        path=loc["file_path"]
        eligible=f["detection_type"]=="linked_operation" and f["operation"]!="configure"
        answered=eligible and f["role"] not in ("unknown","",None)
        totals["eligible"]+=int(eligible)
        totals["answered"]+=int(answered)
        row["operation_ir"]={"schema":"pqmigrate.operation/1","language":LANG.get(Path(path).suffix,"unknown"),
            "site":f"site:{path}:{loc['line_number']}:{loc['column']}",
            "primitive":f["primitive_name"],"operation":f["operation"],"role":f["role"],
            "confidence":f["confidence"],"eligible":eligible,"answered":answered,
            "evidence":f.get("context_evidence"),"unresolved":["role"] if eligible and not answered else []}
    return {"eligible":totals["eligible"],"answered":totals["answered"]}
