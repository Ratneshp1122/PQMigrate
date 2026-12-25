from pqc_migration_tool.mapper.readiness import *
import pytest
def test_edges():
    v=dict(org='bank',kind='verifier')
    i=dict(org='bank',kind='issuer',verifiers=['v'])
    assert prerequisites({'v':v,'i':i})['i']==['v']
    with pytest.raises(ValueError):prerequisites({'v':dict(v,org='other'),'i':i})
