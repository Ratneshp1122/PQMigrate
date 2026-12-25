from pqc_migration_tool.patcher.controlled import *
import pytest

def test_registry():
    assert select('detached-v1','RSA','signature')=='ML-DSA-65'
    with pytest.raises(ValueError):select('standalone-v1','RSA','key_transport')
