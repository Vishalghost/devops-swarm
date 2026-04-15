"""LangGraph-based orchestrator. State machine with human-in-the-loop approval.

Flow:
  plan → (route per task) → specialist agent → record result → next task → done
  Any task flagged destructive pauses the graph at `awaiting_approval` until
  the /approve endpoint is hit — LangGraph checkpoints handle the resume."""
from __future__ import annotations
import json, os
from typing import TypedDict, Annotated
from operator import add

from langgraph.graph import StateGraph, END
import sqlite3
try:
    from langgraph.checkpoint.sqlite import SqliteSaver
    _HAS_SQLITE_SAVER = True
except Exception:
    from langgraph.checkpoint.memory import MemorySaver
    _HAS_SQLITE_SAVER = False

from strands import Agent
from llm import get_model
from agents import REGISTRY
from graph.task_graph import TaskGraph
from notes import notebook
from tools.obsidian import archive_done_task

PLANNER_SYSTEM = """You are the lead DevOps orchestrator. Given a user goal, output STRICT JSON:
{"tasks":[{"id":"t1","agent":"<one of: reviewer,terraform,docker,aws_compute,aws_storage,aws_network,aws_data,aws_security,aws_serverless,aws_ai,aws_observability,azure_serverless,azure_ai,gcp_serverless,gcp_ai>","description":"...","depends_on":[],"destructive":false}]}
Keep tasks small. Mark destructive (apply/destroy/delete/prod deploy) with "destructive": true.
Respond with JSON only — no prose, no code fences."""

class SwarmState(TypedDict):
    goal: str
    plan: dict
    results: Annotated[list, add]
    current_task: str | None
    done: bool

class Orchestrator:
    def __init__(self):
        self.planner = Agent(model=get_model(), system_prompt=PLANNER_SYSTEM)
        self.graph = TaskGraph()
        self.checkpointer = (
            SqliteSaver(sqlite3.connect("swarm_state.db", check_same_thread=False))
            if _HAS_SQLITE_SAVER else MemorySaver()
        )
        self._app = self._build_graph()

    def _build_graph(self):
        sg = StateGraph(SwarmState)
        sg.add_node("plan", self._node_plan)
        sg.add_node("dispatch", self._node_dispatch)
        sg.set_entry_point("plan")
        sg.add_edge("plan", "dispatch")
        sg.add_conditional_edges("dispatch", self._route, {"continue": "dispatch", "end": END})
        return sg.compile(checkpointer=self.checkpointer)

    def _node_plan(self, state: SwarmState) -> dict:
        raw = str(self.planner(state["goal"]))
        try:
            plan = json.loads(raw.strip().strip("`").replace("json\n", "", 1))
        except Exception:
            plan = {"tasks": []}
        for t in plan.get("tasks", []):
            self.graph.add(t["id"], t["agent"], t["description"], t.get("depends_on", []))
            if t.get("destructive"):
                self.graph.update(t["id"], "awaiting_approval")
        notebook.write("orchestrator", f"plan: {state['goal'][:60]}", json.dumps(plan, indent=2))
        return {"plan": plan}

    def _node_dispatch(self, state: SwarmState) -> dict:
        ready = self.graph.ready()
        if not ready:
            return {"done": True}
        tid = ready[0]
        node = self.graph.g.nodes[tid]
        cls = REGISTRY.get(node["agent"])
        if not cls:
            self.graph.update(tid, "failed", f"unknown agent {node['agent']}")
            return {"current_task": tid}
        self.graph.update(tid, "running")
        try:
            out = cls().run(node["description"])
            self.graph.update(tid, "done", json.dumps(out)[:500])
            try:
                archive_done_task(tid, self.graph, out)
            except Exception as e:
                notebook.write("orchestrator", f"archive_failed:{tid}", str(e))
            return {"current_task": tid, "results": [out]}
        except Exception as e:
            self.graph.update(tid, "failed", str(e))
            return {"current_task": tid}

    def _route(self, state: SwarmState) -> str:
        return "end" if state.get("done") else "continue"

    # ------- public API -------
    def plan(self, goal: str) -> dict:
        cfg = {"configurable": {"thread_id": "swarm-1"}}
        self._app.invoke({"goal": goal, "results": [], "done": False}, cfg)
        return self.graph.to_json()

    def step(self) -> list[dict]:
        """Kept for compatibility — LangGraph drives the loop internally now."""
        return []

    def approve(self, task_id: str):
        self.graph.update(task_id, "pending")
