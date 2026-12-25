from pqc_migration_tool.worker.controls150 import *
import pytest

def test_isolation():
    s=TenantStore(sqlite3.connect(':memory:'))
    s.submit('a','job')
    assert s.status('a','job') and not s.status('b','job')
