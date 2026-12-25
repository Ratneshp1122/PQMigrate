from pqc_migration_tool.mapper.readiness import *

def test_org():
    f=dict(location=dict(file_path='a',line_number=1,column=1),operation='parse',primitive_name='RSA')
    def keys(org,rev):return list(inventory(org,'repo',rev,[f],{}))
    assert keys('a',1)==keys('a',2)!=keys('b',1)
