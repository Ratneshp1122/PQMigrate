from pqc_migration_tool.patcher.controlled import *
import pytest

def test_ast():
    src=(LAB/'fixture.py').read_text()
    assert 'PROVIDER = "ML-DSA-65"' in transform(src,digest(src))
    with pytest.raises(ValueError):transform(src+'#',digest(src+'#'))
