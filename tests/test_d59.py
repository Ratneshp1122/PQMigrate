from worker.inventory import evidence_graph
def test_declared(tmp_path):
    (tmp_path/"a.py").write_text("pass")
    (tmp_path/"b.go").write_text("package b")
    path=tmp_path/"pqmigrate-links.json"
    files=[dict(path=x) for x in [path.name,"a.py","b.go"]]
    path.write_text('[["a.py","b.go"]]')
    assert any(e["relation"]=="declared_dependency" for e in evidence_graph(tmp_path,files,[],[]))
    path.write_text('[["a.py","../b.go"]]')
    errors=[]
    evidence_graph(tmp_path,files,[],errors)
    assert errors
