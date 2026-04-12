from fastapi.testclient import TestClient
from main import app
c = TestClient(app)

def test_metrics_endpoint():
    r = c.get("/metrics")
    assert r.status_code == 200
    assert "swarm_plans_total" in r.text
    assert "swarm_auth_failures_total" in r.text

def test_health():
    r = c.get("/health")
    assert r.status_code == 200
