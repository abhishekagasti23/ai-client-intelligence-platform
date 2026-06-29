"""
OpenAI-compatible API provider for the AI Client Intelligence Platform.

Supports both OpenAI's API and any OpenAI-compatible endpoint
(e.g., Together AI, Groq, Perplexity, local vLLM).

Configured via:
  OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL, OPENAI_MAX_TOKENS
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


class OpenAIProvider(LLMProvider):
    """OpenAI API provider (or any OpenAI-compatible endpoint)."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        max_tokens: int = 2048,
        embedding_model: str = "text-embedding-3-small",
    ) -> None:
        if not api_key:
            raise ConfigurationError(
                message="OPENAI_API_KEY is required when using the openai provider",
                error_code="MISSING_OPENAI_API_KEY",
            )
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._max_tokens = max_tokens
        self._embedding_model = embedding_model

    @property
    def provider_name(self) -> str:
        return "openai"

    @property
    def model_name(self) -> str:
        return self._model

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Generate a completion via the OpenAI API."""
        import httpx

        messages = []
        if request.system_prompt:
            messages.append({"role": "system", "content": request.system_prompt})
        messages.append({"role": "user", "content": request.prompt})

        payload = {
            "model": self._model,
            "messages": messages,
            "max_tokens": request.max_tokens or self._max_tokens,
            "temperature": request.temperature,
        }
        if request.stop_sequences:
            payload["stop"] = request.stop_sequences

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=5.0),
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
            ) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    json=payload,
                )

            if response.status_code == 429:
                raise AIProviderError(
                    message="OpenAI rate limit exceeded",
                    provider="openai",
                    error_code="OPENAI_RATE_LIMIT",
                )
            response.raise_for_status()
            data = response.json()

        except httpx.TimeoutException as exc:
            raise AIProviderTimeoutError(
                message="OpenAI API request timed out",
                provider="openai",
            ) from exc
        except httpx.ConnectError as exc:
            raise AIProviderUnavailableError(
                message="Cannot connect to OpenAI API",
                provider="openai",
            ) from exc
        except AIProviderError:
            raise
        except Exception as exc:
            raise AIProviderError(
                message=f"OpenAI API error: {exc}",
                provider="openai",
            ) from exc

        choice = data["choices"][0]
        usage = data.get("usage", {})

        return CompletionResponse(
            text=choice["message"]["content"].strip(),
            model=data.get("model", self._model),
            provider=self.provider_name,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
            finish_reason=choice.get("finish_reason", "stop"),
        )

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """Generate an embedding via the OpenAI embeddings API."""
        import httpx

        model = request.model or self._embedding_model
        try:
            async with httpx.AsyncClient(
                timeout=30.0,
                headers={"Authorization": f"Bearer {self._api_key}"},
            ) as client:
                response = await client.post(
                    f"{self._base_url}/embeddings",
                    json={"model": model, "input": request.text},
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            raise AIProviderError(
                message=f"OpenAI embedding error: {exc}",
                provider="openai",
            ) from exc

        embedding = data["data"][0]["embedding"]
        return EmbeddingResponse(
            embedding=embedding,
            model=model,
            provider=self.provider_name,
            dimensions=len(embedding),
        )

    async def health_check(self) -> bool:
        """Check OpenAI API reachability."""
        import httpx
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    f"{self._base_url}/models",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                )
                return resp.status_code == 200
        except Exception:
            return False
