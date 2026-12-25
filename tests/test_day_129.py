from pqc_migration_tool.report.portfolio import *

def test_changes():
    assert cbom_diff({'components':[{'bom-ref':'x'}]},{'components':[{'bom-ref':'x','name':'n'}]})=={'x':'changed'}
