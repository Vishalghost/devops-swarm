# Security

This system can provision and destroy real cloud infrastructure. Treat it accordingly.

## Defense layers

| # | Control | Where |
|---|---------|-------|
| 1 | API key auth on every endpoint | [agents-py/security.py](../agents-py/security.py) `require_auth` |
| 2 | HMAC-SHA256 signature on mutating requests | same |
| 3 | Per-key rate limit (token bucket) | same |
| 4 | Region allowlist | `SWARM_ALLOWED_REGIONS` |
| 5 | Service allowlist | `SWARM_ALLOWED_SERVICES` |
| 6 | Prompt-injection scrubber | `scrub_prompt()` |
| 7 | Destructive-op detector (destroy/delete/force) → approval gate | `check_policy()` |
| 8 | Secret redaction in logs + notes (AWS keys, GitHub, OpenAI, PEM, Slack) | `redact()` |
| 9 | Hash-chained append-only audit log | `audit()` → `audit.log` |
| 10 | Budget cap (rejects plans over `SWARM_BUDGET_USD`) | `check_budget()` |
| 11 | Global kill switch: `SWARM_LOCK=1` halts writes | top of `require_auth` |
| 12 | UI-level API key gate (localStorage) | [ApiKeyGate.tsx](../control-ts/components/ApiKeyGate.tsx) |
| 13 | Human approval required for every `terraform apply` / prod deploy | orchestrator `awaiting_approval` state |
| 14 | Dry-run default in the wizard | [Wizard.tsx](../control-ts/components/Wizard.tsx) |
| 15 | IAM scope — provide the swarm a least-privilege role, not your admin key | operator responsibility |

## Required env vars for production

```
SWARM_API_KEYS=key1,key2              # any number, comma-separated
SWARM_HMAC_SECRET=<32+ random bytes>  # shared with clients that mutate
SWARM_ALLOWED_REGIONS=us-east-1
SWARM_ALLOWED_SERVICES=vpc,ec2,s3,iam,lambda,rds
SWARM_BUDGET_USD=50
SWARM_MAX_RPS=5
SWARM_CORS=https://your-ui.example
SWARM_AUDIT_FILE=/var/log/swarm/audit.log
SWARM_ALLOW_DESTRUCTIVE=0             # flip to 1 only when intentionally destroying
```

## AWS IAM: minimum-privilege policy for the swarm

Do NOT give it `AdministratorAccess`. Create a dedicated role with only the service+action pairs you've allowlisted. Template in [../terraform/modules/aws/iam/main.tf](../terraform/modules/aws/iam/main.tf).

## Audit log integrity

Every event appends a record with `prev` = previous hash and a new hash over `(record || prev)`. Any tamper breaks the chain. Ship `audit.log` to S3/CloudWatch with object-lock for forensic-grade storage.

## Threat model (what this protects against)

- Stolen API key → rate-limited, region/service-scoped, HMAC-gated for writes.
- Prompt injection in user goal → regex scrubber + planner can't call destroy ops without explicit approval env flag.
- Runaway costs → budget cap + per-request rate limit.
- Insider misuse → immutable audit trail + kill switch.
- Secret leakage into notes/logs → redaction before persistence.

## What this does NOT protect against

- Compromised AWS credentials on the host → use IAM roles, not long-lived keys.
- Malicious Terraform modules → review module source; pin versions.
- LLM hallucinated resource names → approval gates catch these at `terraform plan` review.
