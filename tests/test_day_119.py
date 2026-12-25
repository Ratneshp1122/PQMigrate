from pqc_migration_tool.mapper.advisory import *

def test_pki():
    f=dict(primitive_name='X.509',role='certificate_identity',operation='parse',detection_type='linked_operation',confidence='inferred')
    assert 'issuer_ready' in evaluate(f)['blockers']
    assert not evaluate(f)['allow_write']
