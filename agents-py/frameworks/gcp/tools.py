"""Vertex AI FunctionDeclarations + their implementations for GCP."""
from vertexai.generative_models import FunctionDeclaration
from tools.executor_client import terraform as _tf, run_shell

def _gcloud(args: list[str]) -> dict:
    return run_shell(["gcloud"] + args)

def _deploy(path: str, vars: dict | None = None) -> dict:
    _tf("init", path)
    return _tf("apply", path, vars or {})


# --------- serverless ---------
SERVERLESS_DECLS = [
    FunctionDeclaration(
        name="deploy_cloudfunctions",
        description="Deploy a Google Cloud Function (2nd gen).",
        parameters={"type": "object", "properties": {
            "name": {"type": "string"}, "project": {"type": "string"},
            "region": {"type": "string"}, "source_bucket": {"type": "string"},
            "source_object": {"type": "string"}, "runtime": {"type": "string"},
            "entry_point": {"type": "string"},
        }, "required": ["name", "project", "source_bucket", "source_object"]},
    ),
    FunctionDeclaration(
        name="deploy_cloudrun",
        description="Deploy a container to Cloud Run.",
        parameters={"type": "object", "properties": {
            "name": {"type": "string"}, "project": {"type": "string"},
            "region": {"type": "string"}, "image": {"type": "string"},
        }, "required": ["name", "project", "image"]},
    ),
    FunctionDeclaration(
        name="deploy_workflows",
        description="Deploy a Cloud Workflow.",
        parameters={"type": "object", "properties": {
            "name": {"type": "string"}, "project": {"type": "string"},
            "region": {"type": "string"}, "source_contents": {"type": "string"},
        }, "required": ["name", "project", "source_contents"]},
    ),
    FunctionDeclaration(
        name="deploy_pubsub",
        description="Deploy a Pub/Sub topic + subscription.",
        parameters={"type": "object", "properties": {
            "name": {"type": "string"}, "project": {"type": "string"},
        }, "required": ["name", "project"]},
    ),
    FunctionDeclaration(
        name="invoke_cloudrun",
        description="Invoke a Cloud Run service URL.",
        parameters={"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]},
    ),
]

SERVERLESS_FNS = {
    "deploy_cloudfunctions": lambda **v: _deploy("/terraform/modules/gcp/cloudfunctions", v),
    "deploy_cloudrun":       lambda **v: _deploy("/terraform/modules/gcp/cloudrun", v),
    "deploy_workflows":      lambda **v: _deploy("/terraform/modules/gcp/workflows", v),
    "deploy_pubsub":         lambda **v: _deploy("/terraform/modules/gcp/pubsub", v),
    "invoke_cloudrun":       lambda url: run_shell(["curl", "-s", url]),
}

# --------- AI ---------
AI_DECLS = [
    FunctionDeclaration(
        name="deploy_vertex_endpoint",
        description="Create a Vertex AI endpoint for model serving.",
        parameters={"type": "object", "properties": {
            "name": {"type": "string"}, "project": {"type": "string"}, "region": {"type": "string"},
        }, "required": ["name", "project"]},
    ),
    FunctionDeclaration(
        name="deploy_documentai",
        description="Create a Document AI processor.",
        parameters={"type": "object", "properties": {
            "name": {"type": "string"}, "project": {"type": "string"},
            "region": {"type": "string"}, "processor_type": {"type": "string"},
        }, "required": ["name", "project"]},
    ),
    FunctionDeclaration(
        name="invoke_gemini",
        description="Invoke Gemini via gcloud ai CLI.",
        parameters={"type": "object", "properties": {
            "project": {"type": "string"}, "prompt": {"type": "string"},
            "model": {"type": "string"},
        }, "required": ["project", "prompt"]},
    ),
]

AI_FNS = {
    "deploy_vertex_endpoint": lambda **v: _deploy("/terraform/modules/gcp/vertex", v),
    "deploy_documentai":      lambda **v: _deploy("/terraform/modules/gcp/documentai", v),
    "invoke_gemini":          lambda project, prompt, model="gemini-1.5-pro": _gcloud(
        ["ai", "models", "predict", model, "--project", project, "--region", "us-central1",
         "--json-request", f'{{"instances":[{{"prompt":"{prompt}"}}]}}']
    ),
}
