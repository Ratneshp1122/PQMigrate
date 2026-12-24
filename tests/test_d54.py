from pqc_migration_tool.resolver.go_semantic import GoRoleAnalyzer

def test_helper():
    for param,role in [("*x.Certificate","certificate_identity"),("*other.Certificate","unknown")]:
        raw='package p\nimport x "crypto/x509"\nfunc inspect(c '+param+'){println(c.IsCA)}\nfunc f(){a,e:=x.ParseCertificate(raw);inspect(a)}'
        assert list(GoRoleAnalyzer(raw).additional_operations())[0][1].role.value==role
