"""Strands model factory. Swap providers via LLM_PROVIDER env var.

Strands natively supports BedrockModel / AnthropicModel. For Groq we use the
LiteLLM adapter (OpenAI-compatible endpoint). Same call site for all three."""
from __future__ import annotations
import os

def get_model():
    provider = os.environ.get("LLM_PROVIDER", "groq").lower()

    if provider == "bedrock":
        from strands.models import BedrockModel
        return BedrockModel(
            model_id=os.environ.get("BEDROCK_MODEL", "anthropic.claude-3-5-sonnet-20241022-v2:0"),
            region_name=os.environ.get("AWS_REGION", "us-east-1"),
        )

    if provider == "anthropic":
        from strands.models.anthropic import AnthropicModel
        return AnthropicModel(
            model_id=os.environ.get("ANTHROPIC_MODEL", "claude-opus-4-6"),
            max_tokens=4096,
        )

    # groq (default) — via LiteLLM's OpenAI-compatible adapter
    from strands.models.litellm import LiteLLMModel
    return LiteLLMModel(
        model_id="groq/" + os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
        params={"api_key": os.environ.get("GROQ_API_KEY", "")},
    )
