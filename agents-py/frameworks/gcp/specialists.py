from .base import GCPSpecialistAgent
from .tools import SERVERLESS_DECLS, SERVERLESS_FNS, AI_DECLS, AI_FNS


class GCPServerlessAgent(GCPSpecialistAgent):
    name = "gcp_serverless"
    system = ("You manage Cloud Functions, Cloud Run, Workflows, Pub/Sub. "
              "Prefer Cloud Run for containers, Cloud Functions for simple events.")
    tool_declarations = SERVERLESS_DECLS
    tool_fns = SERVERLESS_FNS


class GCPAIAgent(GCPSpecialistAgent):
    name = "gcp_ai"
    system = ("You deploy and invoke Vertex AI endpoints and Document AI. "
              "Use Gemini for LLM tasks, Vertex for custom models, Document AI for OCR.")
    tool_declarations = AI_DECLS
    tool_fns = AI_FNS
