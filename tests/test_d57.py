from pqc_migration_tool.scanner.rust_calls import rust_calls
import tree_sitter_rust
from tree_sitter import Language,Parser

def test_types():
    def scan(s):
        return list(rust_calls(Parser(Language(tree_sitter_rust.language())).parse(s.encode()).root_node))
    assert scan("use sha2::Sha384;fn f(){let mut x=Sha384::new();x.finalize();}")[0][3]=="hash"
    assert not scan("fn f(){let x=other::new();x.verify(m,s);}")
