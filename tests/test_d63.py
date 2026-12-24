from worker.language_inventory import leads
def test_calls():
    for p,call in [["t.kt","Signature.getInstance(s)"],["t.kt","KeyStore.getInstance(k)"]]:
        assert list(leads(p,"// "+call+"\n"+call))[0]["line"]==2
        assert not list(leads(p,'println("'+call+'")'))
