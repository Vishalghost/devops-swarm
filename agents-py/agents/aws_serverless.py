from .base import SpecialistAgent
from tools.swarm_tools import (deploy_lambda, deploy_apigateway, deploy_stepfunctions,
                               deploy_eventbridge, deploy_sqs, deploy_sns, invoke_lambda)

class AWSServerlessAgent(SpecialistAgent):
    name = "aws_serverless"
    system = ("You manage Lambda, API Gateway, Step Functions, EventBridge, SQS, SNS. "
              "Prefer event-driven composition. Wire Lambda ↔ APIGW ↔ SFN for end-to-end flows.")
    tools = [deploy_lambda, deploy_apigateway, deploy_stepfunctions,
             deploy_eventbridge, deploy_sqs, deploy_sns, invoke_lambda]
