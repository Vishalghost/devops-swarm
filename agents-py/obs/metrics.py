"""Prometheus metrics endpoint. Scrape at /metrics."""
from __future__ import annotations
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST

plans_total       = Counter("swarm_plans_total", "Plans created", ["region", "dry_run"])
steps_total       = Counter("swarm_steps_total", "Step waves run")
approvals_total   = Counter("swarm_approvals_total", "Tasks approved")
auth_failures     = Counter("swarm_auth_failures_total", "Auth failures")
alert_received    = Counter("swarm_alerts_received_total", "Alerts via /hooks/alert", ["cloud"])
runbook_executed  = Counter("swarm_runbooks_executed_total", "Runbook runs", ["id", "result"])
task_duration     = Histogram("swarm_task_duration_seconds", "Agent task duration", ["agent"])
active_tasks      = Gauge("swarm_active_tasks", "In-flight tasks")
rag_queries       = Counter("swarm_rag_queries_total", "RAG searches", ["collection"])


def scrape() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
