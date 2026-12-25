from pqc_migration_tool.report.portfolio import *

def test_no_attestation():
    assert controls({'x':dict(advice=dict(rule_hash='v'),evidence='h',owner=None)})[0]['assessment']=='unverified'
