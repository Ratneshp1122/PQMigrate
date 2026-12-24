import pytest
import tree_sitter_java,tree_sitter_go
from tree_sitter import Parser,Language
from collections import defaultdict
from pqc_migration_tool.scanner.java_evidence import resolve,roundtrips,symbols,walk,pos,name
from pqc_migration_tool.scanner.go_jose_evidence import consumers

def java(body,helper="",imports=""):
    src="""import java.security.KeyPair;
import java.security.Signature;
import javax.crypto.Cipher;
import javax.crypto.KeyAgreement;
"""+imports+" class Example { void test() { KeyPair kp = factory.generateKeyPair(); "+body+" } "+helper+" }"
    root=Parser(Language(tree_sitter_java.language())).parse(src.encode()).root_node
    assert not root.has_error
    sites={pos(n) for n in walk(root) if n.type=="method_invocation" and name(n)=="generateKeyPair"}
    return [v[0] for v in resolve(root,sites).values()]

def test_bound_local_helper():
    use="use(kp);"
    method="private void use(KeyPair input) { Signature s = get(); s.initVerify(input.getPublic()); }"
    assert java(use,method)==["signature"]
    assert not java(use,method+" private void use(Object x) {}")
    assert not java(use,method.replace("private","public"))
    assert not java(use,method.replace("input.getPublic()","kp.getPublic()"))

@pytest.mark.parametrize("body",[
    "Signature s=get(); s.initSign(other.getPrivate());",
    "Fake s=get(); s.initSign(kp.getPrivate());",
    "Signature s=get(); s.initSign(kp.getPublic());",
    "Signature s=get(); kp=other; s.initSign(kp.getPrivate());",
    "Signature s=get(); if(ok) kp=other; s.initSign(kp.getPrivate());",
    "Signature s=get(); s.initSign(kp.getPrivate()); KeyAgreement a=get(); a.init(kp.getPrivate());",
    "consume(kp.getPublic().getEncoded());",
    "Object x=kp.getPrivate(); x=other; Signature s=get(); s.initSign(x);",
    "Object x=kp.getPrivate(); Runnable r=()->sign(x);",
    "assertEquals(spec.getName(),kp.getPublic().getAlgorithm());",
])
def test_abstain(body):
    assert not java(body)

def test_generator_alias_and_accessors():
    assert java("PrivateKey x=kp.getPrivate(); Signature s=get(); s.initSign(x);")==["signature"]
    assert java("Signature s=get(); s.initSign(kp.getPrivate());","class Signature {}")==[]
    assert java("KeyAgreement a=get(); a.doPhase(kp.getPublic(),true);")==["key_establishment"]
    assert java("KeyPair other=factory.generateKeyPair(); Signature s=get(); s.initSign(other.getPrivate());")==["signature"]

def test_cert_proof_and_competing_agreement():
    imp="import org.bouncycastle.pkcs.jcajce.JcaPKCS10CertificationRequestBuilder; import org.bouncycastle.operator.jcajce.JcaContentSignerBuilder;"
    body="new JcaPKCS10CertificationRequestBuilder(subject,kp.getPublic()); new JcaContentSignerBuilder(alg).build(kp.getPrivate());"
    assert java(body,imports=imp)==["certificate_identity"]
    assert not java(body+"KeyAgreement a=get(); a.init(kp.getPrivate());",imports=imp)

def test_cipher_roundtrip():
    def check(extra="",compare="input",payload="message"):
        src="""import javax.crypto.Cipher; class T {void f(){
        byte[] input=PAYLOAD;
        EXTRA
        enc.init(Cipher.ENCRYPT_MODE,k);
        byte[] intermediate=enc.doFinal(input);
        dec.init(Cipher.DECRYPT_MODE,k);
        byte[] recovered=dec.doFinal(intermediate);
        assertArrayEquals(COMPARE,recovered);
        }}""".replace("EXTRA",extra).replace("COMPARE",compare).replace("PAYLOAD",payload)
        root=Parser(Language(tree_sitter_java.language())).parse(src.encode()).root_node
        assert not root.has_error
        return roundtrips(root,{(5,28):"encrypt",(7,25):"decrypt"},symbols(root))
    assert len(check())==2
    assert not check(compare="other")
    assert not check(payload="key.getEncoded()")
    assert not check(extra="rng.nextBytes(input);")

def test_jose_receiver_identity():
    defs=defaultdict(list,{("","ParseSigned"):[("(*JSONWebSignature, error)","parser.go",4)],
                           ("JSONWebSignature","Verify"):[("","sign.go",8)]})
    def check(change="",arg="key"):
        src="""package jose
func run(){
key, err := x509.ParsePKIXPublicKey(data)
obj, err := ParseSigned(msg,alg)
CHANGE
obj.Verify(ARG)
}
""".replace("CHANGE",change).replace("ARG",arg)
        root=Parser(Language(tree_sitter_go.language())).parse(src.encode()).root_node
        assert not root.has_error
        return list(consumers(root,defs))
    assert len(check())==1
    assert not check(arg="another")
    assert not check("key = other")
    assert not check("obj = other")
    defs["","ParseSigned"].append(("(*Other, error)","other.go",0))
    assert not check()
