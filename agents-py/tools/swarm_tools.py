"""Strands @tool-decorated functions. Shared by every specialist agent."""
from strands import tool
from tools.executor_client import run_shell, terraform as _tf, aws_cli, docker as _docker, describe as _describe
from tools.obsidian import archive_to_obsidian  # re-exported as a @tool
import json, base64

# ---------- filesystem / repo ----------
@tool
def list_files(path: str) -> dict:
    """List files tracked in a git repo directory."""
    return run_shell(["git", "ls-files"], cwd=path)

@tool
def read_file(path: str) -> dict:
    """Read up to 8KB of a text file."""
    try:
        return {"content": open(path).read()[:8000]}
    except Exception as e:
        return {"error": str(e)}

# ---------- terraform ----------
@tool
def tf_plan(module: str, vars: dict | None = None) -> dict:
    """Run terraform init + plan on a module path."""
    _tf("init", module)
    return _tf("plan", module, vars or {})

@tool
def tf_apply(module: str, vars: dict | None = None) -> dict:
    """Run terraform apply on a module. Requires prior approval in the task DAG."""
    return _tf("apply", module, vars or {})

@tool
def tf_destroy(module: str, vars: dict | None = None) -> dict:
    """Destroy all resources in a module. Destructive — requires approval."""
    return _tf("destroy", module, vars or {})

# ---------- docker ----------
@tool
def docker_build(context: str, tag: str) -> dict:
    """Build a Docker image from a context directory."""
    return _docker(["build", "-t", tag, context])

@tool
def docker_push(tag: str) -> dict:
    """Push a Docker image to its registry."""
    return _docker(["push", tag])

# ---------- aws generic ----------
@tool
def aws(args: list[str]) -> dict:
    """Run an arbitrary aws CLI command (args only, no 'aws' prefix)."""
    return aws_cli(args)

@tool
def describe_service(service: str, region: str = "us-east-1") -> dict:
    """Describe live resources for an AWS service (ec2, rds, lambda, s3, ecs, eks, iam)."""
    return _describe(service, region)

# ---------- module deploy (per-service) ----------
def _deploy(service: str, vars: dict | None = None) -> dict:
    path = f"/terraform/modules/aws/{service}"
    _tf("init", path)
    return _tf("apply", path, vars or {})

@tool
def deploy_vpc(vars: dict | None = None) -> dict: return _deploy("vpc", vars)
@tool
def deploy_ec2(vars: dict | None = None) -> dict: return _deploy("ec2", vars)
@tool
def deploy_ecs(vars: dict | None = None) -> dict: return _deploy("ecs", vars)
@tool
def deploy_eks(vars: dict | None = None) -> dict: return _deploy("eks", vars)
@tool
def deploy_lambda(vars: dict | None = None) -> dict: return _deploy("lambda", vars)
@tool
def deploy_s3(vars: dict | None = None) -> dict: return _deploy("s3", vars)
@tool
def deploy_efs(vars: dict | None = None) -> dict: return _deploy("efs", vars)
@tool
def deploy_rds(vars: dict | None = None) -> dict: return _deploy("rds", vars)
@tool
def deploy_dynamodb(vars: dict | None = None) -> dict: return _deploy("dynamodb", vars)
@tool
def deploy_alb(vars: dict | None = None) -> dict: return _deploy("alb", vars)
@tool
def deploy_route53(vars: dict | None = None) -> dict: return _deploy("route53", vars)
@tool
def deploy_cloudfront(vars: dict | None = None) -> dict: return _deploy("cloudfront", vars)
@tool
def deploy_sqs(vars: dict | None = None) -> dict: return _deploy("sqs", vars)
@tool
def deploy_sns(vars: dict | None = None) -> dict: return _deploy("sns", vars)
@tool
def deploy_apigateway(vars: dict | None = None) -> dict: return _deploy("apigateway", vars)
@tool
def deploy_stepfunctions(vars: dict | None = None) -> dict: return _deploy("stepfunctions", vars)
@tool
def deploy_eventbridge(vars: dict | None = None) -> dict: return _deploy("eventbridge", vars)
@tool
def deploy_ecr(vars: dict | None = None) -> dict: return _deploy("ecr", vars)
@tool
def deploy_iam(vars: dict | None = None) -> dict: return _deploy("iam", vars)
@tool
def deploy_kms(vars: dict | None = None) -> dict: return _deploy("kms", vars)
@tool
def deploy_secrets(vars: dict | None = None) -> dict: return _deploy("secrets", vars)
@tool
def deploy_cloudwatch(vars: dict | None = None) -> dict: return _deploy("cloudwatch", vars)
@tool
def deploy_codebuild(vars: dict | None = None) -> dict: return _deploy("codebuild", vars)
@tool
def deploy_bedrock(vars: dict | None = None) -> dict: return _deploy("bedrock", vars)
@tool
def deploy_sagemaker(vars: dict | None = None) -> dict: return _deploy("sagemaker", vars)

# ---------- AI invocations ----------
@tool
def invoke_bedrock(prompt: str, model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0") -> dict:
    """Invoke a Bedrock foundation model with a prompt."""
    body = json.dumps({"anthropic_version": "bedrock-2023-05-31", "max_tokens": 1024,
                       "messages": [{"role": "user", "content": prompt}]})
    return aws_cli(["bedrock-runtime", "invoke-model", "--model-id", model_id,
                    "--body", base64.b64encode(body.encode()).decode(),
                    "--cli-binary-format", "raw-in-base64-out", "/tmp/br.json"])

@tool
def invoke_sagemaker(endpoint: str, body: str) -> dict:
    """Invoke a SageMaker endpoint."""
    return aws_cli(["sagemaker-runtime", "invoke-endpoint", "--endpoint-name", endpoint,
                    "--body", body, "--content-type", "application/json", "/tmp/sm.json"])

@tool
def comprehend_sentiment(text: str) -> dict:
    """Detect sentiment of text using AWS Comprehend."""
    return aws_cli(["comprehend", "detect-sentiment", "--language-code", "en", "--text", text])

@tool
def invoke_lambda(name: str, payload: str = "{}") -> dict:
    """Synchronously invoke a Lambda function."""
    return aws_cli(["lambda", "invoke", "--function-name", name,
                    "--payload", payload, "/tmp/out.json"])

# ---------- observability ----------
@tool
def tail_logs(log_group: str, since: str = "10m") -> dict:
    """Tail CloudWatch logs for a log group."""
    return aws_cli(["logs", "tail", log_group, "--since", since])

# ---------- AWS deep observability ----------
@tool
def cloudwatch_insights(log_group: str, query: str, hours: int = 1) -> dict:
    """Run a CloudWatch Logs Insights query. `query` is the Insights DSL."""
    import time, json as _json
    end = int(time.time()); start = end - hours * 3600
    r = aws_cli(["logs", "start-query", "--log-group-name", log_group,
                 "--start-time", str(start), "--end-time", str(end), "--query-string", query])
    try:
        qid = _json.loads(r.get("stdout", "{}")).get("queryId")
    except Exception:
        return r
    if not qid: return r
    for _ in range(20):
        time.sleep(1)
        res = aws_cli(["logs", "get-query-results", "--query-id", qid])
        try:
            data = _json.loads(res.get("stdout", "{}"))
            if data.get("status") == "Complete":
                return data
        except Exception:
            pass
    return {"error": "query timeout", "qid": qid}

@tool
def xray_traces(service: str, hours: int = 1) -> dict:
    """List recent X-Ray trace summaries for a service."""
    import time
    end = int(time.time()); start = end - hours * 3600
    return aws_cli(["xray", "get-trace-summaries",
                    "--start-time", str(start), "--end-time", str(end),
                    "--filter-expression", f'service("{service}")'])

@tool
def cloudtrail_search(event_name: str, hours: int = 6) -> dict:
    """Search CloudTrail events by EventName (e.g. 'DeleteBucket', 'TerminateInstances')."""
    from datetime import datetime, timedelta
    start = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
    return aws_cli(["cloudtrail", "lookup-events",
                    "--lookup-attributes", f"AttributeKey=EventName,AttributeValue={event_name}",
                    "--start-time", start])

@tool
def cloudwatch_metrics(namespace: str, metric: str, dimension: str, value: str, hours: int = 1) -> dict:
    """Fetch CloudWatch metric statistics."""
    from datetime import datetime, timedelta
    end = datetime.utcnow(); start = end - timedelta(hours=hours)
    return aws_cli(["cloudwatch", "get-metric-statistics",
                    "--namespace", namespace, "--metric-name", metric,
                    "--dimensions", f"Name={dimension},Value={value}",
                    "--start-time", start.isoformat(), "--end-time", end.isoformat(),
                    "--period", "300", "--statistics", "Average", "Maximum"])

# ---------- RAG ----------
@tool
def rag_search(query: str, collection: str = "runbooks", k: int = 5) -> dict:
    """Search the internal knowledge base (AWS/Azure/GCP docs, runbooks, well-architected).
    Collections: aws-docs, azure-docs, gcp-docs, well-architected, runbooks."""
    try:
        from rag.retrieve import search
        return {"hits": search(query, collection=collection, k=k)}
    except Exception as e:
        return {"error": str(e), "hint": "Run `python -m rag.cli ingest-path ./docs aws-docs` first"}

# ---------- Paging ----------
@tool
def page_oncall(severity: str, summary: str, source: str = "swarm", details: dict | None = None) -> dict:
    """Page oncall via configured provider (PagerDuty/Opsgenie/Slack/webhook).
    Severity: critical | error | warning | info."""
    from integrations.paging import page
    return page(severity, summary, source, details or {})
