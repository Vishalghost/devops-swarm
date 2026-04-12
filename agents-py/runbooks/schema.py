"""Runbook YAML schema + loader.

YAML format:
  id: rb-cpu-spike-001
  title: "ECS service CPU > 90%"
  severity: warning
  match:
    signals: [cpu, cpu_utilization]
    resource: ecs_service
    cloud: aws
  diagnose:
    - query_metric: {namespace: AWS/ECS, metric: CPUUtilization, dimension: ServiceName}
    - query_logs:   {group: /ecs/{resource}, pattern: "ERROR|OOM"}
  remediate:
    auto: false              # only run automatically if true AND auto-remediate is globally enabled
    steps:
      - action: scale_service
        args: {cluster: "{cluster}", service: "{resource}", desired_count: "+1"}
      - action: notify
        args: {severity: warning, summary: "scaled {resource} up"}
  references:
    - "https://aws.amazon.com/builders-library/..."
"""
from __future__ import annotations
import os, yaml, pathlib
from pydantic import BaseModel, Field

RUNBOOK_DIR = pathlib.Path(os.environ.get("SWARM_RUNBOOK_DIR", "./runbooks"))


class Match(BaseModel):
    signals: list[str] = Field(default_factory=list)
    resource: str = ""
    cloud: str = "aws"          # aws | azure | gcp | any
    service: str = ""


class Step(BaseModel):
    action: str                  # one of the registered actions (see actions.py)
    args: dict = Field(default_factory=dict)


class Remediate(BaseModel):
    auto: bool = False
    steps: list[Step] = Field(default_factory=list)


class Runbook(BaseModel):
    id: str
    title: str
    severity: str = "warning"
    match: Match = Field(default_factory=Match)
    diagnose: list[dict] = Field(default_factory=list)
    remediate: Remediate = Field(default_factory=Remediate)
    references: list[str] = Field(default_factory=list)


_cache: list[Runbook] = []


def load_all(force: bool = False) -> list[Runbook]:
    global _cache
    if _cache and not force:
        return _cache
    _cache = []
    if not RUNBOOK_DIR.exists():
        return _cache
    for f in RUNBOOK_DIR.rglob("*.y*ml"):
        try:
            data = yaml.safe_load(f.read_text()) or {}
            _cache.append(Runbook(**data))
        except Exception as e:
            print(f"[runbooks] {f}: {e}")
    return _cache


def match(signal: str, cloud: str = "aws", resource: str = "", service: str = "") -> list[Runbook]:
    sig = signal.lower()
    out = []
    for rb in load_all():
        if rb.match.cloud not in ("any", cloud): continue
        if rb.match.resource and rb.match.resource != resource: continue
        if rb.match.service and rb.match.service != service: continue
        if any(s in sig for s in rb.match.signals):
            out.append(rb)
    return out
