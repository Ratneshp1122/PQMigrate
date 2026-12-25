from pqc_migration_tool.worker.controls150 import *
import pytest

def test_keys(tmp_path):
    p=tmp_path/'keys.json'
    p.write_text('[{"provider":"aws","KeyId":"private-ref","KeySpec":"RSA_2048"}]')
    item=key_inventory(p,{})[0]
    assert 'private-ref' not in str(item) and item['confirmed'] is False
    p.write_text('[{"provider":"aws","secret":"x"}]')
    with pytest.raises(ValueError):key_inventory(p,{})
