"""Azure observability — KQL to Log Analytics, App Insights, Monitor."""
from semantic_kernel.functions import kernel_function
from tools.executor_client import run_shell


def _az(args: list[str]) -> dict:
    return run_shell(["az"] + args)


class AzureObservabilityPlugin:
    @kernel_function(description="Run a KQL query against a Log Analytics workspace")
    def log_analytics_query(self, workspace_id: str, query: str, timespan: str = "PT1H") -> str:
        return str(_az(["monitor", "log-analytics", "query",
                        "--workspace", workspace_id, "--analytics-query", query,
                        "--timespan", timespan, "--output", "json"]))

    @kernel_function(description="Run a KQL query against Application Insights")
    def app_insights_query(self, app_id: str, query: str, timespan: str = "PT1H") -> str:
        return str(_az(["monitor", "app-insights", "query",
                        "--app", app_id, "--analytics-query", query,
                        "--offset", timespan, "--output", "json"]))

    @kernel_function(description="List recent alerts from Azure Monitor")
    def list_alerts(self, resource_group: str = "") -> str:
        args = ["monitor", "metrics", "alert", "list", "--output", "json"]
        if resource_group:
            args += ["--resource-group", resource_group]
        return str(_az(args))

    @kernel_function(description="Tail Azure Function or App Service logs")
    def tail_logs(self, name: str, resource_group: str) -> str:
        return str(_az(["webapp", "log", "tail", "--name", name, "--resource-group", resource_group]))
