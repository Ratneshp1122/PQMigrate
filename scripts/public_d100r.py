"""Separate public development samples only. Never use them as unseen accuracy cases."""
import csv,sys,os,json,subprocess,shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from worker.acquisition import acquire_repository
from worker.service import analysis_environment
from compare_d41 import save,read,sites
study=Path("docs/research/study44")
base=Path("runtime/d100r")
projects="""pallets/flask pallets/werkzeug pallets/click psf/requests pypa/packaging python/attrs
django/asgiref django/djangoproject.com miguelgrinberg/Flask-HTTPAuth pyca/service-identity
requests/requests-oauthlib oauthlib/oauthlib python-hyper/h2 python-hyper/h11 python-hyper/hpack
encode/httpx encode/httpcore encode/starlette Kludex/starlette fastapi/fastapi
gorilla/websocket gorilla/mux gorilla/csrf gorilla/handlers golang-jwt/jwt
rs/cors go-resty/resty labstack/echo gin-gonic/gin google/go-querystring alexedwards/scs
go-sql-driver/mysql redis/go-redis jackc/pgx golang/time golang/sync
expressjs/express expressjs/session expressjs/cookie-parser expressjs/cors expressjs/cookie-session
jshttp/cookie tj/node-cookie-signature helmetjs/helmet koajs/koa
passportjs/passport jaredhanson/passport-local jaredhanson/passport-oauth2
node-fetch/node-fetch axios/axios auth0/node-jwks-rsa
square/moshi google/guice junit-team/junit4 apache/commons-codec apache/commons-text
apache/commons-io FasterXML/jackson-core jhy/jsoup xerial/sqlite-jdbc
tokio-rs/axum tokio-rs/tokio-tungstenite hyperium/hyper hyperium/http hyperium/tonic
seanmonstar/reqwest serde-rs/json serde-rs/serde dtolnay/thiserror
rust-lang/flate2-rs BurntSushi/rust-csv""".split()
def source(name):
    work=base/"public"/name.replace("/","__")
    work.mkdir(exist_ok=True,parents=True)
    pin=work/"meta.json"
    try:
        if not pin.exists():
            _,meta=acquire_repository(name,None,work,lambda:None,timeout=120,max_bytes=50000000)
            pin.write_text(json.dumps(meta))
        return name,work,read(pin)["source_commit"]
    except (OSError,ValueError,TimeoutError,subprocess.SubprocessError):
        return name,None,""

def scan(item):
    name,work,commit=item
    record=dict(repository=name,commit=commit,status="acquisition_failed",files="",sites="",answers="",snapshot="",engine="")
    if work:
        out=work/"output"
        out.mkdir(exist_ok=True)
        record["status"]="scan_failed"
        env=dict(analysis_environment(),PRIVATE_ONLY="true",PQMIGRATE_CACHE_DIR=str(out.resolve()))
        try:
            with (work/"worker.log").open("w") as log:
                subprocess.run([sys.executable,"-X","utf8",str(base/"engine/worker/scan_runner.py"),str(work/"repository"),str(out),str(work/"meta.json")],env=env,stderr=log,stdout=log,check=True,timeout=420)
            report=read(out/"report.json")
            prov=read(out/"provenance.json")
            observations=sites(report)
            record.update(status="partial" if report["errors"] else "complete",files=report["files_scanned"],sites=len(observations),
                answers=sum(f["role"]!="unknown" for f in observations.values()),engine=prov["analyzer_tree_sha256"],snapshot=prov["snapshot_sha256"])
        except subprocess.SubprocessError:pass
    print(name,record["status"],flush=True)
    return record

if __name__=="__main__":
    previously={r["repository"].lower().replace("__","/") for p in [study/"D80_REPLAY.csv",Path("experiments/study44/versions/v2/repositories.csv")] for r in csv.DictReader(p.open())}
    selection=sorted({n for n in projects if n.lower() not in previously})
    if "--fetch" in sys.argv:
        with ThreadPoolExecutor(3) as pool:
            for n,w,c in pool.map(source,selection):print(n,bool(w),flush=True)
    else:
        def existing(n):
            p=base/"public"/n.replace("/","__")
            return (n,p,read(p/"meta.json")["source_commit"]) if (p/"meta.json").exists() else (n,None,"")
        with ThreadPoolExecutor(2) as pool:
            save(study/"D100R_PUBLIC.csv",list(pool.map(scan,map(existing,selection))))
