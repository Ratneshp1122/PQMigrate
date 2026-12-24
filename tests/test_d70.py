import pytest
from worker.language_inventory import leads

@pytest.mark.parametrize("ext,call", [("c","EVP_DigestSignInit"),("cpp","Botan::PK_Signer"),("kt","Signature.getInstance"),("cs","RSA.Create"),("swift","SHA256.hash"),("php","openssl_sign"),("rb","OpenSSL::Cipher.new"),("dart","sha256.convert")])
@pytest.mark.parametrize("i",range(64))
def test_lexical_matrix(ext,call,i):
    source=(" "*(i%4))+call+(" "*(i//4%4))+"(input)"
    form=i//16
    candidate=[source,"// "+source,'print("'+source+'")',"/* "+source+" */"][form]
    assert bool(list(leads("file."+ext,candidate)))==(form==0)
