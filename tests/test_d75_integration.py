from datetime import date
import pytest
from research75.integrate import enrich,holdout_allowed

def test_evidence_boundary():
    site=dict(id="a",path="p",line=1,source_sha256="sha",commit="abc",provider=None,human_label=None)
    pred=dict(id="a",role="unknown")
    row=dict(asset="a",path="p",line=1,proposal={"role":"signature"})
    cap=dict(provider="lab",version="v",source="fixture",observed="2026-01-01",expires="2027-01-01")
    binding=dict(cap,id="a",commit="abc",source_sha256="sha",key_provenance="mock")
    def run(b):
        return list(enrich([site],[pred],[row],dict(entries=[cap]),b,date(2026,12,24)))[0]
    r=run([binding])
    assert r["evidence"]["role"]=="unknown" and r["human_label"] is None
    assert r["capability"]==cap and r["key_provenance"]=="mock"
    assert not run([dict(binding,commit="x")])["capability"]
    assert not run([binding,binding])["capability"]
    with pytest.raises(ValueError):list(enrich([site],[pred,pred],[],{},[],date.today()))

def test_unseen():
    item=dict(repository="square/go-jose",source_sha256="a")
    assert not holdout_allowed([dict(item,source_sha256="b")],[dict(item,repository="go-jose__go-jose")],[])
    assert not holdout_allowed([dict(item,repository="new/repo")],[],[item])
    assert holdout_allowed([dict(item,repository="new/repo",source_sha256="b")],[item],[])
