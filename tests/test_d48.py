from pqc_migration_tool.scanner.platform_calls import Parser,Language,tree_sitter_java,java_calls


def test_lightweight():
    def roles(pkg):
        src="import "+pkg+".Signer; class A{void f(Signer s){s.generateSignature(); s.verifySignature(data); s.verifySignature();}}"
        tree=Parser(Language(tree_sitter_java.language())).parse(src.encode())
        return [r[3] for r in java_calls(tree.root_node)]
    assert roles("org.bouncycastle.crypto")==["sign","verify"]
    assert roles("other.crypto")==[]
