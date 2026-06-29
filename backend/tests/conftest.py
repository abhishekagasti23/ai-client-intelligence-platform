"""
Pytest configuration and fixtures for the AI Client Intelligence Platform backend.

Provides:
- settings: Test BackendSettings
- app: FastAPI test application instance
- async_client: httpx AsyncClient for API endpoint testing
- db_session: Isolated async database session per test
- mock_ai_provider: Deterministic mock AI provider
- auth_headers: JWT Bearer token headers for test users

Test database: ai_platform_test (separate from dev DB)
Test isolation: Each integration test runs in a transaction that is rolled back.
"""
from __future__ import annotations

import os
import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from asgi_lifespan import LifespanManager

# Set test environment BEFORE any imports that load settings
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = (
    "postgresql+asyncpg://ai_platform:test_password@localhost:5433/ai_platform_test"
)
os.environ["DATABASE_SYNC_URL"] = (
    "postgresql://ai_platform:test_password@localhost:5433/ai_platform_test"
)
os.environ["REDIS_URL"] = "redis://localhost:6380/0"
os.environ["SECRET_KEY"] = (
    "test-secret-key-for-testing-only-do-not-use-in-production-32ch"
)
os.environ["AI_PROVIDER"] = "mock"
os.environ["LOG_LEVEL"] = "WARNING"
os.environ["LOG_FORMAT"] = "console"


@pytest.fixture(scope="session")
def settings():
    """Return test BackendSettings."""
    from backend.app.core.config import BackendSettings, get_backend_settings
    get_backend_settings.cache_clear()
    s = BackendSettings()
    yield s
    get_backend_settings.cache_clear()


@pytest.fixture(scope="session")
def app(settings):
    """Return configured test FastAPI application."""
    from backend.app.main import create_app
    return create_app(settings=settings)


@pytest_asyncio.fixture
async def async_client(app) -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client bound to the test FastAPI application."""

    async with LifespanManager(app):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            yield client

@pytest.fixture
def mock_ai_provider():
    """Return a fresh MockAIProvider."""
    from shared.ai.providers.mock import MockAIProvider
    provider = MockAIProvider()
    yield provider
    provider.reset()


@pytest.fixture
def sample_user_id() -> uuid.UUID:
    """Return a fixed user UUID for tests."""
    return uuid.UUID("11111111-1111-1111-1111-111111111111")


@pytest.fixture
def sample_tenant_id() -> uuid.UUID:
    """Return the default tenant UUID."""
    return uuid.UUID("00000000-0000-0000-0000-000000000001")


@pytest.fixture
def admin_auth_headers(settings, sample_user_id, sample_tenant_id) -> dict[str, str]:
    """Return Authorization headers with an admin JWT token."""
    from shared.security.jwt import create_access_token
    token = create_access_token(
        user_id=str(sample_user_id),
        tenant_id=str(sample_tenant_id),
        roles=["admin"],
        secret_key=settings.secret_key,
        algorithm=settings.jwt_algorithm,
        expire_minutes=60,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def operator_auth_headers(settings, sample_user_id, sample_tenant_id) -> dict[str, str]:
    """Return Authorization headers with an operator JWT token."""
    from shared.security.jwt import create_access_token
    token = create_access_token(
        user_id=str(sample_user_id),
        tenant_id=str(sample_tenant_id),
        roles=["operator"],
        secret_key=settings.secret_key,
        algorithm=settings.jwt_algorithm,
        expire_minutes=60,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def viewer_auth_headers(settings, sample_user_id, sample_tenant_id) -> dict[str, str]:
    """Return Authorization headers with a viewer JWT token."""
    from shared.security.jwt import create_access_token
    token = create_access_token(
        user_id=str(sample_user_id),
        tenant_id=str(sample_tenant_id),
        roles=["viewer"],
        secret_key=settings.secret_key,
        algorithm=settings.jwt_algorithm,
        expire_minutes=60,
    )
    return {"Authorization": f"Bearer {token}"}
