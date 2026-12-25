from pqc_migration_tool.report.portfolio import *

def test_trace():
    a=dict(repo='r',revision='c',operation='sign',owner='t',evidence='sha',advice=dict(source={},decision='REVIEW',blockers=['client'],target=None))
    assert engineering({'x':a})[0]['blockers']==['client']
