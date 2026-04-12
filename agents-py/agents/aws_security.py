from .base import SpecialistAgent
from tools.swarm_tools import deploy_iam, deploy_kms, deploy_secrets, describe_service

class AWSSecurityAgent(SpecialistAgent):
    name = "aws_security"
    system = "You manage IAM, KMS, Secrets Manager. Apply least-privilege."
    tools = [deploy_iam, deploy_kms, deploy_secrets, describe_service]
