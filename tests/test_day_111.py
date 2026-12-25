from pqc_migration_tool.resolver.go_semantic import GoRoleAnalyzer

def test_certificate_checks():
    def role(use):
        src='package main\nimport "crypto/x509"\nfunc use(){ c,err:=x509.ParseCertificate(buf); '+use+' }'
        return list(GoRoleAnalyzer(src).additional_operations())[0][1].role.value
    assert role('_=c.BasicConstraintsValid')=='certificate_identity'
    assert role('c=other;_=c.BasicConstraintsValid')=='unknown'
