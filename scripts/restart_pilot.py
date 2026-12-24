"""Disposable two-account Spring + worker pilot. Uses synthetic files and loopback only."""
import json
import os
from pathlib import Path
import secrets
import socket
import zipfile
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]


def run(folder):
    jar = next((ROOT/"backend/target").glob("pqmigrate-*.jar"))
    source = folder/"private"
    source.mkdir()
    (source/"app.ts").write_text('import {sign} from "node:crypto";\nsign(null, data, key);')
    (source/"Service.java").write_text('import java.security.Signature; class Service {void f(){Signature s=Signature.getInstance("Ed25519");s.initSign(k);s.sign();}}')
    (source/"app.rs").write_text('use sha2::Sha256; fn f(){Sha256::digest(data);}')
    catalog = folder/"catalog.json"
    catalog.write_text(json.dumps({"targets":[{"id":"isolated","ownerId":1,"name":"pilot",
        "path":str(source),"businessContext":{"criticality":"high"}}]}))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = str(sock.getsockname()[1])
    base = "http://127.0.0.1:"+port
    env = dict(os.environ, PORT=port, SERVER_ADDRESS="127.0.0.1", API_URL=base,
               SPRING_PROFILES_ACTIVE="dev", JWT_SECRET=secrets.token_hex(48),
               WORKER_TOKEN=secrets.token_hex(32), TARGETS_FILE=str(catalog),
               ARTIFACT_DIR=str(folder/"artifacts"), PRIVATE_ONLY="true",
               PRIVATE_CHECKOUT_ROOT=str(source), SPRING_DATASOURCE_URL="jdbc:h2:file:./pilotdb;WRITE_DELAY=0", SPRING_SQL_INIT_DATA_LOCATIONS="file:./accounts.sql")
    env.pop("AMQP_URL",None)
    def call(path, token="", body=None, allowed=(200,)):
        headers={"Content-Type":"application/json"}
        if token:
            headers["Authorization"]="Bearer "+token
        req=urllib.request.Request(base+"/api/"+path,headers=headers,
            data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req,timeout=15) as response:
                if response.status not in allowed:
                    raise RuntimeError(str(response.status))
                return json.load(response)
        except urllib.error.HTTPError as e:
            if e.code not in allowed:
                raise
            return e.code

    @contextmanager
    def server(locked):
        with (folder/"api.log").open("w") as log:
            proc=subprocess.Popen(["java","-jar",str(jar),
                "--live.registration-enabled="+str(not locked).lower(),"--live.private-only=true"],
                cwd=folder,env=env,stdout=log,stderr=subprocess.STDOUT)
            try:
                for _ in range(90):
                    if proc.poll() is not None:
                        raise RuntimeError((folder/"api.log").read_text(errors="replace")[-900:])
                    try:
                        with socket.create_connection(("127.0.0.1",int(port)),timeout=1):
                            break
                    except OSError:
                        time.sleep(1)
                yield
            except Exception:
                log.flush()
                lines=(folder/"api.log").read_text(errors="replace").splitlines()
                print("\n".join(line[:350] for line in lines if "Exception" in line or "ERROR" in line or "Caused by:" in line)[-2200:])
                raise
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

    accounts=[{"email":f"user{i}@pilot.test","password":secrets.token_hex(18)} for i in (1,2)]
    # Pre-provision disposable accounts before exposing the API. No registration window.
    with zipfile.ZipFile(jar) as archive:
        name=next(n for n in archive.namelist() if "/spring-security-crypto-" in n)
        (folder/"crypto.jar").write_bytes(archive.read(name))
    (folder/"Hash.java").write_text("""
import org.springframework.security.crypto.bcrypt.BCrypt;
class Hash {
    public static void main(String[] args) throws Exception {
        var reader = new java.io.BufferedReader(new java.io.InputStreamReader(System.in));
        for (String line; (line=reader.readLine())!=null;)
            System.out.println(BCrypt.hashpw(line,BCrypt.gensalt(12)));
    }
}
""")
    hashes=subprocess.check_output(["java","-cp","crypto.jar","Hash.java"],cwd=folder,
        input="".join(a["password"]+"\n" for a in accounts),text=True).splitlines()
    (folder/"accounts.sql").write_text("".join(
        f"INSERT INTO users (email,password_hash,role) VALUES ('{user['email']}','{digest}','USER');\n"
        for user,digest in zip(accounts,hashes,strict=True)))
    persisted = []
    for i in range(2):
        if i:
            env["SPRING_SQL_INIT_MODE"]="never"
        with server(True):
            first,second=[call("auth/login",body=user)["token"] for user in accounts]
            if i:
                previous=call(persisted[0],first)
                assert previous["scan"]["status"]=="COMPLETE"
                call(persisted[0],second,allowed=(403,404))
                print("PASS database restart, retained evidence and owner checks",flush=True)
            assert call("auth/register",body=accounts[0],allowed=(403,))==403
            assert call("scans/targets",second)==[]
            assert call("scans/targets",first)[0]["id"]=="isolated"
            call("scans",second,{"targetId":"isolated"},(400,403))
            call("scans",first,{"githubUrl":"owner/project"},(403,))
            print("PASS closed registration and account controls",flush=True)
            job=call("scans",first,{"targetId":"isolated"},(202,))
            persisted.append("scans/"+str(job["id"]))
            path="scans/"+str(job["id"])
            subprocess.run([sys.executable,str(ROOT/"worker/service.py"),"--once"],
                           env=env,cwd=folder,check=True,timeout=120)
            detail=call(path,first)
            assert detail["scan"]["status"]=="COMPLETE",detail["scan"]["status"]
            report=detail["report"]
            assert len(report["records"])==4
            assert all(not r["source_evidence"]["lines"] for r in report["records"])
            assert detail["provenance"]["platform_cache_hits"]==3*i
            call(path,second,allowed=(403,404))
            for fmt in ("json","sarif","cbom"):
                url=path+"/report?format="+fmt
                assert call(url,first)
                call(url,second,allowed=(403,404))
            print("PASS attempt",i+1,"4 observations, isolated reports and 3 exports, cache hits",3*i,flush=True)
        assert not list((folder/"artifacts").glob("*/*/source"))


if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=ROOT/"runtime",prefix="pqmigrate-pilot-") as temp:
        run(Path(temp))
    print("PASS disposable pilot cleanup")
