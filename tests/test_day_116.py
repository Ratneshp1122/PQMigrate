from pqc_migration_tool.mapper.advisory import *

def test_policy():
    f=dict(primitive_name='RSA (Go stdlib)',role='signature',operation='sign',detection_type='linked_operation',confidence='direct')
    assert evaluate(f)['target']=='ML-DSA-65'
    assert evaluate(dict(f,operation='decrypt'))['target'] is None
