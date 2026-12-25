from pqc_migration_tool.scanner.consumer150 import *
src=b'package main\nimport "crypto/x509"\nfunc use(){ cert,err:=x509.ParseCertificate(buf); alias:=cert; client.Accept(alias) }'

def test_key_trace():
    assert list(traces(parse(src)))[0]['consumer']=='client.Accept'
    assert not list(traces(parse(src.replace(b'client.',b'alias=other;client.'))))
    assert list(traces(parse(src.replace(b'ParseCertificate',b'ParsePKCS8PrivateKey'))))[0]['argument']==0
