"""
Local AI provider for the AI Client Intelligence Platform.

Supports two local LLM backends:
1. GPT4All — downloads and runs GGUF models locally (primary, SPEP §5)
2. LM Studio — OpenAI-compatible local HTTP server (alternative)

Selection: If a GGUF model file is found at model_path/model_name, uses GPT4All.
Otherwise, falls back to LM Studio HTTP endpoint.

No API key required. Zero external cost. SPEP mandate: prove the business first.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from shared.ai.base import (
    CompletionRequest,
    CompletionResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    LLMProvider,
)
from shared.exceptions.base import (
    AIProviderError,
    AIProviderUnavailableError,
    ConfigurationError,
)

logger = logging.getLogger(__name__)


class LocalAIProvider(LLMProvider):
    """
    Local LLM provider using GPT4All or LM Studio.

    Lazily initialises the model on first use to avoid blocking startup.
    Health check returns False if no model is found (degrades gracefully).
    """

    def __init__(
        self,
        model_path: str = "./models",
        model_name: str = "mistral-7b-instruct-v0.1.Q4_0.gguf",
        max_tokens: int = 2048,
        temperature: float = 0.1,
        lm_studio_base_url: str = "http://localhost:1234/v1",
    ) -> None:
        self._model_path = Path(model_path)
        self._model_name = model_name
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._lm_studio_base_url = lm_studio_base_url
        self._gpt4all_model: object | None = None
        self._use_lm_studio = False
        self._initialised = False

    @property
    def provider_name(self) -> str:
        return "local"

    @property
    def model_name(self) -> str:
        return self._model_name

    def _get_model_file_path(self) -> Path | None:
        """Return path to GGUF model file if it exists."""
        model_file = self._model_path / self._model_name
        if model_file.exists():
            return model_file
        return None

    def _initialise(self) -> None:
        """Lazily initialise the local model backend."""
        if self._initialised:
            return

        model_file = self._get_model_file_path()

        if model_file is not None:
            # Try GPT4All first
            try:
                import gpt4all  # type: ignore[import]
                logger.info(
                    "Loading GPT4All model",
                    model_file=str(model_file),
                )
                self._gpt4all_model = gpt4all.GPT4All(
                    model_name=str(model_file),
                    allow_download=False,
                )
                self._use_lm_studio = False
                self._initialised = True
                logger.info("GPT4All model loaded successfully")
                return
            except ImportError:
                logger.warning(
                    "gpt4all package not installed; falling back to LM Studio"
                )
            except Exception as exc:
                logger.warning(
                    "GPT4All model load failed; falling back to LM Studio",
                    error=str(exc),
                )

        # Fall back to LM Studio HTTP endpoint
        logger.info(
            "Using LM Studio HTTP endpoint",
            base_url=self._lm_studio_base_url,
        )
        self._use_lm_studio = True
        self._initialised = True

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Generate a completion using the local model."""
        self._initialise()

        if self._use_lm_studio:
            return await self._complete_via_lm_studio(request)
        return await self._complete_via_gpt4all(request)

    async def _complete_via_gpt4all(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        """Generate completion using GPT4All."""
        if self._gpt4all_model is None:
            raise AIProviderUnavailableError(
                message="GPT4All model is not loaded",
                provider="local",
            )
        try:
            import asyncio

            full_prompt = request.prompt
            if request.system_prompt:
                full_prompt = f"### System:\n{request.system_prompt}\n\n### User:\n{request.prompt}\n\n### Assistant:"

            # GPT4All is synchronous — run in executor to avoid blocking event loop
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: self._gpt4all_model.generate(  # type: ignore[union-attr]
                    prompt=full_prompt,
                    max_tokens=request.max_tokens,
                    temp=request.temperature,
                ),
            )

            return CompletionResponse(
                text=result.strip() if isinstance(result, str) else str(result),
                model=self._model_name,
                provider=self.provider_name,
                finish_reason="stop",
            )
        except Exception as exc:
            raise AIProviderError(
                message=f"GPT4All generation failed: {exc}",
                provider="local",
            ) from exc

    async def _complete_via_lm_studio(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        """Generate completion via LM Studio OpenAI-compatible HTTP API."""
        try:
            import httpx

            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.append({"role": "user", "content": request.prompt})

            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self._lm_studio_base_url}/chat/completions",
                    json={
                        "model": self._model_name,
                        "messages": messages,
                        "max_tokens": request.max_tokens,
                        "temperature": request.temperature,
                        "stop": request.stop_sequences or None,
                    },
                )
                response.raise_for_status()
                data = response.json()

            choice = data["choices"][0]
            usage = data.get("usage", {})

            return CompletionResponse(
                text=choice["message"]["content"].strip(),
                model=data.get("model", self._model_name),
                provider=self.provider_name,
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
                total_tokens=usage.get("total_tokens", 0),
                finish_reason=choice.get("finish_reason", "stop"),
            )
        except Exception as exc:
            raise AIProviderUnavailableError(
                message=f"LM Studio endpoint unavailable: {exc}",
                provider="local",
            ) from exc

    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """
        Generate an embedding using a local sentence-transformer model.

        Falls back to a simple hash-based embedding if sentence-transformers
        is not installed (degraded mode).
        """
        try:
            import asyncio
            from sentence_transformers import SentenceTransformer  # type: ignore[import]

            model = SentenceTransformer("all-MiniLM-L6-v2")
            loop = asyncio.get_event_loop()
            embedding_array = await loop.run_in_executor(
                None, lambda: model.encode(request.text)
            )
            embedding = embedding_array.tolist()

            return EmbeddingResponse(
                embedding=embedding,
                model="all-MiniLM-L6-v2",
                provider=self.provider_name,
                dimensions=len(embedding),
            )
        except ImportError:
            logger.warning(
                "sentence-transformers not installed; using fallback hash embedding"
            )
            # Fallback: deterministic hash embedding (not semantically meaningful)
            import hashlib
            text_hash = hashlib.sha256(request.text.encode()).digest()
            embedding = [((b / 127.5) - 1.0) for b in text_hash * 12][:384]
            return EmbeddingResponse(
                embedding=embedding,
                model="hash-fallback",
                provider=self.provider_name,
                dimensions=384,
            )

    async def health_check(self) -> bool:
        """Return True if a local model is available."""
        model_file = self._get_model_file_path()
        if model_file:
            return True
        # Check LM Studio
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self._lm_studio_base_url}/models")
                return resp.status_code == 200
        except Exception:
            return False
