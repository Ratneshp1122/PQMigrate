from pqc_migration_tool.mapper.readiness import *

def test_drift():
    db=sqlite3.connect(':memory:')
    a={'k':dict(org='x',repo='r',evidence='1')}
    def tick():return monitor(db,'x','r',a)
    assert tick()=={'k':'new'} and tick()=={}
    a['k']['evidence']='2'
    assert tick()=={'k':'reopen'}
    a.clear()
    assert tick()=={'k':'missing'}
