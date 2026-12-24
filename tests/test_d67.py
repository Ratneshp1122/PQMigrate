from worker.tls_inventory import tls_edges
def test_tls(tmp_path):
    (tmp_path/"i.yaml").write_text("kind: Ingress\nspec:\n  tls:\n    - secretName: service")
    (tmp_path/"a.conf").write_text("SSLCertificateFile ../missing.crt")
    edges=list(tls_edges(tmp_path,[{"path":"i.yaml"},{"path":"a.conf"}],[]))
    assert {x[1] for x in edges}=={"possible_tls_reference","unresolved_certificate"}
