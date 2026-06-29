"""
Anthropic Claude provider for the AI Client Intelligence Platform.

Configured via: ANTHROPIC_API_KEY, ANTHROPIC_MODEL, ANTHROPIC_MAX_TOKENS

Note: Anthropic does not provide an embeddings API.
When using the Anthropic provider, embedding requests fall back to
a local sentence-transformer model.
"""
from __future__ import annotations

import logging

from shared.ai.base import (
    CompletionRequest,
    CompletionResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    LLMProvider,
)
from shared.exceptions.base import (
    AIProviderError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    ConfigurationError,
)

logger = logging.getLogger(__name__)

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"


class AnthropicProvider(LLMProvider):
    """Anthropic Claude API provider."""

    def __init__(
        self,
        api_key: str,
        model: str = "claude-3-haiku-20240307",
        max_tokens: int = 2048,
    ) -> None:
        if not api_key:
            raise ConfigurationError(
                message="ANTHROPIC_API_KEY is required when using the anthropic provider",
                error_code="MISSING_ANTHROPIC_API_KEY",
            )
        self._api_key = api_key
        self._model = model
        self._max_tokens = max_tokens

    @property
    def provider_name(self) -> str:
        return "anthropic"

    @property
    def model_name(self) -> str:
        return self._model

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Generate a completion via Anthropic's Messages API."""
        import httpx

        payload: dict = {
            "model": self._model,
            "max_tokens": request.max_tokens or self._max_tokens,
            "messages": [{"role": "user", "content": request.prompt}],
        }
        if request.system_prompt:
            payload["system"] = request.system_prompt
        if request.stop_sequences:
            payload["stop_sequences"] = request.stop_sequences
        if request.temperature is not None:
            payload["temperature"] = request.temperature

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=5.0),
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": ANTHROPIC_VERSION,
                    "content-type": "application/json",
                },
            ) as client:
                response = await client.post(ANTHROPIC_API_URL, json=payload)

            if response.status_code == 429:
                raise AIProviderError(
                    message="Anthropic rate limit exceeded",
                    provider="anthropic",
                    error_code="ANTHROPIC_RATE_LIMIT",
                )
            response.raise_for_status()
            data = response.json()

        except httpx.TimeoutException as exc:
            raise AIProviderTimeoutError(
                message="Anthropic API request timed out",
                provider="anthropic",
            ) from exc
        except httpx.ConnectError as exc:
            raise AIProviderUnavailableError(
                message="Cannot connect to Anthropic API",
                provider="anthropic",
            ) from exc
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                message=f"Anthropic API error: {exc}",
                provider="anthropic",
            ) from exc

        content_block = data["content"][0]
        usage = data.get("usage", {})

        return CompletionResponse(
            text=content_block["text"].strip(),
            model=data.get("model", self._model),
            provider=self.provider_name,
            prompt_tokens=usage.get("input_tokens", 0),
            completion_tokens=usage.get("output_tokens", 0),
            total_tokens=usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
            finish_reason=data.get("stop_reason", "stop"),
        )

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """
        Anthropic does not provide embeddings.
        Fall back to local sentence-transformers.
        """
        logger.debug("Anthropic provider falling back to local embeddings")
        try:
            import asyncio
            from sentence_transformers import SentenceTransformer  # type: ignore[import]

            model = SentenceTransformer("all-MiniLM-L6-v2")
            loop = asyncio.get_event_loop()
            arr = await loop.run_in_executor(None, lambda: model.encode(request.text))
            embedding = arr.tolist()
            return EmbeddingResponse(
                embedding=embedding,
                model="all-MiniLM-L6-v2",
                provider="local-fallback",
                dimensions=len(embedding),
            )
        except ImportError:
            import hashlib
            h = hashlib.sha256(request.text.encode()).digest()
            embedding = [((b / 127.5) - 1.0) for b in h * 12][:384]
            return EmbeddingResponse(
                embedding=embedding,
                model="hash-fallback",
                provider="local-fallback",
                dimensions=384,
            )

    async def health_check(self) -> bool:
        """Check Anthropic API reachability."""
        import httpx
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    "https://api.anthropic.com/v1/models",
                    headers={
                        "x-api-key": self._api_key,
                        "anthropic-version": ANTHROPIC_VERSION,
                    },
                )
                return resp.status_code == 200
        except Exception:
            return False
