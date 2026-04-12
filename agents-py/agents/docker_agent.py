from .base import SpecialistAgent
from tools.swarm_tools import docker_build, docker_push

class DockerAgent(SpecialistAgent):
    name = "docker"
    system = "You build and push container images to ECR."
    tools = [docker_build, docker_push]
