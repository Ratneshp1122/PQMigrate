from pqc_migration_tool.scanner.platform_calls import Parser,Language,tree_sitter_java,java_calls

def calls(code):
    tree=Parser(Language(tree_sitter_java.language())).parse(code.encode())
    assert not tree.root_node.has_error
    return list(java_calls(tree.root_node))

def test_imports():
    body='class A{void f(){KeyPairGenerator g=KeyPairGenerator.getInstance("RSA"); KeyPair p=g.generateKeyPair();}}'
    assert calls("import java.security.*;"+body)[-1][3]=="generate"
    assert not calls("import java.security.*; import other.KeyPairGenerator;"+body)
    assert not calls("import java.security.*; import unknown.*;"+body)
