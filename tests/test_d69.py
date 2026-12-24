from pqc_migration_tool.exporters.cbom import build_cbom
def test_edges():
    doc=build_cbom(dict(records=[],role_coverage=dict(eligible=1,answered=0),evidence_graph=[dict(relation="configured_certificate",source="a",target="b")]))
    assert any(p["value"]=="a -> b" for p in doc["properties"])
    assert doc["specVersion"]=="1.7"
