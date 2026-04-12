from fastapi.testclient import TestClient
from main import app
import security
security.API_KEYS = {"testkey"}
c = TestClient(app, raise_server_exceptions=False)

def test_login_wrong_key():
    assert c.post("/auth/login", json={"api_key": "wrong"}).status_code == 401

def test_session_flow():
    r = c.post("/auth/login", json={"api_key": "testkey"})
    assert r.status_code == 200
    assert c.get("/graph").status_code == 200
    c.post("/auth/logout"); c.cookies.clear()
    assert c.get("/graph").status_code == 401

def test_forged_cookie_rejected():
    c.cookies.set("swarm_session", "forged.xxx")
    assert c.get("/graph").status_code == 401
    c.cookies.clear()
