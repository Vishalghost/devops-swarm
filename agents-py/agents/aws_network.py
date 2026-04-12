from .base import SpecialistAgent
from tools.swarm_tools import deploy_vpc, deploy_alb, deploy_route53, deploy_cloudfront, describe_service

class AWSNetworkAgent(SpecialistAgent):
    name = "aws_network"
    system = "You manage VPC, subnets, ALB, Route53, CloudFront."
    tools = [deploy_vpc, deploy_alb, deploy_route53, deploy_cloudfront, describe_service]
