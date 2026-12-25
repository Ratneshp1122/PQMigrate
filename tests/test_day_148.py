from pqc_migration_tool.worker.controls150 import *
import pytest

def test_failover(tmp_path):
    a,b=[TenantStore(sqlite3.connect(tmp_path/'pilot.db')) for _ in range(2)]
    a.submit('org','job');b.submit('org','job')
    j,old=claim(a,'org')
    assert not claim(b,'org')
    with a.db:a.db.execute('update pilot_jobs set until_s=0')
    _,new=claim(b,'org')
    with pytest.raises(PermissionError):finish(a,'org',j,old,'old')
    finish(b,'org',j,new,'ok')
    assert not claim(a,'org') and a.status('org',j)==('done','ok')
