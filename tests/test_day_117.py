from pqc_migration_tool.mapper.advisory import *

def test_registry():
    p=dict(name='lab',version='1',algorithm='ML-DSA-65',verified=True,evidence='lab-run',observed='2026-01-01',expires='2027-01-01')
    c=dict(provider='lab',version='1',providers=[p],as_of='2026-12-25')
    assert supported(c,p['algorithm'])
    assert not supported(dict(c,providers=[p,p]),p['algorithm'])
    assert not supported(dict(c,as_of=p['expires']),p['algorithm'])
