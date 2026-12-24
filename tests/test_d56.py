from pqc_migration_tool.scanner.platform_calls import js_calls,Parser,Language,tree_sitter_javascript as js

def test_alias():
    def scan(s):
        return list(js_calls(Parser(Language(js.language())).parse(s.encode()).root_node))
    code="const c=require('node:crypto');const h=c.createHash('sha256');"
    assert scan(code+"h.update(x);h.digest()")[0][4]=="hash"
    assert not scan(code+"h=fake;h.digest()")
    assert scan("const a=window.crypto.subtle;a.verify('ECDSA',k,s,d)")[0][3]=="verify"
