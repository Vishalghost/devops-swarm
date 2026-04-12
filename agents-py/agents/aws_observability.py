from .base import SpecialistAgent
from tools.swarm_tools import deploy_cloudwatch, tail_logs, describe_service

class AWSObservabilityAgent(SpecialistAgent):
    name = "aws_observability"
    system = "You manage CloudWatch logs/metrics/alarms and X-Ray tracing."
    tools = [deploy_cloudwatch, tail_logs, describe_service]
