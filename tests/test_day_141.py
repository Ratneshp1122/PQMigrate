from pqc_migration_tool.worker.controls150 import *
import pytest

def test_metadata():
    class Sock:
        def version(self):return 'TLSv1.3'
        def cipher(self):return ('TLS_AES_256_GCM_SHA384','TLSv1.3',256)
        def getpeercert(self,binary_form):return None
    assert observe_tls('demo',Sock())['negotiated_group'] is None
    with pytest.raises(ValueError):observe_tls('invalid alias',Sock())
