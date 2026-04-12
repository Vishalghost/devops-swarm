"""Embedding provider — swap by EMBED_PROVIDER env var."""
from __future__ import annotations
import os

class Embedder:
    dim: int = 1536
    def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError

class OpenAIEmbedder(Embedder):
    dim = 1536
    def __init__(self):
        from openai import OpenAI
        self.client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        self.model = os.environ.get("EMBED_MODEL", "text-embedding-3-small")
    def embed(self, texts):
        r = self.client.embeddings.create(model=self.model, input=texts)
        return [d.embedding for d in r.data]

class BedrockEmbedder(Embedder):
    dim = 1024
    def __init__(self):
        import boto3, json
        self.client = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-east-1"))
        self.model = os.environ.get("EMBED_MODEL", "amazon.titan-embed-text-v2:0")
        self._json = json
    def embed(self, texts):
        out = []
        for t in texts:
            r = self.client.invoke_model(modelId=self.model, body=self._json.dumps({"inputText": t}))
            out.append(self._json.loads(r["body"].read())["embedding"])
        return out

class LocalEmbedder(Embedder):
    """Zero-infra fallback via sentence-transformers. Smallest model = 384 dims."""
    dim = 384
    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(os.environ.get("EMBED_MODEL", "all-MiniLM-L6-v2"))
    def embed(self, texts):
        return [v.tolist() for v in self.model.encode(texts, normalize_embeddings=True)]

def get_embedder() -> Embedder:
    provider = os.environ.get("EMBED_PROVIDER", "local").lower()
    return {"openai": OpenAIEmbedder, "bedrock": BedrockEmbedder, "local": LocalEmbedder}[provider]()
