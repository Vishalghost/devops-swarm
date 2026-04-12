"""Task DAG — live view of what every agent is doing.

Default backend: in-memory NetworkX (single-process).
Optional backend: Redis hash — set SWARM_REDIS_URL to enable horizontal scaling.
"""
from __future__ import annotations
import os, json
import networkx as nx
from datetime import datetime
from typing import Literal

Status = Literal["pending", "running", "done", "failed", "awaiting_approval"]

REDIS_URL = os.environ.get("SWARM_REDIS_URL", "")


class _MemoryBackend:
    def __init__(self): self.g = nx.DiGraph()
    def add(self, nid, **attrs): self.g.add_node(nid, **attrs)
    def edge(self, u, v): self.g.add_edge(u, v)
    def update(self, nid, **attrs): self.g.nodes[nid].update(attrs)
    def nodes(self): return [(n, dict(self.g.nodes[n])) for n in self.g.nodes]
    def predecessors(self, nid): return list(self.g.predecessors(nid))
    def edges(self): return list(self.g.edges)


class _RedisBackend:
    """Simple graph in Redis — nodes as hash, edges as set. Not transactional."""
    def __init__(self, url):
        import redis
        self.r = redis.from_url(url, decode_responses=True)
        self.ns = os.environ.get("SWARM_GRAPH_NS", "swarm:graph")

    def add(self, nid, **attrs):
        self.r.hset(f"{self.ns}:nodes", nid, json.dumps(attrs))

    def edge(self, u, v):
        self.r.sadd(f"{self.ns}:edges", f"{u}->{v}")

    def update(self, nid, **attrs):
        cur = json.loads(self.r.hget(f"{self.ns}:nodes", nid) or "{}")
        cur.update(attrs)
        self.r.hset(f"{self.ns}:nodes", nid, json.dumps(cur))

    def nodes(self):
        raw = self.r.hgetall(f"{self.ns}:nodes") or {}
        return [(k, json.loads(v)) for k, v in raw.items()]

    def predecessors(self, nid):
        return [e.split("->", 1)[0] for e in (self.r.smembers(f"{self.ns}:edges") or [])
                if e.endswith(f"->{nid}")]

    def edges(self):
        return [tuple(e.split("->", 1)) for e in (self.r.smembers(f"{self.ns}:edges") or [])]


class TaskGraph:
    def __init__(self):
        self.b = _RedisBackend(REDIS_URL) if REDIS_URL else _MemoryBackend()

    def add(self, task_id, agent, description, depends_on=None):
        self.b.add(task_id, agent=agent, description=description, status="pending",
                   created_at=datetime.utcnow().isoformat(), logs=[])
        for dep in depends_on or []:
            self.b.edge(dep, task_id)

    def update(self, task_id, status, log=None):
        cur_nodes = dict(self.b.nodes())
        cur = cur_nodes.get(task_id, {})
        logs = cur.get("logs", [])
        if log: logs = logs + [log]
        self.b.update(task_id, status=status, logs=logs)

    def ready(self):
        out = []
        nodes = dict(self.b.nodes())
        for nid, attrs in nodes.items():
            if attrs.get("status") != "pending": continue
            preds = self.b.predecessors(nid)
            if all(nodes.get(p, {}).get("status") == "done" for p in preds):
                out.append(nid)
        return out

    @property
    def g(self):
        # Compat shim for orchestrator code that reads `.g.nodes[...]`
        class _G:
            def __init__(self, nodes): self._n = dict(nodes)
            @property
            def nodes(self): return self._n
            def predecessors(self, nid):  # not used in that path
                return []
        return _G(self.b.nodes())

    def to_json(self):
        return {
            "nodes": [{"id": n, **a} for n, a in self.b.nodes()],
            "edges": [{"from": u, "to": v} for u, v in self.b.edges()],
        }
