import os, httpx

def test_paging_redacts_secrets(monkeypatch):
    monkeypatch.setenv("PAGING_PROVIDER", "webhook")
    monkeypatch.setenv("PAGING_WEBHOOK_URL", "http://127.0.0.1:9999/fake")
    captured = {}
    class R:
        is_success = True; status_code = 200; text = "ok"
    monkeypatch.setattr(httpx, "post", lambda url, **kw: (captured.update(kw.get("json", {})) or R()))
    from integrations.paging import page
    page("warning", "leaked: AKIAIOSFODNN7EXAMPLE", details={"tok": "ghp_" + "a"*36})
    blob = str(captured)
    assert "AKIA" not in blob
    assert "ghp_" not in blob
    assert "[REDACTED]" in blob

def test_paging_noop_without_creds(monkeypatch):
    monkeypatch.setenv("PAGING_PROVIDER", "slack")
    monkeypatch.delenv("SLACK_WEBHOOK_URL", raising=False)
    from integrations.paging import page
    r = page("warning", "hi")
    assert not r["slack"]["ok"]
