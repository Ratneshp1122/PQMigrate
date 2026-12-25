from pqc_migration_tool.mapper.readiness import *

def test_schedule():
    a=dict(org='a',owner='dev',rollback=True,evidence_verified=True)
    t={'v':dict(a,kind='verifier'),'i':dict(a,kind='issuer',verifiers=['v']),'c':dict(a,requires=['c'])}
    assert schedule(t)['order']==['v','i']
    t['v']['rollback']=False
    assert not schedule(t)['order']
