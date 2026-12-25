from pqc_migration_tool.report.portfolio import *

def test_manifest(tmp_path):
    p=tmp_path/'a'; q=tmp_path/'b'
    p.write_bytes(b'a');q.write_bytes(b'b')
    m=manifest([p,q])
    assert m==manifest([q,p])
    q.write_bytes(b'c')
    assert m!=manifest([p,q])
