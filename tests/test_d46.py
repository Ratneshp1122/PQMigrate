from pqc_migration_tool.scanner.rust_calls import rust_calls
from tree_sitter import Parser, Language
import tree_sitter_rust as rs


def scan(code):
    root=Parser(Language(rs.language())).parse(code.encode()).root_node
    return [r[4] for r in rust_calls(root)]


def test_rust():
    assert scan("use ring::{digest,hmac}; fn f(){digest::digest(&digest::SHA256,d); hmac::verify(k,d,t);}") == ["hash","mac"]
    assert scan("use sha2::Sha384 as S; fn f(){ S::digest(b); }")==["hash"]
    assert scan("fn f(){fake::hmac::sign(a,b); ring::hmac::verify(a,b); }")==[]
    assert scan("mod ring {} fn f(){ring::hmac::sign(a,b);}")==[]
    assert scan("fn f(){ring::signature::UnparsedPublicKey::new(alg,b).verify(m,s);}")==["signature","signature"]
