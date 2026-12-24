from datetime import date
import pytest
from research75.dataset import asset_id,capability,freeze,family

def test_keys():
    x=dict(site="a:1:2",primitive="RSA",operation="parse")
    assert asset_id("X",x)==asset_id("x",dict(x,role="signature"))
    assert asset_id("x",x)!=asset_id("x",dict(x,site="a:1:3"))
    assert family("square__go-jose")==family("go-jose__go-jose")

def test_capability():
    r=dict(entries=[dict(provider="p",version="v",observed="2026-10-01",expires="2026-12-31",source="test")])
    assert capability(r,"p","v",date(2026,11,1))
    assert not capability(r,"p",None,date(2026,11,1))
    assert not capability(r,"p","v",date(2027,1,1))
    assert not capability(dict(entries=r["entries"]*2),"p","v",date(2026,11,1))

def test_freeze(tmp_path):
    freeze(tmp_path,{"a":b"x"})
    freeze(tmp_path,{"a":b"x"})
    with pytest.raises(ValueError):freeze(tmp_path,{"a":b"y"})
