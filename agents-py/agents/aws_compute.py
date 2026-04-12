from .base import SpecialistAgent
from tools.swarm_tools import deploy_ec2, deploy_ecs, deploy_eks, deploy_lambda, deploy_ecr, describe_service, aws

class AWSComputeAgent(SpecialistAgent):
    name = "aws_compute"
    system = ("You manage EC2, ECS, EKS, Lambda, ECR. Pick the right compute primitive "
              "(serverless → Lambda, containers → ECS Fargate, k8s → EKS, VMs → EC2).")
    tools = [deploy_ec2, deploy_ecs, deploy_eks, deploy_lambda, deploy_ecr, describe_service, aws]
