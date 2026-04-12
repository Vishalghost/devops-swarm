from .base import SpecialistAgent
from tools.swarm_tools import list_files, read_file

class ReviewerAgent(SpecialistAgent):
    name = "reviewer"
    system = ("You review code for correctness, security, and AWS-readiness. "
              "Use list_files / read_file to explore. Produce a bulleted findings list.")
    tools = [list_files, read_file]
