"""Exercise the running API and independent worker using real source, without printing credentials."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import secrets
import time
import urllib.request
import urllib.error

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--target",default="paramiko")
    parser.add_argument("--api",default="http://127.0.0.1:8080")
    parser.add_argument("--repository")
    parser.add_argument("--ref",default="")
    args=parser.parse_args()
    suffix="" if args.api=="http://127.0.0.1:8080" else "-"+hashlib.sha256(args.api.encode()).hexdigest()[:8]
    def request(path,body=None,token=None,expected=200):
        headers={"Content-Type":"application/json"}
        if token: headers["Authorization"]="Bearer "+token
        req=urllib.request.Request(args.api+path,data=None if body is None else json.dumps(body).encode(),headers=headers)
        with urllib.request.urlopen(req,timeout=30) as response:
            assert response.status==expected,(path,response.status)
            raw=response.read()
            return json.loads(raw) if raw else None
    account_name="review-account.json" if args.api=="http://127.0.0.1:8080" else "review-account-"+hashlib.sha256(args.api.encode()).hexdigest()[:8]+".json"
    account_file=ROOT/"runtime"/account_name
    if account_file.exists():
        account=json.loads(account_file.read_text())
        token=request("/api/auth/login",account)["token"]
    else:
        account={"email":"review-"+secrets.token_hex(4)+"@example.test","password":secrets.token_urlsafe(24)}
        token=request("/api/auth/register",account)["token"]
        account_file.write_text(json.dumps(account,indent=2))
    source={"githubUrl":args.repository,"ref":args.ref} if args.repository else {"targetId":args.target}
    scan=request("/api/scans",source,token,202)
    scan_id=scan["id"]
    def collect_events():
        transcript='';cursor=0;deadline=time.monotonic()+(390 if args.repository else 100)
        while time.monotonic()<deadline:
            req=urllib.request.Request(f"{args.api}/api/scans/{scan_id}/events?after={cursor}",headers={"Authorization":"Bearer "+token,"Accept":"text/event-stream"})
            with urllib.request.urlopen(req,timeout=90) as response:
                part=response.read().decode()
            transcript+=part
            for line in part.splitlines():
                if line.startswith('id:'):cursor=max(cursor,int(line[3:].strip()))
            if 'event:finished' in part:return transcript
        raise TimeoutError('Progress stream did not reach a terminal event')
    with ThreadPoolExecutor(max_workers=1) as pool:
        stream=pool.submit(collect_events)
        start=time.monotonic()
        while True:
            detail=request(f"/api/scans/{scan_id}",token=token)
            if detail["scan"]["status"] not in {"QUEUED","RUNNING"}: break
            if time.monotonic()-start>(360 if args.repository else 90): raise TimeoutError("Scan did not finish within the verification deadline")
            time.sleep(1)
        event_text=stream.result(timeout=30)
    assert detail["scan"]["status"] in {"COMPLETE","COMPLETE_WITH_ERRORS"},detail["scan"]
    report=detail["report"]
    assert detail["scan"]["createdAt"].endswith("Z"),"Job timestamps must identify UTC explicitly"
    assert report["total_findings"]==len(report["records"])
    assert "event:progress" in event_text and "event:finished" in event_text
    assert detail["provenance"]["snapshot_sha256"]
    downloads={}
    for fmt in ("json","sarif","cbom"):
        document=request(f"/api/scans/{scan_id}/report?format={fmt}",token=token)
        downloads[fmt]=document
        (ROOT/"runtime"/f"verified{suffix}-{scan_id}.{fmt}.json").write_text(json.dumps(document,indent=2),encoding="utf-8")
    assert downloads["json"]==report
    recovered=[r for r in report["records"] if r["finding"]["location"]["file_path"].endswith("ed25519key.py")
               and r["finding"]["location"]["line_number"]==211 and r["finding"]["operation"]=="verify"]
    if args.repository:
        assert detail['provenance'].get('repository_url')
        assert len(report.get('source_commit','')) in (40,64)
        assert report['source_commit']==detail['provenance'].get('source_commit')
    if args.target=="paramiko" and not args.repository:
        assert recovered,"Expected the source-backed Paramiko verification finding"
        assert not report["errors"]
    if args.target=="review-fixtures" and not args.repository:
        assert "malformed.py: SyntaxError" in report["errors"]
        assert detail["scan"]["status"]=="COMPLETE_WITH_ERRORS"
    checks={"api_url":args.api,"target":args.repository or args.target,"source_commit":report.get('source_commit'),"scan_id":scan_id,"status":detail["scan"]["status"],
        "files":report["files_scanned"],"findings":report["total_findings"],"errors":report["errors"],
        "source_snapshot_sha256":detail["provenance"]["snapshot_sha256"],
        "report_sha256":detail["scan"]["reportSha256"],"live_events":True,"exports":["json","sarif","cbom"],
        "paramiko_verification_site_present":bool(recovered),"elapsed_seconds":round(time.monotonic()-start,2),
        "claim":"Engineering integration check; not independently labelled accuracy"}
    out=ROOT/"runtime"/f"live-verification{suffix}-{scan_id}.json"
    out.write_text(json.dumps(checks,indent=2))
    (ROOT/"runtime"/f"live-events{suffix}-{scan_id}.txt").write_text(event_text)
    print(json.dumps(checks,indent=2))


if __name__=="__main__": main()
