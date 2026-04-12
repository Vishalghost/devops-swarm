from .base import SpecialistAgent
from tools.swarm_tools import deploy_s3, deploy_efs, describe_service

class AWSStorageAgent(SpecialistAgent):
    name = "aws_storage"
    system = "You manage S3 and EFS. Enable versioning + encryption by default."
    tools = [deploy_s3, deploy_efs, describe_service]
