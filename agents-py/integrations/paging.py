"""Unified paging client — PagerDuty, Opsgenie, Slack, generic webhook.

Set PAGING_PROVIDER to pick; multiple can be enabled by comma.
ENV:
  PAGERDUTY_ROUTING_KEY     PagerDuty Events v2
  OPSGENIE_API_KEY          Opsgenie
  SLACK_WEBHOOK_URL         Slack incoming webhook
  PAGING_WEBHOOK_URL        generic webhook
"""
from __future__ import annotations
import os, json, httpx
from datetime import datetime

Severity = str  # "critical" | "error" | "warning" | "info"


def _pagerduty(severity: Severity, summary: str, source: str, details: dict) -> dict:
    key = os.environ.get("PAGERDUTY_ROUTING_KEY")
    if not key: return {"ok": False, "reason": "PAGERDUTY_ROUTING_KEY unset"}
    r = httpx.post("https://events.pagerduty.com/v2/enqueue", timeout=15, json={
        "routing_key": key, "event_action": "trigger",
        "payload": {"summary": summary, "source": source, "severity": severity, "custom_details": details},
    })
    return {"ok": r.is_success, "id": r.json().get("dedup_key"), "status": r.status_code}


def _opsgenie(severity: Severity, summary: str, source: str, details: dict) -> dict:
    key = os.environ.get("OPSGENIE_API_KEY")
    if not key: return {"ok": False, "reason": "OPSGENIE_API_KEY unset"}
    pri = {"critical": "P1", "error": "P2", "warning": "P3", "info": "P5"}.get(severity, "P3")
    r = httpx.post("https://api.opsgenie.com/v2/alerts", timeout=15,
                   headers={"Authorization": f"GenieKey {key}"},
                   json={"message": summary, "source": source, "priority": pri, "details": details})
    return {"ok": r.is_success, "status": r.status_code, "body": r.text[:300]}


def _slack(severity: Severity, summary: str, source: str, details: dict) -> dict:
    url = os.environ.get("SLACK_WEBHOOK_URL")
    if not url: return {"ok": False, "reason": "SLACK_WEBHOOK_URL unset"}
    emoji = {"critical": "🚨", "error": "❗", "warning": "⚠️", "info": "ℹ️"}.get(severity, "")
    body = {"text": f"{emoji} *{severity.upper()}* · `{source}`\n{summary}\n```{json.dumps(details)[:800]}```"}
    r = httpx.post(url, timeout=10, json=body)
    return {"ok": r.is_success, "status": r.status_code}


def _webhook(severity: Severity, summary: str, source: str, details: dict) -> dict:
    url = os.environ.get("PAGING_WEBHOOK_URL")
    if not url: return {"ok": False, "reason": "PAGING_WEBHOOK_URL unset"}
    r = httpx.post(url, timeout=10, json={
        "severity": severity, "summary": summary, "source": source,
        "details": details, "ts": datetime.utcnow().isoformat(),
    })
    return {"ok": r.is_success, "status": r.status_code}


PROVIDERS = {"pagerduty": _pagerduty, "opsgenie": _opsgenie, "slack": _slack, "webhook": _webhook}


def page(severity: str, summary: str, source: str = "devops-swarm", details: dict | None = None) -> dict:
    details = details or {}
    # Redact any secrets agents may have put in summary/details before shipping externally.
    try:
        from security import redact
        summary = redact(summary)
        details = {k: redact(str(v)) for k, v in details.items()}
    except Exception:
        pass
    enabled = [p.strip() for p in os.environ.get("PAGING_PROVIDER", "slack").split(",") if p.strip()]
    out = {}
    for name in enabled:
        fn = PROVIDERS.get(name)
        if fn:
            out[name] = fn(severity, summary, source, details)
    return out
