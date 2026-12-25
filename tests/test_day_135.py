from pqc_migration_tool.patcher.controlled import *
import pytest

def test_draft():
    files,diff,record=proposal()
    assert not record['source_write'] and 'pqcrypto==' in diff
    assert record['patch_sha256']==digest(diff)
