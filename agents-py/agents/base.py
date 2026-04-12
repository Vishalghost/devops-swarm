"""Strands-based specialist agent. Subclasses declare system prompt + @tool funcs."""
from __future__ import annotations
from strands import Agent
from llm import get_model
from notes import notebook

class SpecialistAgent:
    name: str = "base"
    system: str = "You are a specialist DevOps agent."
    tools: list = []

    def __init__(self):
        self.agent = Agent(
            model=get_model(),
            system_prompt=self.system,
            tools=self.tools,
        )

    def run(self, task: str, context: dict | None = None) -> dict:
        prompt = task if not context else f"{task}\n\nContext: {context}"
        result = self.agent(prompt)
        text = str(result)
        notebook.write(self.name, task[:80], text)
        return {"agent": self.name, "result": text}
