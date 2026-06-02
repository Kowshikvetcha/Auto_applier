"""
Provider-agnostic LLM client.
Supports Anthropic (default), OpenAI, OpenRouter.
Keep provider quirks isolated here.
"""

from __future__ import annotations

import json
from typing import Any, Optional, Type, TypeVar

import structlog
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from jobagent.config import get_settings

log = structlog.get_logger()
T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Provider-agnostic LLM client with structured output support."""

    def __init__(self, settings=None):
        self._settings = settings or get_settings()

    async def complete(
        self,
        messages: list[dict[str, str]],
        system: str = "",
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Complete a conversation and return text."""
        provider = self._settings.ai_provider
        if provider == "anthropic":
            return await self._anthropic_complete(messages, system, max_tokens, temperature)
        elif provider == "openai":
            return await self._openai_complete(messages, system, max_tokens, temperature)
        else:
            raise ValueError(f"Unknown provider: {provider}")

    async def structured(
        self,
        messages: list[dict[str, str]],
        schema: Type[T],
        system: str = "",
        max_tokens: Optional[int] = None,
    ) -> T:
        """Complete and parse JSON output into a Pydantic model."""
        schema_str = json.dumps(schema.model_json_schema(), indent=2)
        full_system = f"{system}\n\nRespond ONLY with valid JSON matching this schema:\n{schema_str}"

        text = await self.complete(messages, system=full_system, max_tokens=max_tokens)

        # Extract JSON from possible markdown fences
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])

        try:
            data = json.loads(text)
            return schema.model_validate(data)
        except Exception as e:
            log.warning("llm.parse_error", error=str(e), text=text[:200])
            raise ValueError(f"LLM returned invalid JSON: {e}") from e

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def _anthropic_complete(
        self,
        messages: list[dict[str, str]],
        system: str,
        max_tokens: Optional[int],
        temperature: Optional[float],
    ) -> str:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=self._settings.ai_api_key)
        model = self._settings.ai_model
        mtokens = max_tokens or self._settings.ai_max_tokens

        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": mtokens,
            "messages": messages,
        }
        if system:
            kwargs["system"] = system

        # Opus 4.7+ / 4.8+ don't accept temperature/top_p/top_k
        _no_temp_models = ("claude-opus-4-7", "claude-opus-4-8")
        is_no_temp = any(nm in model for nm in _no_temp_models)

        if temperature is not None and not is_no_temp:
            kwargs["temperature"] = temperature

        response = await client.messages.create(**kwargs)
        return response.content[0].text

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def _openai_complete(
        self,
        messages: list[dict[str, str]],
        system: str,
        max_tokens: Optional[int],
        temperature: Optional[float],
    ) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self._settings.ai_api_key)
        all_messages = []
        if system:
            all_messages.append({"role": "system", "content": system})
        all_messages.extend(messages)

        kwargs: dict[str, Any] = {
            "model": self._settings.ai_model,
            "messages": all_messages,
            "max_tokens": max_tokens or self._settings.ai_max_tokens,
        }
        if temperature is not None:
            kwargs["temperature"] = temperature

        response = await client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""


# Singleton instance (lazy)
_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
