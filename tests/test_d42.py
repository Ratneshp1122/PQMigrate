"""D42 controls for Go X.509 evidence. No target code is executed."""
import pytest

from pqc_migration_tool.resolver.go_semantic import GoRoleAnalyzer
from pqc_migration_tool.schema.models import CryptoRole, ConfidenceLevel, CryptoOperation


def parse(body):
    source = """package sample
import (
    x "crypto/x509"
    t "crypto/tls"
    b "bytes"
    oc "golang.org/x/crypto/ocsp"
)
func f() {
""" + body + "\n}"
    analyzer = GoRoleAnalyzer(source)
    assert not analyzer.tree.root_node.has_error
    results = [r for pkg, r in analyzer.additional_operations() if pkg == "crypto/x509"]
    assert len(results) == 1
    assert results[0].operation == CryptoOperation.PARSE
    return results[0]


@pytest.mark.parametrize("use", [
    "_ = c.Subject.CommonName", "_ = c.VerifyHostname(host)",
    "_, err = x.CreateCertificate(r, template, c, pub, key)",
    "pool := x.NewCertPool(); pool.AddCert(c)",
    "_ = []*x.Certificate{c}", "_ = t.Certificate{Leaf: c}",
    "_ = b.Equal(c.Raw, other.Raw)", "_, err = oc.CreateResponse(c, other, tpl, key)",
])
def test_identity(use):
    result = parse("c, err := x.ParseCertificate(der)\n" + use)
    assert result.role == CryptoRole.CERTIFICATE_IDENTITY
    assert result.confidence == ConfidenceLevel.INFERRED
    assert "at line 10" in result.evidence


@pytest.mark.parametrize("use", [
    "", "return c", "_ = c.PublicKey", "fake.AddCert(c)",
    "_ = custom.Certificate{Leaf: c}", "_ = other.Equal(c.Raw, c.Raw)",
    "c = other; _ = c.Subject", "if ok { c := other; _ = c.Subject }",
    "for _, c := range items { _ = c.Subject }",
    "f := func() { _ = c.Subject }", "mutate(&c); _ = c.Subject",
    'println("c.Subject") // c.Verify(opts)', "pool := x.NewCertPool(); pool = fake; pool.AddCert(c)",
    "if ok { var c Other; _ = c.Subject }",
    "_, err = x.CreateCertificate(r, template, parent, c, key)",
])
def test_no_proof(use):
    assert parse("c, err := x.ParseCertificate(der)\n" + use).role == CryptoRole.UNKNOWN


@pytest.mark.parametrize("method", ["ParsePKIXPublicKey", "ParsePKCS8PrivateKey",
                                    "ParseECPrivateKey", "ParsePKCS1PrivateKey", "ParseCertificates"])
def test_other_material(method):
    assert parse(f"v, err := x.{method}(data); return v").role == CryptoRole.UNKNOWN


@pytest.mark.parametrize("gap,expected", [
    ("if err != nil { return }", True), ("der = foreign", False),
    ("consume(der)", False), ("der[0] = 0", False),
])
def test_issuer(gap, expected):
    r = parse("der, err := x.CreateCertificate(r,tpl,parent,pub,key)\n" + gap +
              "\nc, err := x.ParseCertificate(der)")
    assert r.role == (CryptoRole.CERTIFICATE_IDENTITY if expected else CryptoRole.UNKNOWN)
