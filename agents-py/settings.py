"""Settings: read-only exposure of non-secret env values for the UI Settings page.

Never expose raw keys; show hashes/presence only."""
from __future__ import annotations
import os

VISIBLE = [
    "LLM_PROVIDER", "AWS_REGION", "SWARM_ALLOWED_REGIONS", "SWARM_ALLOWED_SERVICES",
    "SWARM_BUDGET_USD", "SWARM_MAX_RPS", "PAGING_PROVIDER", "SWARM_DRIFT_MODULES",
    "SWARM_DRIFT_INTERVAL", "RAG_STORE", "EMBED_PROVIDER", "EXECUTOR_URL", "VAULT_DIR",
]
SECRETS = [
    "SWARM_API_KEYS", "SWARM_SESSION_SECRET", "SWARM_HMAC_SECRET", "EXECUTOR_TOKEN",
    "GROQ_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY",
    "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY",
    "SLACK_WEBHOOK_URL", "PAGERDUTY_ROUTING_KEY", "OPSGENIE_API_KEY",
]


def public() -> dict:
    return {
        "visible": {k: os.environ.get(k, "") for k in VISIBLE},
        "secret_status": {k: bool(os.environ.get(k)) for k in SECRETS},
    }
