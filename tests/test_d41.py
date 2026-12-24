from pqc_migration_tool.scanner.platform_calls import Parser,Language,tree_sitter_java,java_calls

def java_role(body):
    raw = ("import java.security.KeyPairGenerator; import java.security.Signature; import javax.crypto.KeyAgreement; import javax.crypto.Cipher; class C{ void run(){"
           'KeyPairGenerator g=KeyPairGenerator.getInstance("EC"); KeyPair p=g.generateKeyPair();'
           + body+"}}")
    root=Parser(Language(tree_sitter_java.language())).parse(raw.encode()).root_node
    assert not root.has_error
    return next(row for row in java_calls(root) if row[3]=="generate")

def test_generated_key_roles():
    sig='Signature s=Signature.getInstance("SHA256withECDSA"); s.initSign(p.getPrivate());'
    exchange='KeyAgreement k=KeyAgreement.getInstance("ECDH"); k.init(p.getPrivate());'
    assert java_role(sig)[4]=="signature"
    assert java_role(exchange)[4]=="key_establishment"
    for body in ("",sig+exchange,"p = other;"+sig, "fake.initSign(p.getPrivate());",
                 sig+'Cipher c=Cipher.getInstance("RSA"); c.init(Cipher.ENCRYPT_MODE,p.getPublic());'):
        assert java_role(body)[4]=="unknown"

def test_parenthesized_decorator():
    from pqc_migration_tool.scanner.platform_calls import parse_compatible,js_calls
    import tree_sitter_javascript as js
    src=b"""class C {
  @(task(function* () { crypto.subtle.sign("Ed25519",k,m); }).on("ready"))
  f;
}"""
    root,_=parse_compatible(Parser(Language(js.language())),src,".js")
    assert not root.has_error
    assert next(js_calls(root))[:2]==[2,src.splitlines()[1].index(b"crypto")]


def test_recovery():
    from pqc_migration_tool.scanner.platform_calls import parse_compatible
    import tree_sitter_rust as rust,tree_sitter_typescript as ts
    # The grammar places the error inside the type for a single-letter name.
    # Refuse to rewrite type names. This still has to be reported as partial.
    ambiguous, notes = parse_compatible(Parser(Language(rust.language())),
        b"fn x<T>() where T: A, dyn B: C<T>, { sha2::Sha256::digest(b); }", ".rs")
    assert ambiguous.has_error and not notes
    for grammar, ext, code in [(rust.language(),".rs",b"fn x<T>() where T: A, dyn Provider: C<T>, { sha2::Sha256::digest(b); }"),
                              (ts.language_tsx(),".tsx",b"const z=<b>News & Events?</b>; crypto.subtle.sign('Ed25519',k,d);")]:
        root, _=parse_compatible(Parser(Language(grammar)),code,ext)
        assert not root.has_error and root.end_byte==len(code)
        broken,notes=parse_compatible(Parser(Language(grammar)),code+b" {{{",ext)
        assert broken.has_error and not notes

