from pqc_migration_tool.patcher.controlled import *
import pytest

def test_regression():
    assert regression({'a':dict(median_us=1)},{'a':dict(median_us=2)})['a']['review']
    with pytest.raises(ValueError):regression({},{})
