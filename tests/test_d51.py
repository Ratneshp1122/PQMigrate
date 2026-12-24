from scripts.d51_triage import triage
def test_triage():
    assert list(triage([dict(path="a",operation="sign",role="signature",predictions=[])]))==[("a","missing call")]
