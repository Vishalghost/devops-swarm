const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Always include credentials so the httpOnly session cookie rides along.
const opts = (init: RequestInit = {}): RequestInit => ({
  credentials: "include",
  headers: { "Content-Type": "application/json", ...(init.headers || {}) },
  ...init,
});

export async function login(apiKey: string) {
  const r = await fetch(`${BASE}/auth/login`, opts({ method: "POST", body: JSON.stringify({ api_key: apiKey }) }));
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
export async function logout() {
  await fetch(`${BASE}/auth/logout`, opts({ method: "POST" }));
}
export async function whoami() {
  const r = await fetch(`${BASE}/auth/whoami`, opts());
  return r.ok ? r.json() : null;
}

export async function plan(payload: { goal: string; region: string; services: string[]; dry_run: boolean }) {
  const r = await fetch(`${BASE}/plan`, opts({ method: "POST", body: JSON.stringify(payload) }));
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
export async function step() {
  const r = await fetch(`${BASE}/step`, opts({ method: "POST" }));
  return r.json();
}
export async function approve(id: string) {
  await fetch(`${BASE}/approve/${id}`, opts({ method: "POST" }));
}
export async function getGraph() {
  const r = await fetch(`${BASE}/graph`, opts());
  return r.ok ? r.json() : { nodes: [], edges: [] };
}
export async function getNotes(q = "") {
  const r = await fetch(`${BASE}/notes?q=${encodeURIComponent(q)}`, opts());
  return r.ok ? r.json() : [];
}
export async function getAudit() {
  const r = await fetch(`${BASE}/audit`, opts());
  return r.ok ? r.json() : [];
}

export const AWS_REGIONS = [
  "us-east-1","us-east-2","us-west-1","us-west-2",
  "eu-west-1","eu-west-2","eu-central-1",
  "ap-south-1","ap-southeast-1","ap-southeast-2","ap-northeast-1",
];

export const AWS_SERVICES = [
  { id: "vpc", label: "VPC", category: "network" },
  { id: "ec2", label: "EC2", category: "compute" },
  { id: "ecs", label: "ECS Fargate", category: "compute" },
  { id: "eks", label: "EKS", category: "compute" },
  { id: "lambda", label: "Lambda", category: "serverless" },
  { id: "apigateway", label: "API Gateway", category: "serverless" },
  { id: "stepfunctions", label: "Step Functions", category: "serverless" },
  { id: "eventbridge", label: "EventBridge", category: "serverless" },
  { id: "sqs", label: "SQS", category: "serverless" },
  { id: "sns", label: "SNS", category: "serverless" },
  { id: "s3", label: "S3", category: "storage" },
  { id: "efs", label: "EFS", category: "storage" },
  { id: "rds", label: "RDS", category: "data" },
  { id: "dynamodb", label: "DynamoDB", category: "data" },
  { id: "alb", label: "ALB", category: "network" },
  { id: "route53", label: "Route53", category: "network" },
  { id: "cloudfront", label: "CloudFront", category: "network" },
  { id: "ecr", label: "ECR", category: "compute" },
  { id: "iam", label: "IAM", category: "security" },
  { id: "kms", label: "KMS", category: "security" },
  { id: "secrets", label: "Secrets Manager", category: "security" },
  { id: "cloudwatch", label: "CloudWatch", category: "observability" },
  { id: "codebuild", label: "CodeBuild", category: "compute" },
  { id: "bedrock", label: "Bedrock", category: "ai" },
  { id: "sagemaker", label: "SageMaker", category: "ai" },
];
