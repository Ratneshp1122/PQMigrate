"""Compare the D42 replay with D41 and check the manual-review boundary."""
from collections import Counter
from pathlib import Path
from compare_d41 import read, review, save


def audit_vault(old, new):
    def by_site(folder):
        result = {}
        for r in read(folder / "report.json")["records"]:
            f = r["finding"]
            if f["detection_type"] != "linked_operation" or f["operation"] != "parse":
                continue
            loc = f["location"]
            key = loc["file_path"], loc["line_number"], loc["column"]
            if key in result:
                raise ValueError("Duplicate parse site")
            result[key] = r
        return result

    before, after = by_site(old), by_site(new)
    if before.keys() != after.keys() or len(after) != 209:
        raise ValueError("D41 Vault cohort changed")
    audit = []
    for key, r in sorted(after.items()):
        f, plan = r["finding"], r["plan"]
        old_f = before[key]["finding"]
        if (old_f["role"] != "unknown" or f["role"] not in ("unknown", "certificate_identity")
                or f["primitive_name"] != "X.509 (Go stdlib)"
                or plan["patch_available"] or not plan["requires_manual_intervention"]
                or plan["target_algorithm"] != "Manual Review" or not plan["rule_id"].startswith("ABSTAIN")):
            raise ValueError(f"Unexpected role or actionable plan at {key}")
        if f["role"] != "unknown" and (f["confidence"] != "inferred"
                or ".ParseCertificate via " not in f["context_evidence"]):
            raise ValueError(f"Missing certificate evidence at {key}")
        audit.append(dict(path=key[0], line=key[1], column=key[2],
                          test_suffix=key[0].endswith("_test.go"), old=old_f["role"],
                          new=f["role"], evidence=f["context_evidence"], rule=plan["rule_id"]))
    print("Vault parse cohort", Counter((r["new"],r["test_suffix"]) for r in audit))
    return audit


if __name__ == "__main__":
    out = Path("docs/research/study44")
    rows, changes, audit = [], [], []
    for group, prev, post, count in [("batch01","d41-batch","d42-batch",11),
                                     ("extension","d41-after","d42-after",9)]:
        old = sorted(p.parent for p in (Path("runtime")/prev).glob("*/report.json"))
        if len(old) != count:
            raise ValueError("Missing D41 data")
        for left in old:
            right = Path("runtime")/post/left.name
            row = review(left.name, left, right, group, changes)
            if any(row[k] for k in ("lost","removed","added","errors_after")):
                raise ValueError(f"Regression or scope change: {row}")
            rows.append(row)
            if left.name == "hashicorp__vault":
                audit = audit_vault(left, right)
                print(row)
        summary = Counter()
        for r in rows:
            if r["group"] == group:
                summary.update({k:v for k,v in r.items() if type(v)==int})
        print(group, dict(summary))
    if len({r["engine"] for r in rows})!=1 or not audit:
        raise ValueError("Inconsistent replay")
    for change in changes:
        if (change["old"],change["new"]) != ("unknown","certificate_identity"):
            raise ValueError(f"Unexpected label change: {change}")
    save(out/"D42_REPLAY.csv", rows)
    save(out/"D42_ROLE_CHANGES.csv", changes)
    save(out/"D42_VAULT_AUDIT.csv", audit)
