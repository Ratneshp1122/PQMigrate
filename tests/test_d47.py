from pathlib import Path
from types import SimpleNamespace
from pqc_migration_tool.scanner.java_links import summarize,link
from pqc_migration_tool.scanner.platform_calls import Parser,Language,tree_sitter_java,java_calls,InferenceResult,CryptoRole


def test_crossfile():
    units={}
    for name, code in {"A":'void f(){ KeyPairGenerator g=KeyPairGenerator.getInstance("RSA"); KeyPair p=g.generateKeyPair(); B.issue(p); }',
                       "B":'static X509Certificate issue(KeyPair k){return build(k.getPublic());}'}.items():
        src="package p; import java.security.KeyPair; import java.security.KeyPairGenerator; import java.security.cert.X509Certificate; class "+name+"{"+code+"}"
        root=Parser(Language(tree_sitter_java.language())).parse(src.encode()).root_node
        units[Path(name)]=summarize(root,list(java_calls(root)))
    site=units[Path("A")][1][0][0]
    f=SimpleNamespace(filepath="A",line=site[0],col=site[1],inference=InferenceResult(role=CryptoRole.UNKNOWN,evidence="test"))
    link({**units,Path("B2"):units[Path("B")]},[f])
    assert f.inference.role==CryptoRole.UNKNOWN
    link(units,[f])
    assert f.inference.role==CryptoRole.CERTIFICATE_IDENTITY
