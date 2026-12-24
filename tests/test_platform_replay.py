import json
import subprocess
import sys
from pathlib import Path


def test_platform_replay(tmp_path, monkeypatch):
    source = tmp_path / "src"
    source.mkdir()
    monkeypatch.setenv("PQMIGRATE_BUSINESS_CONTEXT", json.dumps({
        "criticality": "high", "confidentiality_years": 20, "planning_horizon_years": 10}))
    (source / "A.java").write_text('''import java.security.Signature;
import javax.crypto.Cipher;
class A {
  void init() throws Exception {
    Signature.getInstance("SHA256withRSA");
    Cipher.getInstance("RSA");
    // Signature.getInstance("Ed25519");
  }
}''')
    (source / "sign.js").write_text('''import c from "node:crypto";
c.sign("sha256",data,key);
globalThis.crypto.subtle.verify("Ed25519", key, signature, data);
''')
    (source / "fake.js").write_text('function fake(crypto){crypto.subtle.sign("Ed25519",k,d)}')
    (source / "package-lock.json").write_text('{"packages":{"node_modules/jose":{"version":"5.0.0"}}}')
    (source / "main.go").write_text('''package demo
import "crypto/ecdh"
import "crypto"
import ed "crypto/ed25519"
import "crypto/x509"
func exchange(k *ecdh.PrivateKey, p *ecdh.PublicKey) ([]byte,error) { return k.ECDH(p) }
func verify(k ed.PublicKey, msg, sig []byte) bool { return ed.Verify(k,msg,sig) }
func check(k ed.PublicKey, m, s []byte) bool { return verify(k,m,s) }
func shadow(verify func() bool) bool { return verify() }
func closure() { _ = func() { verify(nil,nil,nil) } }
func other(k crypto.Signer) { k.Sign(rand, msg, opts) }
func parse(b []byte) { x509.ParseCertificate(b) }
''')

    def run(index):
        out = tmp_path / str(index)
        subprocess.run([sys.executable, str(Path(__file__).parents[1]/"worker"/"scan_runner.py"),
                        str(source), str(out)], check=True, timeout=45)
        return (json.loads((out/"report.json").read_text(encoding="utf8")),
                json.loads((out/"provenance.json").read_text())["platform_cache_hits"])

    report, hits = run(1)
    assert not report["errors"] and hits == 0
    linked = [(f["location"]["file_path"], f["operation"], f["role"])
              for row in report["records"] if (f := row["finding"])["detection_type"] == "linked_operation"]
    assert sorted(linked) == sorted([
        ("main.go","exchange","key_establishment"), ("main.go","verify","signature"),
        ("main.go","parse","unknown"), ("A.java","configure","signature"),
        ("A.java","configure","unknown"), ("sign.js","sign","signature"), ("sign.js","verify","signature")])
    encoded = json.dumps(report["records"])
    assert "Same-file wrapper calls: verify at 8:" in encoded
    assert "verify at 9:" not in encoded and "verify at 10:" not in encoded
    assert report["business_review"]["hndl"] == "review"
    assert any(e["target"] == "package:jose@5.0.0" for e in report["evidence_graph"])
    assert run(2)[1] == 3
    (source / "sign.js").write_text("// no calls")
    changed, hits = run(3)
    assert hits == 2
    assert all(r["finding"]["location"]["file_path"] != "sign.js" for r in changed["records"])
