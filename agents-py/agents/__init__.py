from .reviewer import ReviewerAgent
from .terraform_agent import TerraformAgent
from .docker_agent import DockerAgent
from .aws_compute import AWSComputeAgent
from .aws_storage import AWSStorageAgent
from .aws_network import AWSNetworkAgent
from .aws_data import AWSDataAgent
from .aws_security import AWSSecurityAgent
from .aws_serverless import AWSServerlessAgent
from .aws_ai import AWSAIAgent
from .aws_observability import AWSObservabilityAgent
from .incident_response import IncidentResponseAgent

# Azure + GCP registered lazily so import failures (missing SDK) don't kill the app
REGISTRY: dict = {
    "reviewer": ReviewerAgent, "terraform": TerraformAgent, "docker": DockerAgent,
    "aws_compute": AWSComputeAgent, "aws_storage": AWSStorageAgent,
    "aws_network": AWSNetworkAgent, "aws_data": AWSDataAgent, "aws_security": AWSSecurityAgent,
    "aws_serverless": AWSServerlessAgent, "aws_ai": AWSAIAgent, "aws_observability": AWSObservabilityAgent,
    "incident_response": IncidentResponseAgent,
}

try:
    from frameworks.azure.specialists import AzureServerlessAgent, AzureAIAgent
    REGISTRY["azure_serverless"] = AzureServerlessAgent
    REGISTRY["azure_ai"] = AzureAIAgent
except Exception as e:
    print(f"[agents] Azure specialists not loaded: {e}")

try:
    from frameworks.gcp.specialists import GCPServerlessAgent, GCPAIAgent
    REGISTRY["gcp_serverless"] = GCPServerlessAgent
    REGISTRY["gcp_ai"] = GCPAIAgent
except Exception as e:
    print(f"[agents] GCP specialists not loaded: {e}")
