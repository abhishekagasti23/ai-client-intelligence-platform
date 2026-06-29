"""
LLM provider abstraction for the AI Client Intelligence Platform.

Implements IGF §2.10 Cloud Agnosticism and SPEP §5 AI Strategy.

All AI provider code depends only on this interface.
Concrete implementations (local, openai, anthropic, mock) are in providers/.
The factory selects the provider from configuration.

Usage:
    provider = get_ai_provider(settings)
    response = await provider.complete(
        CompletionRequest(
            prompt="Analyze this business...",
            max_tokens=500,
            temperature=0.1,
        )
    )
    print(response.text)
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class CompletionRequest:
    """
    A request to an LLM provider for text completion.

    All providers receive the same request format.
    Provider-specific parameters go in `extra_params`.
    """

    prompt: str
    max_tokens: int = 1024
    temperature: float = 0.1
    system_prompt: str | None = None
    stop_sequences: list[str] = field(default_factory=list)
    extra_params: dict[str, Any] = field(default_factory=dict)


@dataclass
class CompletionResponse:
    """
    A response from an LLM provider.

    All providers return the same response format.
    Provider-specific metadata goes in `metadata`.
    """

    text: str
    model: str
    provider: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    finish_reason: str = "stop"
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_truncated(self) -> bool:
        """Return True if the response was truncated (finish_reason = length)."""
        return self.finish_reason == "length"


@dataclass
class EmbeddingRequest:
    """A request to generate a vector embedding."""

    text: str
    model: str | None = None


@dataclass
class EmbeddingResponse:
    """A response containing a vector embedding."""

    embedding: list[float]
    model: str
    provider: str
    dimensions: int = 0

    def __post_init__(self) -> None:
        if not self.dimensions:
            self.dimensions = len(self.embedding)


class LLMProvider(ABC):
    """
    Abstract LLM provider interface.

    All concrete providers implement this protocol.
    The interface is stable — changing providers requires no changes
    in calling code (IGF §2.10).
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Human-readable provider name (e.g., 'local', 'openai', 'anthropic')."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Model identifier used by this provider."""
        ...

    @abstractmethod
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """
        Generate a text completion.

        Args:
            request: Completion parameters

        Returns:
            CompletionResponse with generated text

        Raises:
            AIProviderError: If the provider returns an error
            AIProviderUnavailableError: If the provider is not reachable
            AIProviderTimeoutError: If the request times out
        """
        ...

    @abstractmethod
    async def embed(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """
        Generate a vector embedding.

        Args:
            request: Embedding parameters

        Returns:
            EmbeddingResponse with the embedding vector

        Raises:
            AIProviderError: If the provider returns an error
        """
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """
        Check if the provider is available.

        Returns:
            True if the provider is healthy, False otherwise
        """
        ...
