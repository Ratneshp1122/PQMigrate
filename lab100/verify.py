"""Offline release evidence checks. Does not authorize deployment."""
import json,csv,hashlib,html,zipfile,re,os,tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
from threading import Thread
from urllib.request import urlopen
from .packet import ROOT,rows,read,digest

def verify():
    data=json.loads(Path("frontend/src/pages/evidence100.json").read_bytes())
    checks=read("D100_STATUS.json")
    offline=(ROOT/"P30_OFFLINE.html").read_bytes()
    assert checks["release"]=="HOLD" and not checks["independent_evaluation"]["passed"]
    assert len(data["views"])==15
    assert data["id"]==read("P30_DEMO.json")["snapshot"]
    assert read("D93_REFRESH.json")["equal_to_full"]
    assert read("D90_LAB.json")["gate"]["blockers"]==["human_approval"]
    for name,value in data["views"][12]["rows"]:assert digest(ROOT/name)==value
    bundles=list(Path("frontend/dist/assets").glob("EvidencePage-*.js"))
    assert len(bundles)==1 and data["id"].encode() in bundles[0].read_bytes()
    assert len(data["views"][11]["rows"])==36
    assert len(data["views"][1]["rows"])==len(rows("D80_REPLAY.csv"))==57
    for row,report in zip(data["views"][1]["rows"],rows("D80_REPLAY.csv")):
        assert report["status"]==row[2]
        if report["status"]!="blocked_size_limit":assert row[-2:]==[report["answered"],report["sites"]]
    assert all(html.escape(v["title"]) in offline.decode("utf8") for v in data["views"])
    class Local(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path!="/":return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(offline)
    with HTTPServer(("127.0.0.1",0),Local) as server:
        t=Thread(target=server.handle_request,daemon=True)
        t.start()
        with urlopen("http://127.0.0.1:%s/"%server.server_port,timeout=5) as res:assert res.read()==offline
        t.join(5)
    print("Offline HTTP, dashboard bundle, 57 attempts, 36 tool outcomes and evidence hashes checked")

def package():
    # Explicit selection. The development workspace includes private reviewer data and credentials.
    files=[ROOT/f for f in ["D100_STATUS.json","D93_REFRESH.json","D94_GRAPH.json","P30_DEMO.json","P30_OFFLINE.html","P06_REGISTRY.json","P06_AGGREGATES.json","D77_CALIBRATION.json","D79_INVENTORY.json","D90_FIXTURE.diff","D90_LAB.json","D99_MATRIX.json","D99_AST.json","D80_REPLAY.csv"]]
    files+=[Path("docs/D100-RUNBOOK.md"),Path("scripts/d90.ps1"),Path("scripts/replay_d75.py"),Path("worker/service.py")]
    for folder in ["lab100","research80","deployment/d100"]:
        files.extend(f for f in Path(folder).iterdir() if f.is_file() and f.suffix in (".py",".sh",".sql",".txt",".json",".yaml",".sha256",""))
    for pattern in ["tests/test_d99_matrix.py","tests/test_d95_environment.py","tests/test_d100_controls.py","frontend/src/pages/*100.*","frontend/src/pages/EvidencePage.tsx","frontend/src/App.tsx","frontend/src/components/Layout.tsx"]:
        files.extend(Path(".").glob(pattern))
    manifest={p.as_posix():digest(p) for p in sorted(set(files))}
    out=Path("runtime/d100")
    out.mkdir(exist_ok=True,parents=True)
    target=out/"PQMigrate-D100-internal.zip"
    with zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED) as bundle:
        for name in manifest:bundle.write(name,name)
        bundle.writestr("SHA256.json",json.dumps(manifest,indent=2))
    with zipfile.ZipFile(target) as bundle:
        assert bundle.testzip() is None
        for name,h in manifest.items():assert hashlib.sha256(bundle.read(name)).hexdigest()==h
    print(target,len(manifest),digest(target))

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Run without optimization")
    verify()
    package()
