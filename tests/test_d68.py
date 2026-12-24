import pytest,json
from worker.cloud_metadata import metadata,FIELDS

def test_offline(tmp_path):
    p=tmp_path/"keys.json"
    for provider,(key,kind) in FIELDS.items():
        row={"provider":provider,key:"hidden-name",kind:"RSA"}
        p.write_text(json.dumps([row]))
        assert "hidden-name" not in str(metadata(p))
        row["privateKey"]="reject"
        p.write_text(json.dumps([row]))
        with pytest.raises(ValueError):metadata(p)
