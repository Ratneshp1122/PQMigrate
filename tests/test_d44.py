from pqc_migration_tool.scanner.platform_calls import Parser,Language,tree_sitter_java,java_calls


def scan(src):
    tree = Parser(Language(tree_sitter_java.language())).parse(src.encode())
    assert not tree.root_node.has_error
    return list(java_calls(tree.root_node))


def test_typed():
    hits=scan("import java.security.Signature; class A {boolean f(Signature s){if(ok) return s.verify(data); return false;}}")
    assert [r[3] for r in hits]==["verify"]
    assert not scan("import local.Signature; class A {void f(Signature s){s.sign();}}")
    assert not scan("import java.security.Signature; class A {void f(Signature s){s.sign(a);}}")

def test_key():
    for algo,role in [('X25519','key_establishment'),('ED25519','signature'),('RSA','unknown')]:
        rows=scan('import java.security.KeyPairGenerator; class A {void f(){KeyPairGenerator g=KeyPairGenerator.getInstance("'+algo+'"); KeyPair p=g.generateKeyPair();}}')
        assert rows[-1][4]==role
