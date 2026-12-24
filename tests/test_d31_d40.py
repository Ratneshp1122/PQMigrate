
from pqc_migration_tool.scanner.platform_calls import java_calls, js_calls, Language, Parser, tree_sitter_java

def test_d31_lifecycle():
    root = Parser(Language(tree_sitter_java.language())).parse(b"""
import java.security.Signature;
import javax.crypto.Cipher;
class C {void f(){
 Signature s = Signature.getInstance("Ed25519");
 s.initSign(k); s.update(b); s.sign(); s.verify(b);
 s.initVerify(k); s.verify(b);
 s = other; s.verify(b);
 Cipher c = Cipher.getInstance("RSA"); c.init(Cipher.ENCRYPT_MODE,k); c.doFinal(b);
 if (ok) {c.init(Cipher.DECRYPT_MODE,k);} c.doFinal(b);
}}""").root_node
    assert [(r[3],r[4]) for r in java_calls(root) if r[3]!="configure"] == [
        ("sign","signature"),("verify","signature"),("encrypt","unknown")]


def test_d32_typed_calls():
    import tree_sitter_typescript as grammar
    for language in (grammar.language_typescript(), grammar.language_tsx()):
        root = Parser(Language(language)).parse(b"""
import {sign as issue} from 'node:crypto';
const fn = (data: Uint8Array) => issue(null, data, key);
function ignore(crypto: any){ crypto.subtle.verify("Ed25519", k, s, d); }
globalThis.crypto.subtle.sign({name:"ECDSA",hash:"SHA-256"},k,d);
""").root_node
        assert not root.has_error
        assert [r[3] for r in js_calls(root)] == ["sign","sign"]


def test_d33_imports():
    import tree_sitter_rust
    from pqc_migration_tool.scanner.rust_calls import rust_calls
    root = Parser(Language(tree_sitter_rust.language())).parse(b"""
use ring::digest as d;
use sha2::{Digest, Sha256};
fn run(){ d::digest(&alg,data); Sha256::digest(data); fake::digest(data);
 println!("rsa::RsaPrivateKey::new()"); }
""").root_node
    assert [r[2] for r in rust_calls(root)] == ["Rust digest","Sha256"]


def test_d34_packages():
    import tree_sitter_javascript as js
    root = Parser(Language(js.language())).parse(b"""
import {jwtVerify as check} from "jose";
const jwt = require("jsonwebtoken");
check(token,key); jwt.sign(payload,key); jwt.decode(token); other.verify(t,k);
""").root_node
    assert [(r[2],r[3],r[4]) for r in js_calls(root)] == [
        ("jose","verify","unknown"),("jsonwebtoken","sign","unknown")]


def test_d35_transitive(tmp_path):
    from pqc_migration_tool.worker.module_graph import module_edges
    files = {"app.ts":'import {x} from "./bridge.js"', "bridge.ts":'export {x} from "./keys"',
             "keys.ts":'import "./app"', "other.ts":'// import "./keys"'}
    for name,code in files.items():
        (tmp_path/name).write_text(code)
    rows=[{"finding":{"location":{"file_path":"keys.ts"},"detection_type":"linked_operation"}}]
    edges=list(module_edges(tmp_path,[{"path":n} for n in files],rows))
    assert len(edges)==3 and ("file:app.ts","imports_module","file:bridge.ts") in edges


def test_d37_cert(tmp_path):
    import ssl, hashlib
    from pip._vendor import certifi
    from pathlib import Path
    from pqc_migration_tool.worker.tls_inventory import tls_edges
    pem = Path(certifi.where()).read_text("utf8").split("-----BEGIN CERTIFICATE-----")[1].split("-----END CERTIFICATE-----")[0]
    pem = "-----BEGIN CERTIFICATE-----"+pem+"-----END CERTIFICATE-----"
    (tmp_path/"site.crt").write_text(pem)
    (tmp_path/"app.conf").write_text("ssl_certificate site.crt;\nssl_certificate /other.crt;\nssl_protocols TLSv1.3;\nssl_certificate_key secret.key;")
    edges = list(tls_edges(tmp_path,[{"path":n} for n in ["site.crt","app.conf"]],[]))
    assert ("file:app.conf","configured_certificate","cert:sha256:"+hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()) in edges
    assert len(edges)==4 and "secret.key" not in str(edges)


def test_d38_external(tmp_path):
    import json,pytest
    from pqc_migration_tool.worker.cbom_import import projection
    graph=[{"relation":"configured_certificate","target":"cert:sha256:"+"a"*64}]
    doc={"bomFormat":"CycloneDX","specVersion":"1.6","components":[
      {"type":"cryptographic-asset","bom-ref":"private.example","cryptoProperties":{"assetType":"certificate"},
       "hashes":[{"alg":"SHA-256","content":"a"*64}]},
      {"type":"cryptographic-asset","bom-ref":"tls","cryptoProperties":{"assetType":"protocol"}}],
      "dependencies":[{"ref":"tls","dependsOn":["private.example"]}]}
    file=tmp_path/"cbom.json"
    file.write_text(json.dumps(doc))
    assert projection(file,graph)["configured_matches"]==1
    assert len(graph)==3 and "private.example" not in str(graph)
    doc["components"].append(doc["components"][0])
    file.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        projection(file,graph)


def test_d39_score():
    from pqc_migration_tool.scripts.score_review import measure
    files=[(str(i),"sha","a.py","digest") for i in range(10)]
    gold={f+(1,0):("verify","signature") for f in files}
    pred=dict(gold)
    del pred[files[0]+(1,0)]
    pred[files[1]+(1,0)]=("verify","unknown")
    pred[files[2]+(3,0)]=("verify","signature")
    r=measure(files,gold,pred,{files[0]:"timeout"})
    assert r["metrics"]["tpr"]==r["metrics"]["precision"]==0.9
    assert r["metrics"]["end_to_end_role_accuracy"]==0.8
    assert r["metrics"]["failure_rate"]==0.1
    assert r["repository_bootstrap_95"]["tpr"][1]==1


def test_d39_comparison(tmp_path):
    from pqc_migration_tool.scripts.score_review import evaluate
    from pqc_migration_tool.scripts.blind_review import FIELDS,compare,write
    import csv,pytest
    file=dict(repository="sample/one",commit="c"*40,path="src/code.ts",sha256="d"*64)
    write(tmp_path/"frozen-files.csv",FIELDS[:4],[file])
    call=dict(file,line=1,column=2,operation="sign",role="signature",evidence="fixture")
    for name in ("reviewer-a","gold"):
        write(tmp_path/(name+".csv"),FIELDS,[call])
    write(tmp_path/"reviewer-b.csv",FIELDS,[dict(call,role="unknown")])
    compare(tmp_path)
    write(tmp_path/"scanner.csv",FIELDS+["status"],[dict(call,status="ok")])
    write(tmp_path/"baseline.csv",FIELDS+["status"],[dict(file,operation="none",evidence="timeout",status="timeout")])
    tools=[tmp_path/"scanner.csv",tmp_path/"baseline.csv"]
    with pytest.raises(ValueError):
        evaluate(tmp_path,tools)
    path=tmp_path/"disagreements.csv"
    with path.open() as f:
        row=next(csv.DictReader(f))
    row.update(final_operation="sign",final_role="signature",reason="controlled test")
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=row.keys()); w.writeheader(); w.writerow(row)
    result=evaluate(tmp_path,tools)
    assert result["scanner"]["metrics"]["tpr"]==1
    assert result["baseline"]["metrics"]["tpr"]==0
    assert result["baseline"]["failure_types"]=={"timeout":1}

