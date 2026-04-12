# DevOps Agent Swarm

End-to-end agentic DevOps platform for AWS (Azure/GCP coming). Multi-agent swarm that takes a repo → reviewed → tested → containerized → provisioned → deployed → monitored. Cloud-neutral via Terraform.

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│  Control Plane  │────▶│   Orchestrator   │────▶│ Specialist Agents│
│  (Next.js/TS)   │     │   (Python/LLM)   │     │    (Python)      │
│  UI + Graph +   │◀────│   Task DAG       │◀────│  Reviewer, TF,   │
│  Arch Diagram + │     │   Note-taking    │     │  Docker, AWS*    │
│  Notes          │     │   Memory         │     │                  │
└─────────────────┘     └──────────────────┘     └────────┬─────────┘
                                                          │ gRPC
                                                          ▼
                                                 ┌──────────────────┐
                                                 │  Executor (Go)   │
                                                 │  terraform/aws/  │
                                                 │  docker subproc  │
                                                 └──────────────────┘
```

## Components

- **agents-py/** — Python orchestrator + specialist agents. LLM-agnostic: swap Anthropic / Groq / Bedrock via `LLM_PROVIDER` env var.
- **executor-go/** — Go daemon. Runs `terraform`, `aws`, `docker` subprocesses. gRPC API. Streams logs.
- **control-ts/** — Next.js 15 app. Three panels: **task graph** (React Flow), **architecture diagram** (live AWS resources), **notes** (agent scratchpad, searchable).
- **terraform/** — Reusable AWS modules (20 services to start).
- **proto/** — gRPC schemas shared across languages.

## Features that beat AWS DevOps Agent

1. **Multi-agent swarm** — specialists per AWS service domain, not one monolithic agent.
2. **Live task DAG** — see every agent, every decision, every tool call.
3. **Persistent notes** — agents write findings to a shared notebook; searchable, survives sessions.
4. **Live architecture diagram** — renders current AWS state as a graph, diffs against planned state.
5. **Approval gates** — `terraform apply` and prod deploys require one click.
6. **LLM-agnostic** — Groq (cheap/fast), Bedrock (in-AWS), Anthropic (best). Swap by env var.
7. **Cloud-neutral core** — Terraform modules mean Azure/GCP drop in later with no orchestrator changes.

## Quick start

```bash
cp .env.example .env         # paste creds here when ready
docker compose up            # orchestrator + executor + UI
open http://localhost:3000
```

## Env vars (later)

```
LLM_PROVIDER=groq            # groq | bedrock | anthropic
GROQ_API_KEY=
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_REGION=us-east-1
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for deep dive.
