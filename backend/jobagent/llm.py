"""
Provider-agnostic LLM client built on LangChain.
Swap models and providers via AI_PROVIDER + AI_MODEL + AI_API_KEY in .env — no code changes.

Supported providers: anthropic, openai, openrouter, gemini, mistral, groq, ollama
"""

from __future__ import annotations

from typing import Optional, Type, TypeVar

import structlog
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_exponential

from jobagent.config import get_settings

log = structlog.get_logger()
T = TypeVar("T", bound=BaseModel)


# Maps provider name → pip package name for helpful ImportError messages
_PROVIDER_PACKAGES: dict[str, str] = {
    "anthropic": "langchain-anthropic",
    "openai": "langchain-openai",
    "openrouter": "langchain-openai",
    "gemini": "langchain-google-genai",
    "mistral": "langchain-mistralai",
    "groq": "langchain-groq",
    "ollama": "langchain-ollama",
}


def _build_chat_model(settings):
    """Instantiate the right LangChain chat model for the configured provider."""
    provider = settings.ai_provider
    model = settings.ai_model
    api_key = settings.ai_api_key
    max_tokens = settings.ai_max_tokens

    try:
        if provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(model=model, api_key=api_key, max_tokens=max_tokens)

        if provider == "openai":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=model, api_key=api_key, max_tokens=max_tokens)

        if provider == "openrouter":
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=model,
                api_key=api_key,
                base_url="https://openrouter.ai/api/v1",
                max_tokens=max_tokens,
            )

        if provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model=model,
                google_api_key=api_key,
                max_output_tokens=max_tokens,
            )

        if provider == "mistral":
            from langchain_mistralai import ChatMistralAI
            return ChatMistralAI(model=model, api_key=api_key, max_tokens=max_tokens)

        if provider == "groq":
            from langchain_groq import ChatGroq
            return ChatGroq(model=model, api_key=api_key, max_tokens=max_tokens)

        if provider == "ollama":
            from langchain_ollama import ChatOllama
            base_url = settings.ai_base_url or "http://localhost:11434"
            return ChatOllama(model=model, base_url=base_url)

    except ImportError as exc:
        package = _PROVIDER_PACKAGES.get(provider, f"langchain-{provider}")
        raise ImportError(
            f"The LangChain provider package for AI_PROVIDER='{provider}' is not installed.\n"
            f"  Fix: pip install {package}\n"
            f"  Original error: {exc}"
        ) from exc

    raise ValueError(
        f"Unsupported AI_PROVIDER: {provider!r}. "
        f"Allowed values: {', '.join(_PROVIDER_PACKAGES)}"
    )


def _to_lc_messages(messages: list[dict[str, str]], system: str = "") -> list:
    """Convert OpenAI-style role/content dicts + an optional system string to LangChain messages."""
    result = []
    if system:
        result.append(SystemMessage(content=system))
    for m in messages:
        role, content = m["role"], m["content"]
        if role == "user":
            result.append(HumanMessage(content=content))
        elif role == "assistant":
            result.append(AIMessage(content=content))
        elif role == "system":
            result.append(SystemMessage(content=content))
    return result


class LLMClient:
    """Provider-agnostic async LLM client backed by LangChain."""

    def __init__(self, settings=None):
        self._settings = settings or get_settings()
        self._model = _build_chat_model(self._settings)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def complete(
        self,
        messages: list[dict[str, str]],
        system: str = "",
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
    ) -> str:
        """Complete a conversation and return the response text."""
        lc_messages = _to_lc_messages(messages, system)
        overrides: dict = {}
        if max_tokens is not None:
            overrides["max_tokens"] = max_tokens
        if temperature is not None:
            overrides["temperature"] = temperature
        model = self._model.bind(**overrides) if overrides else self._model
        response = await model.ainvoke(lc_messages)
        content = response.content
        return content if isinstance(content, str) else str(content)

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=30))
    async def structured(
        self,
        messages: list[dict[str, str]],
        schema: Type[T],
        system: str = "",
        max_tokens: Optional[int] = None,  # noqa: ARG002 — set via AI_MAX_TOKENS in .env
    ) -> T:
        """Complete and parse the response into a Pydantic model via LangChain structured output."""
        lc_messages = _to_lc_messages(messages, system)
        result = await self._model.with_structured_output(schema).ainvoke(lc_messages)
        if isinstance(result, schema):
            return result
        return schema.model_validate(result)


_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
