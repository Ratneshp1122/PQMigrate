from worker.language_inventory import leads
def test_calls():
    for p,call in [["t.swift","SHA256.hash(b)"],["t.dart","sha256.convert(b)"],["t.rb","OpenSSL::PKey::RSA.new(k)"],["t.php","openssl_sign(d)"]]:
        assert list(leads(p,"// "+call+"\n"+call))[0]["line"]==2
        assert not list(leads(p,'println("'+call+'")'))
