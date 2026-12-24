from worker.service import analysis_environment

def test_analysis_environment(monkeypatch):
    for name in ["AMQP_URL","WORKER_TOKEN","DATABASE_PASSWORD","AWS_SECRET_ACCESS_KEY","GITHUB_TOKEN","PYTHONPATH","PQMIGRATE_KEY_METADATA"]:
        monkeypatch.setenv(name,"secret")
    monkeypatch.setenv("PRIVATE_ONLY","true")
    env=analysis_environment()
    assert "secret" not in env.values()
    assert env["PRIVATE_ONLY"]=="true"
    assert "PATH" in env and env["PYTHONNOUSERSITE"]=="1"
