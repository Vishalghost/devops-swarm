"""Semantic Kernel plugins for Azure. Each method is a callable function."""
from semantic_kernel.functions import kernel_function
from tools.executor_client import terraform as _tf, run_shell
import os

def _az(args: list[str]) -> dict:
    return run_shell(["az"] + args)

def _deploy(path: str, vars: dict | None = None) -> dict:
    _tf("init", path)
    return _tf("apply", path, vars or {})


class AzureServerlessPlugin:
    @kernel_function(description="Deploy an Azure Function App")
    def deploy_functions(self, name: str, resource_group: str, location: str = "eastus") -> str:
        r = _deploy("/terraform/modules/azure/functions",
                    {"name": name, "resource_group": resource_group, "location": location})
        return str(r)

    @kernel_function(description="Deploy a Logic App workflow")
    def deploy_logicapps(self, name: str, resource_group: str, location: str = "eastus") -> str:
        r = _deploy("/terraform/modules/azure/logicapps",
                    {"name": name, "resource_group": resource_group, "location": location})
        return str(r)

    @kernel_function(description="Deploy a Service Bus namespace + queue")
    def deploy_servicebus(self, name: str, resource_group: str, queue_name: str = "default", location: str = "eastus") -> str:
        r = _deploy("/terraform/modules/azure/servicebus",
                    {"name": name, "resource_group": resource_group, "queue_name": queue_name, "location": location})
        return str(r)

    @kernel_function(description="Deploy an Event Grid topic")
    def deploy_eventgrid(self, name: str, resource_group: str, location: str = "eastus") -> str:
        r = _deploy("/terraform/modules/azure/eventgrid",
                    {"name": name, "resource_group": resource_group, "location": location})
        return str(r)

    @kernel_function(description="Invoke an Azure Function via curl/az")
    def invoke_function(self, function_url: str) -> str:
        return str(run_shell(["curl", "-s", function_url]))


class AzureAIPlugin:
    @kernel_function(description="Deploy an Azure OpenAI resource + model deployment")
    def deploy_openai(self, name: str, resource_group: str, model_name: str = "gpt-4o",
                      location: str = "eastus") -> str:
        r = _deploy("/terraform/modules/azure/openai",
                    {"name": name, "resource_group": resource_group,
                     "model_name": model_name, "location": location})
        return str(r)

    @kernel_function(description="Deploy a general Cognitive Services resource")
    def deploy_cognitive(self, name: str, resource_group: str, kind: str = "CognitiveServices",
                         location: str = "eastus") -> str:
        r = _deploy("/terraform/modules/azure/cognitive",
                    {"name": name, "resource_group": resource_group, "kind": kind, "location": location})
        return str(r)

    @kernel_function(description="Invoke a deployed Azure OpenAI model")
    def invoke_openai(self, endpoint: str, deployment: str, prompt: str) -> str:
        key = os.environ.get("AZURE_OPENAI_KEY", "")
        url = f"{endpoint}/openai/deployments/{deployment}/chat/completions?api-version=2024-08-01-preview"
        body = f'{{"messages":[{{"role":"user","content":"{prompt}"}}]}}'
        return str(run_shell(["curl", "-s", "-X", "POST", url,
                              "-H", f"api-key: {key}", "-H", "Content-Type: application/json",
                              "-d", body]))
