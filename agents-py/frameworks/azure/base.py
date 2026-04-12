"""Semantic Kernel base for Azure specialist agents."""
from __future__ import annotations
import os, asyncio
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior
from semantic_kernel.contents import ChatHistory
from semantic_kernel.connectors.ai.open_ai.prompt_execution_settings.azure_chat_prompt_execution_settings import (
    AzureChatPromptExecutionSettings,
)
from notes import notebook


class AzureSpecialistAgent:
    name: str = "azure_base"
    system: str = "You are a specialist Azure DevOps agent."
    plugin = None  # subclass sets a kernel plugin instance

    def __init__(self):
        self.kernel = Kernel()
        self.kernel.add_service(AzureChatCompletion(
            deployment_name=os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o"),
            endpoint=os.environ.get("AZURE_OPENAI_ENDPOINT", ""),
            api_key=os.environ.get("AZURE_OPENAI_KEY", ""),
        ))
        if self.plugin is not None:
            self.kernel.add_plugin(self.plugin, plugin_name=self.name)

    async def _run(self, task: str) -> str:
        chat = self.kernel.get_service()
        history = ChatHistory()
        history.add_system_message(self.system)
        history.add_user_message(task)
        settings = AzureChatPromptExecutionSettings(
            function_choice_behavior=FunctionChoiceBehavior.Auto(),
        )
        result = await chat.get_chat_message_content(
            chat_history=history, settings=settings, kernel=self.kernel,
        )
        return str(result)

    def run(self, task: str, context: dict | None = None) -> dict:
        prompt = task if not context else f"{task}\n\nContext: {context}"
        text = asyncio.run(self._run(prompt))
        notebook.write(self.name, task[:80], text)
        return {"agent": self.name, "result": text}
