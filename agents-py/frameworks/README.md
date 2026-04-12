# Agentic Frameworks by Cloud

Per-cloud specialist agents use the native agent framework of that cloud —
because tool coverage, IAM integration, and managed model access are best there.

| Cloud  | Framework                       | Status    | Dir                |
|--------|---------------------------------|-----------|--------------------|
| AWS    | **Strands Agents** (`strands`)  | ✅ live    | `../agents/aws_*`  |
| Azure  | **Semantic Kernel** (`semantic-kernel`) | 🟡 stub   | `azure/`           |
| GCP    | **Vertex AI Agent Builder**     | 🟡 stub   | `gcp/`             |

The planner in [../orchestrator.py](../orchestrator.py) is **LangGraph** — cloud-neutral,
dispatches to whichever specialist matches the task's `agent` field.

## Why per-cloud?

- **Strands** has first-class Bedrock, IAM-scoped tool execution, AWS-native tracing.
- **Semantic Kernel** has native Azure OpenAI, Azure AI Search, plugins for Azure SDK.
- **Vertex AI Agent Builder** has native Gemini, built-in grounding on GCS/BigQuery, deploys as a managed agent.

Mixing frameworks is fine — LangGraph doesn't care what's behind each node.
