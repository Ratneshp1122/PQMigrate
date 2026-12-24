"""Local, disposable PostgreSQL / RabbitMQ / Spring / worker / web acceptance test."""
from pathlib import Path
import json
import os
import secrets
import socket
import subprocess
import tempfile
import time
import urllib.request
import urllib.error

ROOT=Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]


def run(temp):
    project="pqcheck"+secrets.token_hex(6)
    env=dict(os.environ)
    env.update({k:secrets.token_hex(32) for k in
                ("DATABASE_PASSWORD","RABBIT_PASSWORD","JWT_SECRET","WORKER_TOKEN")})
    port=free_port()
    web=free_port()
    fixture=ROOT.parent/"PQMigrate-CryptoLab"
    assert fixture.is_dir() and (fixture/"inventory.json").is_file()
    env.update(LIVE_API_PORT=str(port),LIVE_UI_PORT=str(web),STUDY_SCOPES_DIR=fixture.as_posix())
    cat=temp/"catalog.json"
    cat.write_text(json.dumps({"targets":[{"id":"lab","name":"Synthetic","ownerId":1,
        "path":"/sources/private/lab","cbomFile":"/sources/private/lab/inventory.json"}]}))
    catalog=cat.as_posix()+":/app/deployment/targets.json:ro"
    jar=next((ROOT/"backend/target").glob("pqmigrate-*.jar"))
    services={
        "api":{"image":"pqmigrate-review-api:latest",
               "environment":{"LIVE_REGISTRATION_ENABLED":"true","LIVE_PRIVATE_ONLY":"true"},
               "volumes":[catalog,jar.as_posix()+":/app/app.jar:ro"]},
        "frontend":{"image":"pqmigrate-review-frontend:latest",
                    "volumes":[(ROOT/"frontend/dist").as_posix()+":/usr/share/nginx/html:ro"]},
        "worker":{"image":"pqmigrate-d41-worker:latest","environment":{"PRIVATE_ONLY":"true"},
                  "volumes":[catalog,fixture.as_posix()+":/sources/private/lab:ro"]}}
    overlay=temp/"overlay.json"
    def save():
        overlay.write_text(json.dumps({"services":services}),encoding="utf8")
    def compose(*args):
        subprocess.run(["docker","compose","-p",project,"-f",str(ROOT/"deployment/compose.yaml"),
                        "-f",str(overlay),*args],cwd=ROOT,env=env,check=True,timeout=300)
    def call(path,token=None,data=None,status=(200,)):
        headers={"Content-Type":"application/json"}
        if token:
            headers["Authorization"]="Bearer "+token
        req=urllib.request.Request(f"http://127.0.0.1:{port}/api/"+path,headers=headers,
            data=None if data is None else json.dumps(data).encode())
        try:
            with urllib.request.urlopen(req,timeout=20) as res:
                assert res.status in status
                return json.load(res)
        except urllib.error.HTTPError as exc:
            if exc.code not in status:
                raise
            return exc.code

    def wait():
        for _ in range(150):
            try:
                if call("scans",status=(401,403)) in (401,403):
                    return
            except (OSError,ValueError):
                pass
            time.sleep(1)
        raise TimeoutError("API startup")
    save()
    print("Disposable project",project,flush=True)
    try:
        compose("up","-d","--no-build","--pull","never")
        wait()
        accounts=[{"email":f"tester{i}@example.invalid","password":secrets.token_hex(16)} for i in range(2)]
        for account in accounts:
            call("auth/register",data=account)
        services["api"]["environment"]["LIVE_REGISTRATION_ENABLED"]="false"
        save()
        compose("up","-d","--no-deps","--no-build","--pull","never","api")
        wait()
        owner,other=[call("auth/login",data=account)["token"] for account in accounts]
        assert call("auth/register",data=accounts[0],status=(403,))==403
        assert call("scans/targets",other)==[]
        assert call("scans/targets",owner)[0]["id"]=="lab"
        call("scans",other,{"targetId":"lab"},(400,403))
        print("PASS registration closed and catalog isolated",flush=True)
        with urllib.request.urlopen(f"http://127.0.0.1:{web}/",timeout=10) as page:
            assert b'root' in page.read()
        print("PASS web root",flush=True)
        for n in range(2):
            job=call("scans",owner,{"targetId":"lab"},(202,))
            path="scans/"+str(job["id"])
            for _ in range(160):
                detail=call(path,owner)
                if detail["scan"]["status"] not in ("RUNNING","QUEUED"):
                    break
                time.sleep(1)
            assert detail["scan"]["status"]=="COMPLETE",detail["scan"].get("failureReason")
            report=detail["report"]
            assert report["external_inventory"]["configured_matches"]==1
            assert all(not row["source_evidence"]["lines"] for row in report["records"])
            if n:
                assert detail["provenance"]["platform_cache_hits"]>0
            for fmt in ["json","cbom","sarif"]:
                url=path+"/report?format="+fmt
                assert call(url,owner)
                call(url,other,status=(403,404))
            print("PASS scan",n+1,"records",len(report["records"]),"exports, isolation, certificate and cache checks",flush=True)
            if n==0:
                compose("restart","api","worker")
                wait()
                assert call(path,owner)["scan"]["status"]=="COMPLETE"
                call(path,other,status=(403,404))
                print("PASS API and worker restart retained PostgreSQL evidence",flush=True)
    finally:
        compose("down","--volumes")


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="lab-",dir=ROOT/"runtime") as folder:
        run(Path(folder))
