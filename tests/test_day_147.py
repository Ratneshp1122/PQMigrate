from pqc_migration_tool.worker.controls150 import *
import pytest

def test_auth():
    s=TenantStore(sqlite3.connect(':memory:'))
    secret=secrets.token_urlsafe(32)
    a=dict(sha256=hashlib.sha256(secret.encode()).hexdigest(),role='operator',tenant='a',expires=time.time()+30,revoked=False)
    assert s.request([a],secret,'a','submit','j')==('queued',None)
    for bad in (dict(a,role='reader'),dict(a,revoked=True),dict(a,tenant='b'),dict(a,expires=0)):
        with pytest.raises(PermissionError):s.request([bad],secret,'a','submit','j')
