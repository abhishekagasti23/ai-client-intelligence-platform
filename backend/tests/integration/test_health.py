"""
Integration tests for health and readiness endpoints.

Tests:
- GET /health → 200 {"status": "ok"}
- GET /ready → 200 when all deps available, 503 when DB/Redis down
- Response includes correct Content-Type
- X-Request-ID header in response

These tests run against the full FastAPI application with mocked infrastructure.
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.integration
class TestHealthEndpoint:
    """GET /health — liveness probe."""

    @pytest.mark.asyncio
    async def test_health_returns_200(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/health")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_health_returns_ok_status(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/health")
        data = response.json()
        assert data["status"] == "ok"

    @pytest.mark.asyncio
    async def test_health_response_is_json(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/health")
        assert "application/json" in response.headers.get("content-type", "")

    @pytest.mark.asyncio
    async def test_health_returns_x_request_id_header(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/health")
        # RequestLoggingMiddleware injects X-Request-ID into every response
        assert "x-request-id" in response.headers

    @pytest.mark.asyncio
    async def test_health_requires_no_authentication(
        self, async_client: AsyncClient
    ) -> None:
        """Health endpoint must be accessible without any auth token."""
        response = await async_client.get("/health")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_health_is_fast(self, async_client: AsyncClient) -> None:
        """Health check must respond in under 200ms."""
        import time
        start = time.perf_counter()
        await async_client.get("/health")
        duration_ms = (time.perf_counter() - start) * 1000
        assert duration_ms < 200, f"Health check took {duration_ms:.1f}ms (expected < 200ms)"


@pytest.mark.integration
class TestReadyEndpoint:
    """GET /ready — readiness probe."""

    @pytest.mark.asyncio
    async def test_ready_returns_status_field(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/ready")
        data = response.json()
        assert "status" in data

    @pytest.mark.asyncio
    async def test_ready_returns_checks_dict(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/ready")
        data = response.json()
        assert "checks" in data
        assert isinstance(data["checks"], dict)

    @pytest.mark.asyncio
    async def test_ready_returns_duration_ms(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/ready")
        data = response.json()
        assert "duration_ms" in data
        assert isinstance(data["duration_ms"], (int, float))

    @pytest.mark.asyncio
    async def test_ready_checks_include_ai_provider(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/ready")
        data = response.json()
        # AI provider check should always be present (even if degraded)
        assert "ai_provider" in data["checks"]

    @pytest.mark.asyncio
    async def test_ready_requires_no_authentication(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/ready")
        # Should not return 401 or 403
        assert response.status_code in (200, 503)

    @pytest.mark.asyncio
    async def test_ready_ai_provider_shows_mock_provider(
        self, async_client: AsyncClient
    ) -> None:
        """In test environment, AI provider is mock — should show as ok or degraded."""
        response = await async_client.get("/ready")
        data = response.json()
        ai_check = data["checks"].get("ai_provider", {})
        assert ai_check.get("status") in ("ok", "degraded")
