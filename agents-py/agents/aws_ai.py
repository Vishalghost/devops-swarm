from .base import SpecialistAgent
from tools.swarm_tools import deploy_bedrock, deploy_sagemaker, invoke_bedrock, invoke_sagemaker, comprehend_sentiment

class AWSAIAgent(SpecialistAgent):
    name = "aws_ai"
    system = ("You deploy and operate AWS AI services: Bedrock (foundation models + agents), "
              "SageMaker (custom models), Comprehend, Rekognition, Textract. "
              "Choose Bedrock for LLM tasks, SageMaker for custom ML.")
    tools = [deploy_bedrock, deploy_sagemaker, invoke_bedrock, invoke_sagemaker, comprehend_sentiment]
