"""Vertex AI Agent base for GCP specialist agents. Uses function calling."""
from __future__ import annotations
import os, json
from notes import notebook

import vertexai
from vertexai.generative_models import GenerativeModel, Tool, FunctionDeclaration, Part


class GCPSpecialistAgent:
    name: str = "gcp_base"
    system: str = "You are a specialist GCP DevOps agent."
    # Subclasses provide:
    #   tool_declarations: list[FunctionDeclaration]
    #   tool_fns: dict[str, callable]  — same names as declarations
    tool_declarations: list = []
    tool_fns: dict = {}

    def __init__(self):
        vertexai.init(
            project=os.environ.get("GCP_PROJECT", ""),
            location=os.environ.get("GCP_REGION", "us-central1"),
        )
        self.model = GenerativeModel(
            "gemini-1.5-pro",
            system_instruction=self.system,
            tools=[Tool(function_declarations=self.tool_declarations)] if self.tool_declarations else None,
        )

    def run(self, task: str, context: dict | None = None) -> dict:
        prompt = task if not context else f"{task}\n\nContext: {context}"
        chat = self.model.start_chat()
        resp = chat.send_message(prompt)
        for _ in range(6):
            fcs = [p.function_call for p in resp.candidates[0].content.parts if p.function_call]
            if not fcs:
                break
            parts = []
            for fc in fcs:
                fn = self.tool_fns.get(fc.name)
                out = fn(**dict(fc.args)) if fn else {"error": f"unknown tool {fc.name}"}
                parts.append(Part.from_function_response(name=fc.name, response={"result": out}))
            resp = chat.send_message(parts)
        text = resp.candidates[0].content.parts[0].text if resp.candidates else ""
        notebook.write(self.name, task[:80], text)
        return {"agent": self.name, "result": text}
