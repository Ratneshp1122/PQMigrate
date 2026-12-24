import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pqc_migration_tool.worker.service import checkout
from pqc_migration_tool.worker.inventory import assess, evidence_graph

ROOT = Path(__file__).parents[1]


def test_lock_hierarchy_and_isolation(tmp_path):
    lock = {"packages": {"":{"dependencies":{"a":"1"}},
        "node_modules/a":{"version":"1","dependencies":{"jose":"2","missing":"1"}},
        "node_modules/jose":{"version":"1"},
        "node_modules/a/node_modules/jose":{"version":"2","dependencies":{"a":"1"}}}}
    (tmp_path/"package-lock.json").write_text(json.dumps(lock))
    (tmp_path/"package.json").write_text('{"dependencies":{"other":"https://token@host/repo.git"}}')
    (tmp_path/"pyproject.toml").write_text('[project]\ndependencies=["cryptography>=43"]')
    (tmp_path/"pom.xml").write_text('<project><dependencies><dependency><groupId>org.bouncycastle</groupId><artifactId>bcprov-jdk18on</artifactId><version>1.8</version></dependency></dependencies></project>')
    (tmp_path/"go.mod").write_text("require golang.org/x/crypto v0.2.0 // indirect")
    errors = []
    graph = evidence_graph(tmp_path, [{"path":p.name} for p in tmp_path.iterdir()], [], errors)
    assert not errors and "token" not in str(graph)
    assert {"source":"package:a@1","relation":"requires","target":"package:jose@2"} in graph
    assert "unresolved_dependency" in str(graph) and "indirect" in str(graph)
    assert sum(e["relation"] == "inventory_lead" for e in graph) == 5
    (tmp_path/"package-lock.json").write_text("{}")
    evidence_graph(tmp_path,[{"path":"package-lock.json"}],[],errors)
    assert len(errors)==1


def test_review_horizon():
    record = {"finding":{"id":"id","role":"key_establishment","detection_type":"linked_operation",
                         "operation":"exchange","status":"quantum_vulnerable"}}
    context = {"criticality":"high","confidentiality_years":8,"migration_years":2,"planning_horizon_years":10}
    result = assess([record], context)
    assert result["score"] == 7 and result["hndl"] == "review"
    assert assess([record], {})["hndl"] == "unknown"
    record["finding"]["operation"] = "configure"
    assert assess([record], context)["hndl"] == "unknown"
    with pytest.raises(ValueError):
        assess([],{"migration_years":True})


def test_private_catalog(tmp_path):
    mount = tmp_path/"private"
    mount.mkdir()
    t = {"id":"test","ownerId":7,"path":"private"}
    job = {"target_id":"test","owner_id":7}
    assert checkout([t],job,tmp_path,True,mount)[0] == mount
    for targets in ([t,t],[dict(t,ownerId=8)],[dict(t,path=".")],[{"id":"test","path":"private"}]):
        with pytest.raises(PermissionError):
            checkout(targets,job,tmp_path,True,mount)


def test_private_incremental_replay(tmp_path):
    src = tmp_path/"src"
    src.mkdir()
    (src/"code.py").write_text("import hashlib\n# EXCERPT_MARKER\n")
    (src/"key.go").write_text('package a\nimport "crypto/ed25519"\nfunc f(){ed25519.Verify(nil,nil,nil)}')
    (src/"app.js").write_text("""import {sign as doSign, publicEncrypt} from "node:crypto";
doSign("sha256", data, key);
publicEncrypt(k, data);
globalThis.crypto.subtle.deriveBits({name:"ECDH",public:k},key,128);
function other(crypto){crypto.subtle.sign("Ed25519",k,d)}
""")
    (src/"package.json").write_text('{"dependencies":{"jose":"5"}}')
    (src/"C.java").write_text("""import javax.crypto.KeyAgreement;
class C { void f(){KeyAgreement.getInstance("X25519","p");
java.security.MessageDigest.getInstance("SHA-256");} }""")

    def run(i):
        out = tmp_path/str(i)
        subprocess.run([sys.executable,str(ROOT/"worker"/"scan_runner.py"),str(src),str(out)],
                       check=True,timeout=60,env=dict(os.environ,PRIVATE_ONLY="true"))
        assert not (out/"source").exists()
        report = json.loads((out/"report.json").read_text("utf8"))
        assert not report["errors"] and "EXCERPT_MARKER" not in str(report)
        return report, json.loads((out/"provenance.json").read_text("utf8"))

    a, info = run(1)
    assert sum(info["local_cache_hits"].values()) == 0
    assert "manifest_scope" in str(a["evidence_graph"])
    assert [r["finding"]["operation"] for r in a["records"]
            if r["finding"]["location"]["file_path"]=="app.js"].count("sign")==1
    assert {"derive","encrypt","configure"} <= {r["finding"]["operation"] for r in a["records"]}
    b, info = run(2)
    assert info["local_cache_hits"] == {".py":1,".go":1}
    assert info["platform_cache_hits"] == 2 and a["evidence_graph"] == b["evidence_graph"]
    (src/"key.go").write_text("package a\n")
    c, info = run(3)
    assert info["local_cache_hits"] == {".py":1,".go":0}
    assert not any(r["finding"]["location"]["file_path"]=="key.go" for r in c["records"])

def test_runtime_names_and_shadowing(tmp_path):
    from pqc_migration_tool.scanner.platform_calls import java_calls, js_calls, Parser, Language, tree_sitter_java, tree_sitter_javascript
    def rows(fn, grammar, code):
        return list(fn(Parser(Language(grammar.language())).parse(code).root_node))
    java = rows(java_calls, tree_sitter_java, b"""
import java.security.Signature;
class C { void select(String algo){ Signature.getInstance(algo); } }
""")
    assert [(x[2],x[3],x[4]) for x in java] == [("JCA Signature","configure","signature")]
    js = rows(js_calls, tree_sitter_javascript, b"""
const jws = require("jws");
const {generateKeyPairSync, createPrivateKey} = require("node:crypto");
generateKeyPairSync("rsa", {});
createPrivateKey(data);
jws.verify(data, header.alg, key);
""")
    assert [(x[2],x[3],x[4]) for x in js] == [
        ("RSA","generate","unknown"), ("Node crypto","parse","unknown"), ("JWS","verify","unknown")]
    assert not rows(js_calls, tree_sitter_javascript,
                    b'const jws=require("jws"); function f(jws){jws.sign(data)}')


def test_worker_timeout_budget(monkeypatch):
    from pqc_migration_tool.worker.service import analysis_timeout
    monkeypatch.delenv("ANALYSIS_TIMEOUT_SECONDS", raising=False)
    assert analysis_timeout() == 300
    monkeypatch.setenv("ANALYSIS_TIMEOUT_SECONDS","900")
    assert analysis_timeout() == 900
    for value in ("29", "0", "1801", "infinite"):
        monkeypatch.setenv("ANALYSIS_TIMEOUT_SECONDS",value)
        with pytest.raises(ValueError):
            analysis_timeout()
