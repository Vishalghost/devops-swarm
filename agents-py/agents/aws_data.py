from .base import SpecialistAgent
from tools.swarm_tools import deploy_rds, deploy_dynamodb, describe_service

class AWSDataAgent(SpecialistAgent):
    name = "aws_data"
    system = "You manage RDS and DynamoDB. Prefer DynamoDB for high-scale KV, RDS for relational."
    tools = [deploy_rds, deploy_dynamodb, describe_service]
