"""
Shared pytest fixtures for the AI Client Intelligence Platform.

These fixtures are available to all test modules via conftest.py.
Import individual fixtures in your conftest.py as needed.

Provides:
- settings: Test PlatformSettings with overridden values
- mock_ai_provider: MockAIProvider instance
- async_client: httpx AsyncClient for API testing (M2+)
"""
from __future__ import annotations

import os
from typing import AsyncGenerator

import pytest
import pytest_asyncio

# Force test environment before any imports load settings
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://ai_platform:test_password@localhost:5433/ai_platform_test",
)
os.environ.setdefault(
    "DATABASE_SYNC_URL",
    "postgresql://ai_platform:test_password@localhost:5433/ai_platform_test",
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6380/0")
os.environ.setdefault(
    "SECRET_KEY",
    "test-secret-key-for-testing-only-do-not-use-in-production-32ch",
)
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("LOG_LEVEL", "WARNING")


@pytest.fixture(scope="session")
def settings():
    """Return test PlatformSettings with all overrides applied."""
    from shared.config.base import PlatformSettings, get_platform_settings

    get_platform_settings.cache_clear()
    test_settings = PlatformSettings()
    yield test_settings
    get_platform_settings.cache_clear()


@pytest.fixture
def mock_ai_provider():
    """Return a fresh MockAIProvider instance."""
    from shared.ai.providers.mock import MockAIProvider

    provider = MockAIProvider()
    yield provider
    provider.reset()


@pytest.fixture
def failing_ai_provider():
    """Return a MockAIProvider configured to always fail."""
    from shared.ai.providers.mock import MockAIProvider

    provider = MockAIProvider(should_fail=True, fail_message="Test-induced AI failure")
    yield provider
