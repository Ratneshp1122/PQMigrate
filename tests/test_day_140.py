from pqc_migration_tool.patcher.controlled import *
import pytest

def test_no_apply():
    files,diff,meta=proposal()
    assert set(files)=={'fixture.py','requirements.txt'} and meta['state']=='local_draft'
    assert meta['patch_sha256']==digest(diff)
