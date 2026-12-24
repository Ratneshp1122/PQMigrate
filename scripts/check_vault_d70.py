"""Submit a local pinned snapshot as the existing review user; no credentials printed."""
from pathlib import Path
import json,urllib.request,time,hashlib

api="http://127.0.0.1:18080"
def request(path,body=None,token=None):
    h={"Content-Type":"application/json"}
    if token:
        h["Authorization"]="Bearer "+token
    req=urllib.request.Request(api+path,headers=h,data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(req,timeout=50) as r:
        return json.load(r)

account=json.loads(Path("runtime/review-account-e34cb848.json").read_text('utf-8-sig'))
token=request("/api/auth/login",account)["token"]
target="vault-d70"
path=Path("runtime/d70-scan.txt")
if not path.exists():
    state=request("/api/scans",{"targetId":target},token)
    path.write_text(str(state["id"]))
sid=int(path.read_text())
print("Review scan",sid,flush=True)
last=""
for attempt in range(235):
    data=request("/api/scans/"+str(sid),token=token)
    info=data["scan"]
    state=(info["status"],info["stage"],info["progressFiles"])
    if state!=last:
        print(state,flush=True)
        last=state
    if info["status"] not in {"RUNNING","QUEUED"}:
        if info["status"]=="FAILED":
            raise SystemExit(info.get("failureReason"))
        result=dict(id=sid,coverage=info["coverage"],files=info["filesScanned"],total=info["totalFindings"],
                    errors=data["report"]["errors"],**{k:data["provenance"].get(k) for k in ("source_commit","analyzer_tree_sha256","snapshot_sha256")})
        print(result)
        Path("runtime/d70-live.json").write_text(json.dumps(result,indent=2))
        break
    time.sleep(9)
else:
    raise TimeoutError
