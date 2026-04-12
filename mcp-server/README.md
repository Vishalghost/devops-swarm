# DevOps Swarm MCP Server

Exposes the swarm's tools over the [Model Context Protocol](https://modelcontextprotocol.io) so any MCP-compatible client (Claude Desktop, Claude Code, Cursor, etc.) can drive it.

## Tools exposed

- `plan_deployment` — orchestrator plans a DAG for a goal
- `run_terraform` — plan/apply/destroy any module
- `deploy_lambda` / `deploy_ecs` / `deploy_eks`
- `describe_aws` — live inventory for a service
- `invoke_bedrock` — call a Bedrock foundation model
- `invoke_sagemaker` — hit a SageMaker endpoint
- `search_notes` — query the shared agent notebook
- `get_task_graph` — current DAG snapshot

## Run

```bash
cd mcp-server && npm install
node server.js             # stdio transport (Claude Desktop)
node server.js --http 3333 # http transport
```

## Claude Desktop config

```json
{ "mcpServers": { "devops-swarm": { "command": "node", "args": ["/abs/path/mcp-server/server.js"] } } }
```
