import os, pathlib, tempfile
from fastapi.testclient import TestClient

def test_alert_hook_matches_runbook(monkeypatch):
    d = tempfile.mkdtemp()
    p = pathlib.Path(d) / "rb.yaml"
    p.write_text("""
id: rb-alert-test
title: "Test"
severity: warning
match: { signals: [cpu_spike], cloud: aws }
remediate: { auto: false, steps: [] }
""")
    monkeypatch.setenv("SWARM_RUNBOOK_DIR", d)
    from runbooks import schema
    import importlib; importlib.reload(schema)

    import security; security.API_KEYS = {"testkey"}
    from main import app
    c = TestClient(app, raise_server_exceptions=False)
    r = c.post("/hooks/alert",
               json={"alert_name": "ECS cpu_spike on web", "cloud": "aws"},
               headers={"X-API-Key": "testkey"})
    assert r.status_code == 200
    assert "rb-alert-test" in r.json()["matched_runbooks"]
