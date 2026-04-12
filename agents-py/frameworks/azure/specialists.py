from .base import AzureSpecialistAgent
from .tools import AzureServerlessPlugin, AzureAIPlugin


class AzureServerlessAgent(AzureSpecialistAgent):
    name = "azure_serverless"
    system = ("You manage Azure Functions, Logic Apps, Service Bus, Event Grid. "
              "Prefer event-driven composition. Requires an existing resource group.")
    plugin = AzureServerlessPlugin()


class AzureAIAgent(AzureSpecialistAgent):
    name = "azure_ai"
    system = ("You deploy and invoke Azure OpenAI and Cognitive Services. "
              "Use Azure OpenAI for LLM tasks; general Cognitive Services for vision/speech/language.")
    plugin = AzureAIPlugin()
