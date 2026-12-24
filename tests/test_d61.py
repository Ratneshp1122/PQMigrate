from worker.language_inventory import leads
def test_calls():
    for p,call in [["x.c","EVP_DigestSignInit(s)"],["t.cpp","Botan::PK_Signer sig(k)"]]:
        assert list(leads(p,"// "+call+"\n"+call))[0]["line"]==2
        assert not list(leads(p,'println("'+call+'")'))
