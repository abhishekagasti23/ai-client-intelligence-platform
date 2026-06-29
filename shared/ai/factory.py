"""
AI provider factory for the AI Client Intelligence Platform.

Selects and instantiates the correct LLM provider based on configuration.
Called once at application startup; the resulting provider is injected
via FastAPI's dependency injection system.

Provider selection order (from settings.ai_provider):
  local     → GPT4All / LM Studio local provider (default, zero cost)
  openai    → OpenAI API or compatible (optional)
  anthropic → Anthropic Claude API (optional)
  mock      → Deterministic mock provider (tests only)
"""
from __future__ import annotations

import logging

from shared.ai.base import LLMProvider
from shared.config.base import AIProvider, PlatformSettings

logger = logging.getLogger(__name__)


def create_ai_provider(settings: PlatformSettings) -> LLMProvider:
    """
    Create and return the configured LLM provider.

    Args:
        settings: Platform settings (reads ai_provider and related fields)

    Returns:
        Concrete LLMProvider implementation

    Raises:
        ConfigurationError: If the provider is unknown or misconfigured
    """
    provider_name = settings.ai_provider
    logger.info("Initialising AI provider", provider=provider_name)

    if provider_name == AIProvider.MOCK:
        from shared.ai.providers.mock import MockAIProvider
        provider = MockAIProvider()

    elif provider_name == AIProvider.LOCAL:
        from shared.ai.providers.local import LocalAIProvider
        provider = LocalAIProvider(
            model_path=settings.local_ai_model_path,
            model_name=settings.local_ai_model_name,
            max_tokens=settings.local_ai_max_tokens,
            temperature=settings.local_ai_temperature,
        )

    elif provider_name == AIProvider.OPENAI:
        from shared.ai.providers.openai import OpenAIProvider
        provider = OpenAIProvider(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model=settings.openai_model,
            max_tokens=settings.openai_max_tokens,
        )

    elif provider_name == AIProvider.ANTHROPIC:
        from shared.ai.providers.anthropic import AnthropicProvider
        provider = AnthropicProvider(
            api_key=settings.anthropic_api_key,
            model=settings.anthropic_model,
            max_tokens=settings.anthropic_max_tokens,
        )

    else:
        from shared.exceptions.base import ConfigurationError
        raise ConfigurationError(
            message=f"Unknown AI provider: {provider_name!r}. "
            "Valid options: local, openai, anthropic, mock",
            error_code="UNKNOWN_AI_PROVIDER",
        )

    logger.info(
        "AI provider initialised",
        provider=provider.provider_name,
        model=provider.model_name,
    )
    return provider
