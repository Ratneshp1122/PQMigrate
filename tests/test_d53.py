from pqc_migration_tool.scanner.platform_calls import Parser,Language,tree_sitter_java,java_calls

def calls(code):
    tree=Parser(Language(tree_sitter_java.language())).parse(code.encode())
    assert not tree.root_node.has_error
    return list(java_calls(tree.root_node))

def test_key_flow():
    a='import java.security.*; class A{void f(){KeyPairGenerator g=KeyPairGenerator.getInstance("RSA"); KeyPair p=g.generateKeyPair(); PrivateKey k=p.getPrivate(); Signature s=Signature.getInstance("SHA256withRSA");'
    for gap,role in [("", "signature"),("k=other;", "unknown"),("pass(k);","unknown")]:
        rows=calls(a+gap+"s.initSign(k);}}")
        assert next(r[4] for r in rows if r[3]=="generate")==role
