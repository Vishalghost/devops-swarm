"""GCP observability — Cloud Logging, Cloud Monitoring, Cloud Trace."""
from vertexai.generative_models import FunctionDeclaration
from tools.executor_client import run_shell


def _gcloud(args: list[str]) -> dict:
    return run_shell(["gcloud"] + args)


OBS_DECLS = [
    FunctionDeclaration(
        name="cloud_logging_query",
        description="Query Cloud Logging with a filter expression.",
        parameters={"type": "object", "properties": {
            "project": {"type": "string"},
            "filter": {"type": "string", "description": "Cloud Logging filter, e.g. 'severity>=ERROR'"},
            "limit": {"type": "integer"},
        }, "required": ["project", "filter"]},
    ),
    FunctionDeclaration(
        name="cloud_monitoring_read",
        description="Read Cloud Monitoring timeseries for a metric.",
        parameters={"type": "object", "properties": {
            "project": {"type": "string"}, "metric": {"type": "string"},
            "interval": {"type": "string"},
        }, "required": ["project", "metric"]},
    ),
    FunctionDeclaration(
        name="cloud_trace_list",
        description="List recent Cloud Trace traces.",
        parameters={"type": "object", "properties": {
            "project": {"type": "string"}, "limit": {"type": "integer"},
        }, "required": ["project"]},
    ),
]

OBS_FNS = {
    "cloud_logging_query": lambda project, filter, limit=50: _gcloud(
        ["logging", "read", filter, f"--project={project}", f"--limit={limit}", "--format=json"]
    ),
    "cloud_monitoring_read": lambda project, metric, interval="1h": _gcloud(
        ["monitoring", "time-series", "list", f"--project={project}",
         f'--filter=metric.type="{metric}"', f"--interval={interval}", "--format=json"]
    ),
    "cloud_trace_list": lambda project, limit=20: _gcloud(
        ["trace", "list", f"--project={project}", f"--limit={limit}", "--format=json"]
    ),
}
