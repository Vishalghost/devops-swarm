"""Auto-remediation action library — what runbook steps can actually do.

Every action takes `**args` and returns a dict. Destructive ones are gated by
SWARM_ALLOW_DESTRUCTIVE=1 + explicit approval in the orchestrator."""
from __future__ import annotations
import os
from tools.executor_client import aws_cli, run_shell, terraform
from integrations.paging import page
from notes import notebook

DESTRUCTIVE = {"tf_apply", "tf_destroy", "delete_instance", "drop_table"}


def _guard(action: str):
    if action in DESTRUCTIVE and os.environ.get("SWARM_ALLOW_DESTRUCTIVE") != "1":
        return {"ok": False, "error": "destructive action requires SWARM_ALLOW_DESTRUCTIVE=1"}
    return None


# ---------- ECS / Fargate ----------
def scale_service(cluster: str, service: str, desired_count: str, region: str = "us-east-1", **_):
    """desired_count can be an absolute number or '+1' / '-1'."""
    cur = aws_cli(["ecs", "describe-services", "--cluster", cluster, "--services", service,
                   "--region", region, "--output", "json"])
    try:
        import json
        n = json.loads(cur.get("stdout", "{}"))["services"][0]["desiredCount"]
        if desired_count.startswith("+"): n = n + int(desired_count[1:])
        elif desired_count.startswith("-"): n = max(0, n - int(desired_count[1:]))
        else: n = int(desired_count)
    except Exception:
        n = 1
    return aws_cli(["ecs", "update-service", "--cluster", cluster, "--service", service,
                    "--desired-count", str(n), "--region", region])


def restart_service(cluster: str, service: str, region: str = "us-east-1", **_):
    return aws_cli(["ecs", "update-service", "--cluster", cluster, "--service", service,
                    "--force-new-deployment", "--region", region])


# ---------- EC2 ----------
def reboot_instance(instance_id: str, region: str = "us-east-1", **_):
    return aws_cli(["ec2", "reboot-instances", "--instance-ids", instance_id, "--region", region])


def stop_instance(instance_id: str, region: str = "us-east-1", **_):
    g = _guard("delete_instance")
    if g: return g
    return aws_cli(["ec2", "stop-instances", "--instance-ids", instance_id, "--region", region])


# ---------- Lambda ----------
def lambda_set_concurrency(name: str, limit: int, region: str = "us-east-1", **_):
    return aws_cli(["lambda", "put-function-concurrency", "--function-name", name,
                    "--reserved-concurrent-executions", str(limit), "--region", region])


def lambda_rollback(name: str, region: str = "us-east-1", **_):
    """Point $LATEST back to previous version via alias."""
    vers = aws_cli(["lambda", "list-versions-by-function", "--function-name", name,
                    "--region", region, "--output", "json"])
    try:
        import json
        versions = [v["Version"] for v in json.loads(vers["stdout"])["Versions"] if v["Version"] != "$LATEST"]
        prev = versions[-2] if len(versions) >= 2 else versions[-1]
        return aws_cli(["lambda", "update-alias", "--function-name", name, "--name", "prod",
                        "--function-version", prev, "--region", region])
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ---------- RDS ----------
def rds_failover(db_id: str, region: str = "us-east-1", **_):
    return aws_cli(["rds", "reboot-db-instance", "--db-instance-identifier", db_id,
                    "--force-failover", "--region", region])


# ---------- Auto Scaling ----------
def asg_scale(name: str, desired: int, region: str = "us-east-1", **_):
    return aws_cli(["autoscaling", "set-desired-capacity", "--auto-scaling-group-name", name,
                    "--desired-capacity", str(desired), "--region", region])


# ---------- Kubernetes ----------
def kubectl_rollout_restart(deployment: str, namespace: str = "default", **_):
    return run_shell(["kubectl", "rollout", "restart", f"deployment/{deployment}", "-n", namespace])


# ---------- Terraform ----------
def tf_apply(module: str, vars: dict | None = None, **_):
    g = _guard("tf_apply")
    if g: return g
    return terraform("apply", module, vars or {})


def tf_plan(module: str, vars: dict | None = None, **_):
    return terraform("plan", module, vars or {})


# ---------- generic ----------
def notify(severity: str = "info", summary: str = "", details: dict | None = None, **_):
    return page(severity, summary, "runbook", details or {})


def note(agent: str = "runbook", topic: str = "", content: str = "", **_):
    return {"id": notebook.write(agent, topic, content)}


# ---------- registry ----------
REGISTRY = {
    "scale_service": scale_service,
    "restart_service": restart_service,
    "reboot_instance": reboot_instance,
    "stop_instance": stop_instance,
    "lambda_set_concurrency": lambda_set_concurrency,
    "lambda_rollback": lambda_rollback,
    "rds_failover": rds_failover,
    "asg_scale": asg_scale,
    "kubectl_rollout_restart": kubectl_rollout_restart,
    "tf_plan": tf_plan,
    "tf_apply": tf_apply,
    "notify": notify,
    "note": note,
}


def execute(step: dict, context: dict | None = None) -> dict:
    """Run one runbook step. Interpolates {placeholders} from context."""
    context = context or {}
    fn = REGISTRY.get(step["action"])
    if not fn:
        return {"ok": False, "error": f"unknown action: {step['action']}"}
    args = {k: (v.format(**context) if isinstance(v, str) else v)
            for k, v in (step.get("args") or {}).items()}
    try:
        return {"ok": True, "result": fn(**args)}
    except Exception as e:
        return {"ok": False, "error": str(e)}
