import pytest
from lab100.matrix import scenarios,check
from lab100.alias import candidate
from lab100.incremental import update

@pytest.mark.parametrize("row",list(scenarios()),ids=lambda c:c["id"][:12])
def test_matrix(row):
    baseline=check(row)
    assert baseline==([row["expected"]] if row["flow"]==0 else ["unknown"])
    predictions=[x.role.value for x in candidate(row["source"]) if x.operation.value==row["operation"]]
    assert (predictions or ["unknown"])==[row["expected"]]

def test_ambiguous_alias():
    row=next(x for x in scenarios() if x["mode"]=="typed" and x["flow"]==1)
    for bind in ["if flag:\n        tmp = obj","tmp = obj\n    tmp = other","tmp = obj\n    exec(code)","x=obj\n    y=x\n    tmp=y"]:
        assert not any(r.role.value!="unknown" for r in candidate(row["source"].replace("tmp = obj",bind)))

def test_real_resolver_refresh():
    source=next(x["source"] for x in scenarios() if x["mode"]=="typed" and x["flow"]==1)
    old={"keys":source,"wrapper":"from keys import process","api":"import wrapper","unrelated":"import os"}
    def analyze(files,scope):
        return {k:[(x.operation.value,x.role.value) for x in candidate(files[k])] for k in scope}
    new=dict(old,keys=source.replace("tmp = obj","tmp = UserRecord()"))
    prev=analyze(old,old)
    actual,changes=update(old,new,prev,analyze)
    assert actual==analyze(new,new) and actual!=prev
    assert changes["invalidated"]==["api","keys","wrapper"]
