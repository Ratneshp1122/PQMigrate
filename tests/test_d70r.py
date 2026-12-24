"""D70r controls for typed key and certificate consumers and JWS bindings."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from pqc_migration_tool.resolver.go_semantic import GoRoleAnalyzer
from pqc_migration_tool.scanner.java_links import summarize, link
from pqc_migration_tool.scanner.platform_calls import (
    Parser, Language, tree_sitter_java, tree_sitter_javascript, java_calls, js_calls,
    CryptoRole, InferenceResult,
)


def java(use, extra="", other="", package="javax.crypto"):
    raw = f"""
    import java.security.KeyPair;
    import java.security.KeyPairGenerator;
    import java.security.cert.X509Certificate;
    import {package}.Cipher;
    import javax.crypto.KEM;
    import org.bouncycastle.operator.jcajce.JcaContentSignerBuilder;
    class A {{
        void run(Cipher cipher) {{
            KeyPairGenerator g=KeyPairGenerator.getInstance("RSA");
            KeyPair k=g.generateKeyPair();
            {use}
        }}
        {extra}
    }}"""
    root=Parser(Language(tree_sitter_java.language())).parse(raw.encode()).root_node
    assert not root.has_error
    rows=list(java_calls(root))
    l,c,_,_,role,basis=next(r for r in rows if r[3]=="generate")
    f=SimpleNamespace(filepath="A",line=l,col=c,inference=InferenceResult(role=CryptoRole(role),evidence=basis))
    unit=summarize(root,rows)
    units={Path("A"):unit}
    if other:
        units[Path(other)]=unit
    link(units,[f])
    return f.inference


@pytest.mark.parametrize("use,expected",[
    ("cipher.init(Cipher.WRAP_MODE,k.getPublic());","key_transport"),
    ("cipher.init(Cipher.UNWRAP_MODE,k.getPrivate());","key_transport"),
    ("cipher.init(Cipher.WRAP_MODE,k.getPrivate());","unknown"),
    ("cipher.init(Cipher.ENCRYPT_MODE,k.getPublic());","unknown"),
    ('KEM.getInstance("x").newEncapsulator(k.getPublic());',"key_establishment"),
    ('new JcaContentSignerBuilder("x").setProvider(p).build(k.getPrivate());',"signature"),
    ('new JcaContentSignerBuilder("x").build(k.getPublic());',"unknown"),
    ('k=other; cipher.init(Cipher.WRAP_MODE,k.getPublic());',"unknown"),
    ('sink(k); cipher.init(Cipher.WRAP_MODE,k.getPublic());',"unknown"),
    ('if(flag){cipher.init(Cipher.WRAP_MODE,k.getPublic());}',"unknown"),
    ('cipher.init(Cipher.WRAP_MODE,k.getPublic()); new JcaContentSignerBuilder("x").build(k.getPrivate());',"unknown"),
])
def test_consumers(use,expected):
    result=java(use)
    assert result.role.value==expected
    if expected!="unknown":
        assert "; inferred from " in result.evidence


def test_lookalike():
    assert java("cipher.init(Cipher.WRAP_MODE,k.getPublic());",package="app").role==CryptoRole.UNKNOWN


@pytest.mark.parametrize("body,expected",[
    ("return issue(k,new X());","certificate_identity"),
    ("return unrelated();","unknown"),
    ("k=other; return build(k.getPublic());","unknown"),
])
def test_overload_evidence(body,expected):
    helpers=("X509Certificate issue(KeyPair k,String name){"+body+"}"
             "X509Certificate issue(KeyPair k,X name){return build(k.getPublic());}")
    assert java('issue(k,"test");',helpers,"other.java").role.value==expected


@pytest.mark.parametrize("alg,intervening,expected",[
    ("HS256","","mac"),("PS256","","signature"),("none","","unknown"),
    ("RS256","header.alg='none';","unknown"),("HS256","share(header);","unknown"),
])
def test_jws_header(alg,intervening,expected):
    raw="const jws=require('jws');const header={alg:'"+alg+"'};"+intervening+"jws.sign({header,payload,secret});"
    root=Parser(Language(tree_sitter_javascript.language())).parse(raw.encode()).root_node
    assert next(r for r in js_calls(root) if r[2]=="JWS")[4]==expected


@pytest.mark.parametrize("before,after,known",[
    ("var chain []*x.Certificate","chain=append(chain,c)",True),
    ("chain:=[]*x.Certificate{}","chain=append(chain,c)",True),
    ("var chain []any","chain=append(chain,c)",False),
    ("var chain []*x.Certificate","c=other;chain=append(chain,c)",False),
    ("var chain []*x.Certificate","append:=fake;chain=append(chain,c)",False),
    ("","_=c.SignatureAlgorithm",True),
    ("",'_=p.Block{Type:"CERTIFICATE",Bytes:c.Raw}',True),
    ("",'_=p.Block{Type:"OTHER",Bytes:c.Raw}',False),
    ("",'_=fake.Block{Type:"CERTIFICATE",Bytes:c.Raw}',False),
])
def test_cert_evidence(before,after,known):
    src='package p\nimport x "crypto/x509"\nimport p "encoding/pem"\nfunc f(){\n'+before+'\nc,_:=x.ParseCertificate(raw)\n'+after+'\n}'
    _,r=next(GoRoleAnalyzer(src).additional_operations())
    assert r.role==(CryptoRole.CERTIFICATE_IDENTITY if known else CryptoRole.UNKNOWN)
