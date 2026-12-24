import csv
import hashlib
import json
import pytest
from pqc_migration_tool.scripts.blind_review import compare, prepare, FIELDS


def test_review_packet(tmp_path):
    data=b"import hashlib\n"
    (tmp_path/"sample.py").write_bytes(data)
    manifest=tmp_path/"manifest.json"
    holdout={"root":".","family":"demo","repository":"demo/test","commit":"a"*40,
             "files":{"sample.py":hashlib.sha256(data).hexdigest()}}
    output=tmp_path/"review"
    manifest.write_text(json.dumps({"development_families":["demo"],"holdout":[holdout]}))
    with pytest.raises(ValueError):
        prepare(manifest,output)
    manifest.write_text(json.dumps({"development_families":["other"],"holdout":[holdout]}))
    prepare(manifest,output)
    with pytest.raises(ValueError):
        compare(output)
    for name, role in [("a","signature"), ("b","unknown")]:
        path=output/f"reviewer-{name}.csv"
        with path.open() as f:
            row=next(csv.DictReader(f))
        with path.open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow(dict(row,line=1,column=0,operation="verify",role=role,evidence="fixture"))
    assert compare(output)["disagreements"] == 1
