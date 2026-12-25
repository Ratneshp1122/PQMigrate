from pqc_migration_tool.mapper.advisory import *

def test_protocol():
    assert 'verifiers' in protocol_gaps(dict(protocol='jwt',verifiers='true'))
    assert protocol_gaps({}) and not protocol_gaps(dict(protocol='detached',verifiers=True,message_format=True))
