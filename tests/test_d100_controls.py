from lab100.incremental import update
from lab100.policy import gate,REQUIRED
import ast
import pytest

def analyze(src,targets):
    return {k:[ast.unparse(n) for n in ast.walk(ast.parse(src[k])) if isinstance(n,ast.Call)] for k in targets}

def test_incremental():
    src={"a":"def sign(k):return k.sign(b'old')","b":"from a import sign\nsign(k)","c":"import b","isolated":"x=3"}
    before=analyze(src,src)
    changed=dict(src,a="def sign(k):return k.sign(b'new')")
    result,log=update(src,changed,before,analyze)
    assert result==analyze(changed,changed)
    assert log["symbols"]==[("a","sign")]
    assert log["invalidated"]==["a","b","c"]
    assert update(src,dict(src,b="from a import *"),before,analyze)[1]["full"]
    assert update(src,src,before,analyze,True)[0]==before
    assert update(src,{k:v for k,v in src.items() if k!="a"},before,analyze)[1]["invalidated"]==["a","b","c"]
    with pytest.raises(ValueError):update(src,changed,before,lambda *_:{})

def test_exhaustive_patchgate():
    for mask in range(1<<len(REQUIRED)):
        flags={k:bool(mask & 1<<i) for i,k in enumerate(REQUIRED)}
        assert gate(flags)["eligible_for_manual_application"]==all(flags.values())
