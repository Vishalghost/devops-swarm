#!/usr/bin/env node
// MCP server exposing the DevOps Swarm. Any MCP client can drive the swarm
// through these tools — useful for Claude Desktop / Cursor / Claude Code.
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";

const API = process.env.SWARM_API || "http://localhost:8000";
const EXEC = process.env.EXECUTOR_URL || "http://localhost:50051";

const jfetch = async (url, init) => {
  const r = await fetch(url, init);
  const t = await r.text();
  try { return JSON.parse(t); } catch { return { raw: t }; }
};

const tools = [
  { name: "plan_deployment", description: "Plan a DAG of DevOps tasks for a goal",
    inputSchema: { type: "object", properties: { goal: { type: "string" } }, required: ["goal"] } },
  { name: "step_swarm", description: "Execute the next wave of ready tasks",
    inputSchema: { type: "object", properties: {} } },
  { name: "approve_task", description: "Approve a task awaiting approval",
    inputSchema: { type: "object", properties: { task_id: { type: "string" } }, required: ["task_id"] } },
  { name: "run_terraform", description: "Run terraform plan/apply/destroy on a module",
    inputSchema: { type: "object", properties: {
      action: { type: "string", enum: ["init", "plan", "apply", "destroy"] },
      module: { type: "string", description: "e.g. terraform/modules/aws/lambda" },
      vars: { type: "object" } }, required: ["action", "module"] } },
  { name: "deploy_lambda", description: "Deploy a Lambda function",
    inputSchema: { type: "object", properties: {
      name: { type: "string" }, source_file: { type: "string" },
      runtime: { type: "string" }, handler: { type: "string" }, env: { type: "object" }
    }, required: ["name"] } },
  { name: "deploy_ecs", description: "Deploy to ECS Fargate",
    inputSchema: { type: "object", properties: {
      name: { type: "string" }, image: { type: "string" }, subnet_ids: { type: "array", items: { type: "string" } }
    }, required: ["name", "image", "subnet_ids"] } },
  { name: "describe_aws", description: "Describe live AWS resources for a service",
    inputSchema: { type: "object", properties: {
      service: { type: "string", enum: ["ec2","rds","lambda","s3","ecs","eks","iam"] },
      region: { type: "string" }
    }, required: ["service"] } },
  { name: "invoke_bedrock", description: "Invoke a Bedrock foundation model",
    inputSchema: { type: "object", properties: {
      model: { type: "string" }, prompt: { type: "string" }
    }, required: ["prompt"] } },
  { name: "search_notes", description: "Search the shared agent notebook",
    inputSchema: { type: "object", properties: { q: { type: "string" }, agent: { type: "string" } } } },
  { name: "get_task_graph", description: "Current task DAG",
    inputSchema: { type: "object", properties: {} } },
];

const handlers = {
  plan_deployment: ({ goal }) => jfetch(`${API}/plan`, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ goal }) }),
  step_swarm: () => jfetch(`${API}/step`, { method: "POST" }),
  approve_task: ({ task_id }) => jfetch(`${API}/approve/${task_id}`, { method: "POST" }),
  run_terraform: ({ action, module, vars }) => jfetch(`${EXEC}/terraform`, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ action, module, vars: vars || {} }) }),
  deploy_lambda: (args) => jfetch(`${EXEC}/terraform`, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ action: "apply", module: "/terraform/modules/aws/lambda", vars: args }) }),
  deploy_ecs: (args) => jfetch(`${EXEC}/terraform`, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ action: "apply", module: "/terraform/modules/aws/ecs", vars: args }) }),
  describe_aws: ({ service, region }) => jfetch(`${EXEC}/describe?service=${service}&region=${region || "us-east-1"}`),
  invoke_bedrock: async ({ model, prompt }) => {
    const m = model || "anthropic.claude-3-5-sonnet-20241022-v2:0";
    return jfetch(`${EXEC}/run`, { method: "POST", headers: {"Content-Type":"application/json"},
      body: JSON.stringify({ argv: ["aws","bedrock-runtime","invoke-model","--model-id",m,"--body",
        Buffer.from(JSON.stringify({anthropic_version:"bedrock-2023-05-31",max_tokens:1024,messages:[{role:"user",content:prompt}]})).toString("base64"),
        "--cli-binary-format","raw-in-base64-out","/tmp/out.json"] }) });
  },
  search_notes: ({ q, agent }) => jfetch(`${API}/notes?q=${encodeURIComponent(q||"")}${agent?`&agent=${agent}`:""}`),
  get_task_graph: () => jfetch(`${API}/graph`),
};

const server = new Server({ name: "devops-swarm", version: "0.1.0" }, { capabilities: { tools: {} } });
server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools }));
server.setRequestHandler(CallToolRequestSchema, async (req) => {
  const fn = handlers[req.params.name];
  if (!fn) return { content: [{ type: "text", text: `unknown tool ${req.params.name}` }], isError: true };
  try {
    const result = await fn(req.params.arguments || {});
    return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
  } catch (e) {
    return { content: [{ type: "text", text: String(e) }], isError: true };
  }
});

await server.connect(new StdioServerTransport());
console.error("devops-swarm MCP server ready");
