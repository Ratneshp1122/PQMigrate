from pqc_migration_tool.patcher.controlled import *
import pytest

def test_sizes():
    with pytest.raises(ValueError):validate_sizes(dict(signature_bytes=1,ciphertext_bytes=1088,shared_bytes=32))
