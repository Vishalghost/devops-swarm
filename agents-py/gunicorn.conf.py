"""Production server config — gunicorn + uvicorn workers for horizontal scale.

Run: gunicorn -c gunicorn.conf.py main:app
Scale: set WEB_CONCURRENCY (default: 2*CPU+1). Requires SWARM_REDIS_URL so workers
share graph state; otherwise each worker has its own in-memory DAG.
"""
import os, multiprocessing

bind = os.environ.get("BIND", "0.0.0.0:8000")
workers = int(os.environ.get("WEB_CONCURRENCY", multiprocessing.cpu_count() * 2 + 1))
worker_class = "uvicorn.workers.UvicornWorker"
timeout = 300
graceful_timeout = 30
keepalive = 5
max_requests = 1000
max_requests_jitter = 100
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("LOG_LEVEL", "info")

# Warn loudly if scaling without shared state
if workers > 1 and not os.environ.get("SWARM_REDIS_URL"):
    print("[gunicorn] WARNING: workers>1 but SWARM_REDIS_URL not set — "
          "graph state will diverge across workers")
