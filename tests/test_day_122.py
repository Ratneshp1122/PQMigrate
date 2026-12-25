from pqc_migration_tool.mapper.readiness import *

def test_matrix():
    r=matrix({'a':dict(advice=dict(role='signature',decision='ABSTAIN'))})
    assert r['identity']['least']=='unknown' and r['transport']['least']=='unobserved'
