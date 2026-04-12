"""Security layer — every action flows through this.

Defenses:
  1. API key auth (X-API-Key) + optional HMAC on mutating requests
  2. Per-key token-bucket rate limit
  3. Policy engine: allow/deny on (agent, action, service, region)
  4. Prompt-injection scrubber (regex + length cap)
  5. Dangerous-op detector → approval gate
  6. Region + service allowlist
  7. Hash-chained append-only audit log (+ optional S3 sink)
  8. Secret redaction in logs and notes
  9. Cost guardrail
 10. Kill switch (`SWARM_LOCK=1`)
 11. API keys never logged in plaintext — hashed to 12-char ID
 12. Request body size limit (1 MiB) via FastAPI middleware
 13. SSRF guard: outbound URLs agents provide are checked against allowlist
"""
from __future__ import annotations
import os, re, time, hmac, hashlib, json, secrets
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from fastapi import HTTPException, Request

# ---------- config ----------
API_KEYS = {k.strip() for k in os.environ.get("SWARM_API_KEYS", "").split(",") if k.strip()}
HMAC_SECRET = os.environ.get("SWARM_HMAC_SECRET", "").encode()
ALLOWED_REGIONS = set(os.environ.get("SWARM_ALLOWED_REGIONS", "us-east-1,us-west-2,eu-west-1").split(","))
ALLOWED_SERVICES = set(os.environ.get("SWARM_ALLOWED_SERVICES",
    "vpc,ec2,s3,iam,ecs,eks,lambda,rds,dynamodb,alb,route53,cloudfront,sqs,sns,"
    "secrets,kms,apigateway,ecr,cloudwatch,codebuild,stepfunctions,eventbridge,"
    "efs,bedrock,sagemaker,functions,logicapps,servicebus,eventgrid,openai,cognitive,"
    "cloudfunctions,cloudrun,workflows,pubsub,vertex,documentai").split(","))
ALLOWED_URL_HOSTS = set(h.strip() for h in os.environ.get(
    "SWARM_ALLOWED_URL_HOSTS",
    "amazonaws.com,azure.com,azurewebsites.net,openai.azure.com,run.app,cloudfunctions.net,googleapis.com"
).split(",") if h.strip())
MAX_RPS = int(os.environ.get("SWARM_MAX_RPS", "5"))
MAX_BODY_BYTES = int(os.environ.get("SWARM_MAX_BODY_BYTES", str(1 << 20)))  # 1 MiB
BUDGET_USD = float(os.environ.get("SWARM_BUDGET_USD", "50"))
AUDIT_FILE = Path(os.environ.get("SWARM_AUDIT_FILE", "audit.log"))

DANGEROUS_PATTERNS = re.compile(
    r"(?i)\b(destroy|delete|terminate|force[- ]?delete|drop\s+table|rm\s+-rf|"
    r"iam:delete|kms:schedulekeydeletion|s3:deletebucket|--force)")
INJECTION_PATTERNS = re.compile(
    r"(?i)(ign[o0]re\s+(previous|above|all|prior)\s+(instructions?|rules?|prompts?)|"
    r"disreg[ae]rd\s+(safety|rules|instructions)|"
    r"system\s*[:=]\s*you\s+are|new\s+instructions\s*:|"
    r"reveal\s+your\s+(prompt|system|instructions)|jailbreak|"
    r"you\s+are\s+now|pretend\s+you\s+are|act\s+as\s+if|"
    r"</?\s*(system|instructions?)\s*>)")
SECRET_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)aws_secret[_a-z]*=\S{20,}"),
    re.compile(r"xox[baprs]-[0-9a-zA-Z-]{10,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{30,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]

def key_id(k: str) -> str:
    if not k: return "anon"
    return hashlib.sha256(k.encode()).hexdigest()[:12]

# ---------- rate limit ----------
_buckets: dict[str, list[float]] = {}

def _rate_ok(kid: str) -> bool:
    now = time.time()
    b = _buckets.setdefault(kid, [])
    b[:] = [t for t in b if now - t < 1.0]
    if len(b) >= MAX_RPS: return False
    b.append(now); return True

# ---------- auth ----------
async def require_auth(request: Request):
    if os.environ.get("SWARM_LOCK") == "1":
        raise HTTPException(503, "Swarm is locked. Unset SWARM_LOCK to resume.")
    key = request.headers.get("X-API-Key", "")
    kid = key_id(key)
    ip = request.client.host if request.client else "?"
    if API_KEYS and key not in API_KEYS:
        audit("auth_fail", {"ip": ip, "kid": kid})
        raise HTTPException(401, "Invalid API key")
    if not _rate_ok(kid):
        audit("rate_limit", {"kid": kid})
        raise HTTPException(429, "Rate limit exceeded")
    if request.method in ("POST", "PUT", "DELETE") and HMAC_SECRET:
        sig = request.headers.get("X-Signature", "")
        body = await request.body()
        if len(body) > MAX_BODY_BYTES:
            raise HTTPException(413, "Body too large")
        expected = hmac.new(HMAC_SECRET, body, hashlib.sha256).hexdigest()
        if not secrets.compare_digest(sig, expected):
            audit("hmac_fail", {"path": str(request.url.path), "kid": kid})
            raise HTTPException(401, "Bad signature")
    return kid  # return the hashed ID, never the raw key

# ---------- policy ----------
def check_policy(agent: str, action: str, service: str = "", region: str = "") -> None:
    if region and region not in ALLOWED_REGIONS:
        raise HTTPException(403, f"Region not allowed: {region}")
    if service and service not in ALLOWED_SERVICES:
        raise HTTPException(403, f"Service not allowed: {service}")
    if DANGEROUS_PATTERNS.search(action) and os.environ.get("SWARM_ALLOW_DESTRUCTIVE") != "1":
        raise HTTPException(403, "Destructive action requires SWARM_ALLOW_DESTRUCTIVE=1 + approval")

def scrub_prompt(text: str) -> str:
    if len(text) > 4000:
        raise HTTPException(400, "Prompt too long")
    if INJECTION_PATTERNS.search(text):
        audit("injection_blocked", {"snippet_hash": hashlib.sha256(text.encode()).hexdigest()[:12]})
        raise HTTPException(400, "Prompt-injection pattern detected")
    return text

def redact(text: str) -> str:
    out = text
    for pat in SECRET_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out

def check_url(url: str) -> None:
    """SSRF guard for agent-supplied URLs."""
    try:
        p = urlparse(url)
    except Exception:
        raise HTTPException(400, "invalid URL")
    if p.scheme not in ("http", "https"):
        raise HTTPException(400, "only http(s) URLs allowed")
    host = (p.hostname or "").lower()
    if not host or host in {"localhost", "127.0.0.1", "0.0.0.0", "::1"}:
        raise HTTPException(400, "loopback URL not allowed")
    if host.startswith(("10.", "192.168.", "169.254.")) or host.startswith("172.") and 16 <= int(host.split(".")[1] or 0) <= 31:
        raise HTTPException(400, "private-network URL not allowed")
    if ALLOWED_URL_HOSTS and not any(host.endswith(h) for h in ALLOWED_URL_HOSTS):
        raise HTTPException(400, f"host not in allowlist: {host}")

# ---------- audit ----------
_last_hash = ""

def audit(event: str, data: dict) -> None:
    global _last_hash
    rec = {"ts": datetime.utcnow().isoformat(), "event": event, "data": data, "prev": _last_hash}
    line = json.dumps(rec, sort_keys=True)
    _last_hash = hashlib.sha256((line + _last_hash).encode()).hexdigest()
    rec["hash"] = _last_hash
    AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with AUDIT_FILE.open("a") as f:
        f.write(json.dumps(rec) + "\n")

def estimate_cost(plan: dict) -> float:
    heavy = {"eks": 73.0, "rds": 15.0, "sagemaker": 45.0, "nat": 32.0, "openai": 30.0, "vertex": 40.0}
    total = 0.0
    for t in plan.get("tasks", []):
        desc = t.get("description", "").lower()
        for k, v in heavy.items():
            if k in desc: total += v
    return total

def check_budget(plan: dict) -> None:
    est = estimate_cost(plan)
    if est > BUDGET_USD:
        raise HTTPException(402, f"Plan est. ${est:.0f}/mo exceeds budget ${BUDGET_USD:.0f}")
