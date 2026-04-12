import os, sys, pathlib
# Make agents-py importable
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ.setdefault("SWARM_API_KEYS", "testkey")
os.environ.setdefault("SWARM_SESSION_SECRET", "a" * 64)
os.environ.setdefault("SWARM_INSECURE_COOKIE", "1")
os.environ.setdefault("LLM_PROVIDER", "groq")
os.environ.setdefault("GROQ_API_KEY", "fake")
os.environ.setdefault("EMBED_PROVIDER", "local")
