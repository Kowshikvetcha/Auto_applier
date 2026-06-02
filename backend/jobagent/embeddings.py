"""
Embedding client — local sentence-transformers (default) or hosted API.
"""

from __future__ import annotations

from typing import Optional

import structlog

from jobagent.config import get_settings

log = structlog.get_logger()


class EmbeddingClient:
    def __init__(self, settings=None):
        self._settings = settings or get_settings()
        self._model = None

    def _get_local_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise ImportError(
                    "sentence-transformers is not installed — required for local embeddings.\n"
                    "  Fix: pip install sentence-transformers\n"
                    "  Or switch to hosted embeddings: set EMBEDDINGS_PROVIDER=openai in .env"
                ) from exc
            log.info("embeddings.loading_model", model=self._settings.embeddings_model)
            self._model = SentenceTransformer(self._settings.embeddings_model)
        return self._model

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts and return vectors."""
        provider = self._settings.embeddings_provider
        if provider == "local":
            return await self._embed_local(texts)
        elif provider == "openai":
            return await self._embed_openai(texts)
        else:
            raise ValueError(
                f"Unknown EMBEDDINGS_PROVIDER: {provider!r}. "
                "Allowed values: 'local', 'openai'."
            )

    async def embed_one(self, text: str) -> list[float]:
        results = await self.embed([text])
        return results[0]

    async def _embed_local(self, texts: list[str]) -> list[list[float]]:
        import asyncio
        model = self._get_local_model()
        loop = asyncio.get_event_loop()
        # Run in executor to avoid blocking event loop
        embeddings = await loop.run_in_executor(None, model.encode, texts)
        return [e.tolist() for e in embeddings]

    async def _embed_openai(self, texts: list[str]) -> list[list[float]]:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self._settings.embeddings_api_key or self._settings.ai_api_key)
        response = await client.embeddings.create(
            input=texts,
            model=self._settings.embeddings_model,
        )
        return [item.embedding for item in response.data]

    @staticmethod
    def cosine_similarity(a: list[float], b: list[float]) -> float:
        import math
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)


_client: Optional[EmbeddingClient] = None


def get_embedding_client() -> EmbeddingClient:
    global _client
    if _client is None:
        _client = EmbeddingClient()
    return _client
