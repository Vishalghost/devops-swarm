"""FastAPI control-plane API. All endpoints guarded by session cookie or API key."""
from fastapi import FastAPI, WebSocket, Depends, Request, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from orchestrator import Orchestrator
from notes import notebook
from security import (check_policy, scrub_prompt, redact, audit,
                      check_budget, MAX_BODY_BYTES, key_id, API_KEYS)
from auth import LoginReq, issue_cookie, clear_cookie, require_session_or_key
import json, os

app = FastAPI(title="DevOps Swarm API")

# Pure-ASGI body-size guard (avoids BaseHTTPMiddleware's body-buffering bugs).
class BodyLimitASGI:
    def __init__(self, app): self.app = app
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            for k, v in scope.get("headers", []):
                if k == b"content-length":
                    try:
                        if int(v) > MAX_BODY_BYTES:
                            await send({"type": "http.response.start", "status": 413,
                                        "headers": [(b"content-type", b"text/plain")]})
                            await send({"type": "http.response.body", "body": b"body too large"})
                            return
                    except ValueError:
                        pass
        await self.app(scope, receive, send)

app.add_middleware(BodyLimitASGI)

origins = [o.strip() for o in os.environ.get("SWARM_CORS", "http://localhost:3000").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,  # cookie-based auth requires this
    allow_methods=["GET", "POST"],
    allow_headers=["X-API-Key", "X-Signature", "Content-Type"],
    max_age=600,
)

orch = Orchestrator()

# Background services — no-ops unless their env vars are configured.
from audit_sink import start as _start_audit_sink
from agents.drift_detector import start as _start_drift
_start_audit_sink()
_start_drift()

class Goal(BaseModel):
    goal: str = Field(..., max_length=4000)
    region: str = Field("us-east-1", max_length=32)
    services: list[str] = Field(default_factory=list, max_length=30)
    dry_run: bool = True

# ---------- session auth ----------
@app.post("/auth/login")
def login(req: LoginReq, response: Response):
    if not API_KEYS or req.api_key not in API_KEYS:
        audit("login_fail", {})
        raise HTTPException(401, "Invalid API key")
    kid = key_id(req.api_key)
    issue_cookie(response, kid)
    audit("login", {"kid": kid})
    return {"ok": True, "kid": kid}

@app.post("/auth/logout")
def logout(response: Response):
    clear_cookie(response)
    return {"ok": True}

@app.get("/auth/whoami")
def whoami(kid: str = Depends(require_session_or_key)):
    return {"kid": kid}

# ---------- core API ----------
@app.post("/plan")
def plan(g: Goal, kid: str = Depends(require_session_or_key)):
    check_policy("orchestrator", "plan", region=g.region)
    for s in g.services:
        check_policy("orchestrator", "plan", service=s, region=g.region)
    scrub_prompt(g.goal)
    result = orch.plan(redact(g.goal))
    check_budget(result)
    audit("plan", {"kid": kid, "goal_hash": hash(g.goal) & 0xffff, "region": g.region,
                   "services": g.services, "dry_run": g.dry_run})
    return result

@app.post("/step")
def step(kid: str = Depends(require_session_or_key)):
    audit("step", {"kid": kid})
    return {"results": orch.step(), "graph": orch.graph.to_json()}

@app.post("/approve/{task_id}")
def approve(task_id: str, kid: str = Depends(require_session_or_key)):
    orch.approve(task_id)
    audit("approve", {"kid": kid, "task": task_id})
    return {"ok": True}

@app.get("/graph")
def graph(kid: str = Depends(require_session_or_key)):
    return orch.graph.to_json()

@app.get("/notes")
def notes(q: str = "", agent: str | None = None, kid: str = Depends(require_session_or_key)):
    return notebook.search(q, agent)

@app.get("/architecture")
def architecture(kid: str = Depends(require_session_or_key)):
    from tools.executor_client import describe
    return {svc: describe(svc) for svc in ["ec2", "s3", "rds", "lambda", "ecs"]}

@app.get("/audit")
def audit_log(kid: str = Depends(require_session_or_key), limit: int = 200):
    p = __import__("pathlib").Path(os.environ.get("SWARM_AUDIT_FILE", "audit.log"))
    if not p.exists(): return []
    return [json.loads(l) for l in p.read_text().splitlines()[-limit:]]

@app.get("/health")
def health(): return {"ok": True}

@app.get("/metrics")
def metrics():
    from obs.metrics import scrape
    from fastapi import Response as R
    body, ct = scrape()
    return R(content=body, media_type=ct)

# ---------- Alert webhook intake ----------
@app.post("/hooks/alert")
def alert_hook(payload: dict, kid: str = Depends(require_session_or_key)):
    """Receives alerts from PagerDuty, Opsgenie, Prometheus Alertmanager, CloudWatch SNS.
    Normalizes to (signal, cloud, resource, service, context) → runbook match."""
    from runbooks import schema, runner
    sig = str(payload.get("alert_name") or payload.get("summary") or payload.get("description") or "")
    cloud = payload.get("cloud", "aws")
    resource = payload.get("resource", "")
    service = payload.get("service", "")
    ctx = payload.get("context", {})
    matches = schema.match(sig, cloud=cloud, resource=resource, service=service)
    audit("alert_received", {"kid": kid, "signal": sig[:120], "matches": [m.id for m in matches]})
    results = [runner.run(m, context=ctx, dry_run=not m.remediate.auto) for m in matches]
    return {"matched_runbooks": [m.id for m in matches], "results": results}

@app.get("/runbooks")
def list_runbooks(kid: str = Depends(require_session_or_key)):
    from runbooks import schema
    return [{"id": r.id, "title": r.title, "severity": r.severity,
             "cloud": r.match.cloud, "signals": r.match.signals}
            for r in schema.load_all()]
