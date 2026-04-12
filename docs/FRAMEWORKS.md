# Agentic Framework Stack

## Decision summary

| Layer               | Framework                  | Why |
|---------------------|---------------------------|-----|
| Orchestrator / DAG  | **LangGraph**             | Stateful graph, checkpoints, human-in-loop gates, cloud-neutral |
| AWS specialists     | **AWS Strands Agents**    | Bedrock-first, AWS-native, clean `@tool` decorator |
| Azure specialists   | **Semantic Kernel** (stub)| Native Azure OpenAI + Azure SDK plugins |
| GCP specialists     | **Vertex AI Agent Builder** (stub) | Native Gemini + grounding on GCS/BigQuery |
| MCP exposure        | `@modelcontextprotocol/sdk` | Lets Claude Desktop / Code / Cursor drive the swarm |

## Provider switch (LLM backend for Strands)

`LLM_PROVIDER` env var controls which model backs every Strands specialist:

- `groq` (default) → LiteLLM adapter → Groq `llama-3.3-70b-versatile`
- `bedrock` → Bedrock Claude 3.5 Sonnet
- `anthropic` → Anthropic API directly

See [../agents-py/llm.py](../agents-py/llm.py).

## What runs where

- **LangGraph** lives in [../agents-py/orchestrator.py](../agents-py/orchestrator.py). Every user goal enters `plan` → `dispatch` loop. Approval gates pause via `awaiting_approval` status.
- **Strands Agent** is the base class for all AWS specialists ([agents/base.py](../agents-py/agents/base.py)).
- **Azure / GCP stubs** in [frameworks/azure](../agents-py/frameworks/azure/) and [frameworks/gcp](../agents-py/frameworks/gcp/). Not wired into REGISTRY yet — intentional.

## Wiring a new framework (when you're ready)

1. Implement `run(task) → {"agent": name, "result": text}` in the stub's `base.py`.
2. Add per-service specialists (mirror the AWS split: compute / storage / network / data / security / serverless / ai / observability).
3. Register them in [../agents-py/agents/\_\_init\_\_.py](../agents-py/agents/__init__.py) REGISTRY.
4. LangGraph planner already routes by `agent` string — no planner changes needed.
