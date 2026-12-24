"""Read only operator-selected, sanitized offline key metadata."""
import json, hashlib, re
from pathlib import Path

FIELDS={"aws":("KeyId","KeySpec"),"azure":("kid","kty"),"gcp":("name","algorithm"),
        "vault":("name","type"),"hsm":("label","key_type"),"kubernetes":("name","type")}


def metadata(path):
    path=Path(path)
    if path.stat().st_size>2000000:
        raise ValueError("Metadata exceeds 2 MB")
    rows=json.loads(path.read_text("utf8"))
    if not isinstance(rows,list) or len(rows)>5000:
        raise ValueError("Expected a bounded metadata list")
    result=[]
    for row in rows:
        if not isinstance(row,dict) or row.get("provider") not in FIELDS:
            raise ValueError("Unsupported provider")
        provider=row["provider"]
        key,kind=FIELDS[provider]
        if set(row)!={"provider",key,kind} or not isinstance(row[key],str) or not row[key]:
            raise ValueError("Only provider, identifier and key type are accepted")
        if not isinstance(row[kind],str) or not re.fullmatch("[A-Za-z0-9_./-]{1,64}",row[kind]):
            raise ValueError("Invalid algorithm metadata")
        tag=hashlib.sha256((provider+"|"+row[key]).encode()).hexdigest()
        result.append({"source":"key:"+tag,"relation":"inventory_metadata","target":provider+":"+row[kind]})
    return result
