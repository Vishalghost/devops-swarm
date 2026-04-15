"""Archive completed tasks to an Obsidian vault as long-term SRE memory.

On every task transition to `done`, the Supervisor writes a structured
Markdown note to $VAULT_DIR (default: /vault) containing:
  - Task summary + metadata
  - Terraform diff (extracted from tool output)
  - Mermaid diagram of the task-graph slice relevant to this task
"""
from __future__ import annotations
import os, re, json, hashlib
from datetime import datetime
from pathlib import Path
from strands import tool

VAULT_DIR = os.environ.get("VAULT_DIR", "/vault")

_TF_DIFF_RE = re.compile(
    r"(Terraform will perform the following actions:.*?)(?:Plan:|Apply complete!|\Z)",
    re.DOTALL,
)


def _slug(s: str, n: int = 40) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return (s[:n] or "task")


def _extract_tf_diff(result: object) -> str:
    blob = result if isinstance(result, str) else json.dumps(result, default=str)
    m = _TF_DIFF_RE.search(blob)
    if m:
        return m.group(1).strip()
    lines = [ln for ln in blob.splitlines() if ln.lstrip().startswith(("+", "-", "~"))]
    return "\n".join(lines[:200]) if lines else "_no terraform diff detected_"


def _mermaid(task_graph, focus_id: str) -> str:
    data = task_graph.to_json()
    edges = data.get("edges", [])
    nodes = {n["id"]: n for n in data.get("nodes", [])}
    relevant = {focus_id}
    changed = True
    while changed:
        changed = False
        for e in edges:
            if e["to"] in relevant and e["from"] not in relevant:
                relevant.add(e["from"]); changed = True
            if e["from"] in relevant and e["to"] not in relevant:
                relevant.add(e["to"]); changed = True
    lines = ["graph TD"]
    for nid in relevant:
        n = nodes.get(nid, {})
        label = f"{nid}<br/>{n.get('agent','?')}<br/>{n.get('status','?')}"
        marker = ":::focus" if nid == focus_id else ""
        lines.append(f'  {nid}["{label}"]{marker}')
    for e in edges:
        if e["from"] in relevant and e["to"] in relevant:
            lines.append(f"  {e['from']} --> {e['to']}")
    lines.append("  classDef focus fill:#fde68a,stroke:#b45309,stroke-width:2px;")
    return "\n".join(lines)


def archive_done_task(task_id: str, task_graph, result: object) -> dict:
    """Write a Markdown note for a completed task. Idempotent per (task_id, day)."""
    try:
        nodes = {n["id"]: n for n in task_graph.to_json().get("nodes", [])}
        node = nodes.get(task_id, {})
        agent = node.get("agent", "unknown")
        desc = node.get("description", "")
        status = node.get("status", "done")
        created = node.get("created_at", "")

        tf_diff = _extract_tf_diff(result)
        mermaid = _mermaid(task_graph, task_id)

        now = datetime.utcnow()
        summary_src = (desc or str(result))[:2000]
        digest = hashlib.sha256(summary_src.encode()).hexdigest()[:8]
        fname = f"{now.strftime('%Y-%m-%d')}_{_slug(agent)}_{_slug(desc)}_{task_id}_{digest}.md"

        vault = Path(VAULT_DIR)
        vault.mkdir(parents=True, exist_ok=True)
        path = vault / fname

        result_str = result if isinstance(result, str) else json.dumps(result, indent=2, default=str)
        result_str = result_str[:8000]

        body = f"""---
task_id: {task_id}
agent: {agent}
status: {status}
created_at: {created}
archived_at: {now.isoformat()}Z
tags: [sre-memory, {agent}, {status}]
---

# {desc or task_id}

## Summary
- **Task ID:** `{task_id}`
- **Agent:** `{agent}`
- **Status:** `{status}`
- **Description:** {desc}

## Terraform Diff
```hcl
{tf_diff}
```

## Infrastructure Diagram
```mermaid
{mermaid}
```

## Raw Result
```json
{result_str}
```
"""
        path.write_text(body, encoding="utf-8")
        return {"ok": True, "path": str(path)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool
def archive_to_obsidian(task_id: str, summary: str = "", tf_diff: str = "",
                        mermaid: str = "", vault_dir: str = "") -> dict:
    """Archive a completed task to the Obsidian vault as an SRE memory note.
    Typically called automatically by the Supervisor when a task hits 'done',
    but exposed as a tool so agents can archive ad-hoc findings too."""
    vault = Path(vault_dir or VAULT_DIR)
    vault.mkdir(parents=True, exist_ok=True)
    now = datetime.utcnow()
    path = vault / f"{now.strftime('%Y-%m-%d')}_{_slug(summary) or task_id}_{task_id}.md"
    body = f"""---
task_id: {task_id}
archived_at: {now.isoformat()}Z
tags: [sre-memory, manual]
---

# {summary or task_id}

## Terraform Diff
```hcl
{tf_diff or "_none provided_"}
```

## Infrastructure Diagram
```mermaid
{mermaid or "graph TD\n  " + task_id + "[\"" + task_id + "\"]"}
```
"""
    path.write_text(body, encoding="utf-8")
    return {"ok": True, "path": str(path)}
