# Architecture

## Data flow

1. **User** types a goal in the UI (e.g. "Deploy Node app with RDS").
2. **Orchestrator** (Python) sends goal to the planner LLM → receives a task DAG.
3. Each task is assigned to a **specialist agent** (reviewer, terraform, aws_compute, etc.).
4. Specialists call tools via the **Go executor** (`terraform`, `aws`, `docker`).
5. Results + notes stream back to the UI via the `/ws` websocket.
6. Destructive tasks (`terraform apply`, prod deploy) pause as `awaiting_approval` until the user clicks approve.

## Why three languages

- **Python** for LLM orchestration — richest SDKs, fastest to iterate on prompts/tools.
- **Go** for the executor — single static binary, great AWS SDK v2, proper subprocess/stream handling, no GIL.
- **TypeScript/Next.js** for the UI — React Flow for graphs, SSR, WebSocket streaming.

## LLM provider swap

Set `LLM_PROVIDER=groq|bedrock|anthropic`. [agents-py/llm.py](../agents-py/llm.py) hides the differences. Default is **groq** (free tier covers dev).

## Adding a new AWS service

1. Add Terraform module under [terraform/modules/aws/<service>/](../terraform/modules/aws/).
2. If it's a new domain, add a new specialist agent under [agents-py/agents/](../agents-py/agents/). Otherwise, extend the matching existing one (compute, storage, network, data, security).
3. Register in [agents-py/agents/__init__.py](../agents-py/agents/__init__.py).

## Notes + graph persistence

- Notes → SQLite (`notes.db`), searchable via `/notes?q=`.
- Graph → in-memory `networkx`, snapshot via `/graph`. Swap to Postgres when multi-user.

## Roadmap

- [ ] Replace HTTP executor with gRPC (proto already in [proto/](../proto/))
- [ ] Terraform modules for remaining 16 services
- [ ] Azure + GCP specialist agents (same pattern, different TF modules)
- [ ] GitHub App integration for PR-triggered reviews
- [ ] Cost estimation agent (Infracost integration)
- [ ] Drift detection agent (periodic `terraform plan`)
