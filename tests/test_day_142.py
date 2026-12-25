from pqc_migration_tool.worker.controls150 import *
import pytest

def test_public_only():
    for value in ['','PRIVATE KEY','-----BEGIN CERTIFICATE-----bad-----END CERTIFICATE-----']:
        with pytest.raises((ssl.SSLError,ValueError)):certificates(value,[])
