"""Lightweight load test — how many /graph reqs per second does one worker sustain."""
import time, pytest
from fastapi.testclient import TestClient
from main import app
import security
security.API_KEYS = {"testkey"}

@pytest.mark.slow
def test_graph_throughput():
    c = TestClient(app)
    n = 200
    t0 = time.perf_counter()
    for _ in range(n):
        c.get("/graph", headers={"X-API-Key": "testkey"})
    dt = time.perf_counter() - t0
    rps = n / dt
    print(f"\n  throughput: {rps:.0f} req/s over {n} requests")
    assert rps > 20, f"too slow: {rps:.0f} rps"
