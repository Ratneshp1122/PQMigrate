import pytest
from pqc_migration_tool.resolver.go_semantic import GoRoleAnalyzer

@pytest.mark.parametrize("body,expected",[
    ("_, err = x.CreateCertificate(r,t,p,pub,k)", "signature"),
    ("_, err = x.CreateCertificateRequest(r,t,k)", "signature"),
    ("_, err = x.CreateCertificate(r,t,p,k,other)", "unknown"),
    ("_, err = fake.CreateCertificate(r,t,p,pub,k)", "unknown"),
    ("k = other; _, err = x.CreateCertificateRequest(r,t,k)", "unknown"),
    ("if ok { k := other; _, err = x.CreateCertificateRequest(r,t,k) }", "unknown"),
    ("return k", "unknown")])
def test_signing_use(body,expected):
    src='package example\nimport x "crypto/x509"\nfunc f(){ k,err := x.ParsePKCS8PrivateKey(b); '+body+' }'
    result=list(GoRoleAnalyzer(src).additional_operations())
    assert len(result)==1 and result[0][1].role.value==expected
