"""Production-flow controls. Snippets are parsed, never executed."""
import pytest
from pqc_migration_tool.resolver.go_semantic import GoRoleAnalyzer

HEADER = """package test
import (
 "crypto/x509"
 "crypto/rsa"
 "crypto/ecdsa"
 "crypto/aes"
)
"""
WRAP = """
func load(raw []byte) (*rsa.PublicKey,error) {
 p,e:=x509.ParsePKIXPublicKey(raw)
 if e!=nil {return nil,e}
 public,ok:=p.(*rsa.PublicKey)
 if !ok {return nil,err}
 return public,nil
}
func use(){
 pub,err:=load(raw)
 block,err:=aes.NewCipher(material)
 msg,err:=rsa.EncryptOAEP(h,r,pub,material,nil)
}
"""
EXCHANGE = """
func derive(){
 p,e:=x509.ParsePKCS8PrivateKey(a)
 priv,ok:=p.(*ecdsa.PrivateKey)
 local,e:=priv.ECDH()
 q,e:=x509.ParsePKIXPublicKey(b)
 pub,ok:=q.(*ecdsa.PublicKey)
 peer,e:=pub.ECDH()
 shared,e:=local.ECDH(peer)
}
"""
CERT = """
func read(){
 cert,e:=x509.ParseCertificate(raw)
 return inspect(cfg,cert,now)
}
func inspect(cfg Config, leaf *x509.Certificate, now Time) bool {
 return leaf.NotAfter.Before(now)
}
"""


def parse(body,header=HEADER):
    engine=GoRoleAnalyzer(header+body)
    assert not engine.tree.root_node.has_error
    return [r for p,r in engine.additional_operations() if p=="crypto/x509"]


@pytest.mark.parametrize("body,role,count",[
    (WRAP,"key_transport",1),(EXCHANGE,"key_establishment",2),(CERT,"certificate_identity",1)])
def test_positive(body,role,count):
    results=parse(body)
    assert len(results)==count
    assert all(x.role.value==role and x.confidence.value=="inferred" and "line" in x.evidence for x in results)


@pytest.mark.parametrize("body,old,new",[
    (WRAP,"NewCipher(material)","NewCipher(other)"),
    (WRAP,"msg,err:=","material=other;msg,err:="),
    (WRAP,"msg,err:=","pub=other;msg,err:="),
    (WRAP,"msg,err:=","rsa:=fake;msg,err:="),
    (WRAP,"msg,err:=","also,err:=load(raw);msg,err:="),
    (WRAP,"return public,nil","return other,nil"),
    (WRAP,"return public,nil","public=other;return public,nil"),
    (WRAP,"pub,material","pub,plaintext"),
    (EXCHANGE,"shared,e:=","peer=other;shared,e:="),
    (EXCHANGE,"local.ECDH(peer)","peer.ECDH(local)"),
    (EXCHANGE,"local.ECDH(peer)","local.ECDH(other)"),
    (EXCHANGE,"pub.ECDH()","pub.Bytes()"),
    (EXCHANGE,"*ecdsa.PublicKey","*fake.PublicKey"),
    (CERT,"leaf.NotAfter","other.NotAfter"),
    (CERT,"return inspect","cert=other;return inspect"),
    (CERT,"return leaf","leaf=other;return leaf"),
    (CERT,"*x509.Certificate","*custom.Certificate"),
    (CERT,"return inspect","inspect:=fake;return inspect"),
])
def test_abstain(body,old,new):
    assert old in body
    results=parse(body.replace(old,new))
    assert results and all(x.role.value=="unknown" for x in results)
