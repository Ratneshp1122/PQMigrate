from pqc_migration_tool.patcher.controlled import *
import pytest

def test_standalone():
    assert select('standalone-v1','ECDH','key_establishment')=='ML-KEM-768'
    with pytest.raises(ValueError):select('standalone-v1','RSA','encryption')
