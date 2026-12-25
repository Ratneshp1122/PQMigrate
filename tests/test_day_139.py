from pqc_migration_tool.patcher.controlled import *
import pytest

def test_roundtrip():
    patch=proposal()[1]
    assert rollback(patch)
    with pytest.raises(ValueError):rollback(patch+' ')
