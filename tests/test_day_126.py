from pqc_migration_tool.report.portfolio import *

def test_empty():
    assert executive([])['coverage'] is None
    assert executive([dict(operations=2,answers=1,status='partial')])['coverage']==50
