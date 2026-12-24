import pytest
from research75.go_index import Index,digest,join,owners

A="""package a
import (
 "crypto/x509"
 b "example.org/app/util"
)
func Use(raw []byte) {
 k,err:=x509.ParsePKCS1PrivateKey(raw)
 b.Process(k)
}
"""
B="""package util
import "crypto/rsa"
func Process(k *rsa.PrivateKey) {
 rsa.SignPKCS1v15(r,k,h,d)
}
"""
RETURN="""package util
import (
 "crypto/x509"
 "crypto/rsa"
)
func Fetch(raw []byte) (*rsa.PrivateKey,error) {
 k,err:=x509.ParsePKCS1PrivateKey(raw)
 if err!=nil {return nil,err}
 return k,nil
}
"""
CALL="""package a
import (
 "crypto/rsa"
 b "example.org/app/util"
)
func Use() {
 k,err:=b.Fetch(raw)
 rsa.SignPSS(r,k,h,d,opts)
}
"""

def trace(root,a=A,b=B,extra=None):
    inputs={"go.mod":"module example.org/app\n","a.go":a,"util/b.go":b,**(extra or {})}
    for path,value in inputs.items():
        p=root/path
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(value.encode())
    index=Index(root,{k:digest(v.encode()) for k,v in inputs.items()})
    path="a.go" if "x509.Parse" in a else "util/b.go"
    i,line=next((i,l) for i,l in enumerate(inputs[path].splitlines()) if "x509.Parse" in l)
    return index.trace(path,i+1,line.index("x509.Parse"))

def test_typed_roundtrip(tmp_path):
    assert trace(tmp_path)["direction"]=="argument"
    assert trace(tmp_path,CALL,RETURN)["direction"]=="return"

@pytest.mark.parametrize("a,b,extra",[
    (A.replace("b.Process","b:=other; b.Process"),B,{}),
    (A.replace("b.Process","k=other; b.Process"),B,{}),
    (A,B.replace("crypto/rsa","fake/rsa"),{}),
    (A,B.replace("r,k,h,d","k,r,h,d"),{}),
    (A,B,{"util/duplicate.go":B}),
    (A,B,{"util/platform_linux.go":"package util"}),
    (A,B,{"util/cycle.go":'package util\nimport "example.org/app"'}),
    (A,B.replace("rsa.Sign","k=other; rsa.Sign"),{}),
    (A,B,{"util/go.mod":"module example.org/app/util"}),
    (CALL.replace("rsa.Sign","k=other; rsa.Sign"),RETURN,{}),
    (CALL,RETURN.replace("return k,nil","return other,nil"),{}),
    (CALL,RETURN.replace("*rsa.PrivateKey","*rsa.PublicKey"),{}),
    (A.replace("b.Process","obj.Process"),B,{}),
])
def test_abstain(tmp_path,a,b,extra):
    assert not trace(tmp_path,a,b,extra)

def test_join_scoping():
    asset=dict(repository="repo",commit="rev",path="svc/main.go",id="test")
    conf=dict(repository="repo",commit="rev",prefix="svc",service="billing",configuration="v2",owner="app")
    assert join(asset,{},[conf],[])["owner"]=="app"
    assert join(asset,{},[dict(conf,commit="old")],[])["owner"] is None
    assert join(asset,{},[conf,conf],[])["owner"] is None
    assert owners("svc/main.go","* @all\n/svc/ @team")==["@team"]
