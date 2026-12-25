from pqc_migration_tool.scanner.consumer150 import *
src=b'package main\nimport "crypto/x509"\nfunc use(){ cert,err:=x509.ParseCertificate(buf); alias:=cert; client.Accept(alias) }'

def test_wrapper(tmp_path):
    (tmp_path/'a.go').write_bytes(src)
    r=review_hints(tmp_path,[{'path':'a.go'}])[0]
    assert r['decision']=='review_only' and r['kind']=='wrapper' and 'role' not in r
