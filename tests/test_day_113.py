from pqc_migration_tool.scanner.consumer150 import *
src=b'package main\nimport "crypto/x509"\nfunc use(){ cert,err:=x509.ParseCertificate(buf); alias:=cert; client.Accept(alias) }'

def test_cross(tmp_path):
    files={'go.mod':'module demo','use.go':src.replace(b'func use',b'import "demo/client"\nfunc use').decode(),'client/a.go':'package client\nimport "crypto/x509"\nfunc Accept(c *x509.Certificate){}'}
    (tmp_path/'client').mkdir()
    for p,s in files.items():(tmp_path/p).write_text(s)
    assert cross_package(tmp_path,[{'path':p} for p in files])[0]['candidate_path']=='client/a.go'
