"""Execute a runbook's remediation steps in order."""
from __future__ import annotations
from . import actions
from .schema import Runbook
from notes import notebook


def run(rb: Runbook, context: dict | None = None, dry_run: bool = True) -> dict:
    ctx = context or {}
    results = []
    for step in rb.remediate.steps:
        if dry_run or (not rb.remediate.auto):
            results.append({"step": step.action, "skipped": True,
                            "reason": "dry_run" if dry_run else "auto=false"})
            continue
        results.append({"step": step.action, **actions.execute(step.model_dump(), ctx)})
    notebook.write("runbook", rb.id, str(results)[:800])
    return {"runbook": rb.id, "steps": results, "dry_run": dry_run}
