from .base import SpecialistAgent
from tools.swarm_tools import tf_plan, tf_apply, tf_destroy

class TerraformAgent(SpecialistAgent):
    name = "terraform"
    system = ("You plan and apply Terraform for AWS. Always tf_plan before tf_apply. "
              "Never tf_apply or tf_destroy without explicit approval in the task context.")
    tools = [tf_plan, tf_apply, tf_destroy]
