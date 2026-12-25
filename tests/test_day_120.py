from pqc_migration_tool.mapper.advisory import *
import pytest
@pytest.mark.parametrize('role,op,expected',[('signature','sign','ML-DSA-65'),('encryption','encrypt','Review envelope encryption design'),('key_transport','encrypt','Redesign transport protocol'),('unknown','sign',None),('key_establishment','derive',None)])
def test_mapping(role,op,expected):
    f=dict(primitive_name='RSA',operation=op,role=role,confidence='direct',detection_type='linked_operation')
    assert evaluate(f)['target']==expected
    assert evaluate(dict(f,confidence='ambiguous'))['decision']=='ABSTAIN'
    assert not evaluate(f)['allow_write']
