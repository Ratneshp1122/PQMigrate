from pqc_migration_tool.scanner.platform_calls import js_calls, Parser, Language, tree_sitter_javascript as js


def roles(code):
    root=Parser(Language(js.language())).parse(code.encode()).root_node
    return [r[4] for r in js_calls(root)]


def test_digest():
    assert roles("import {createHash as h} from 'node:crypto'; h('sha256').update(data).digest();")==["hash"]
    assert roles("crypto.subtle.digest('SHA-384', data);")==["hash"]
    assert not roles("fake.createHash('sha256').digest();")
    assert not roles("import c from 'crypto'; c.createHash('sha256').other().digest()")


def test_jws():
    code="const j=require('jws');"
    assert roles(code+"j.sign({header:{alg:'PS256'},key:k});j.verify(s,'HS256',k)")==["signature","mac"]
    assert roles(code+"j.sign({header:{alg:'PS256',...opts}});")==["unknown"]
