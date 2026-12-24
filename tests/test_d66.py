from worker.frameworks import framework_edges
def test_lead(tmp_path):
    (tmp_path/"f.java").write_text("// x.oauth2ResourceServer()\nhttp.oauth2ResourceServer(cfg);")
    assert list(framework_edges(tmp_path,[{"path":"f.java"}]))==[("file:f.java","framework_candidate","framework:spring-security:2")]
