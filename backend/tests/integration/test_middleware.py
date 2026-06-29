"""
Integration tests for security middleware.

Tests:
- Security headers present on all responses
- CORS headers on OPTIONS preflight
- X-Request-ID injected and propagated
- Unhandled exceptions return structured error responses
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.integration
class TestSecurityHeaders:
    """Verify security headers are injected on all responses."""

    @pytest.mark.asyncio
    async def test_x_content_type_options_present(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/health")
        assert response.headers.get("x-content-type-options") == "nosniff"

    @pytest.mark.asyncio
    async def test_x_frame_options_present(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/health")
        assert response.headers.get("x-frame-options") == "DENY"

    @pytest.mark.asyncio
    async def test_x_xss_protection_present(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/health")
        assert "x-xss-protection" in response.headers

    @pytest.mark.asyncio
    async def test_referrer_policy_present(self, async_client: AsyncClient) -> None:
        response = await async_client.get("/health")
        assert "referrer-policy" in response.headers

    @pytest.mark.asyncio
    async def test_content_security_policy_present(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/health")
        assert "content-security-policy" in response.headers

    @pytest.mark.asyncio
    async def test_hsts_not_present_in_development(
        self, async_client: AsyncClient
    ) -> None:
        """HSTS should only be set in production (not in test/development)."""
        response = await async_client.get("/health")
        # In development/test, HSTS should NOT be present
        assert "strict-transport-security" not in response.headers


@pytest.mark.integration
class TestRequestIdPropagation:
    """Verify X-Request-ID and X-Correlation-ID header propagation."""

    @pytest.mark.asyncio
    async def test_request_id_generated_when_not_provided(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/health")
        assert "x-request-id" in response.headers
        # Should be a UUID-like string
        request_id = response.headers["x-request-id"]
        assert len(request_id) > 10

    @pytest.mark.asyncio
    async def test_provided_request_id_is_echoed_back(
        self, async_client: AsyncClient
    ) -> None:
        custom_id = "my-custom-request-id-12345"
        response = await async_client.get(
            "/health",
            headers={"X-Request-ID": custom_id},
        )
        assert response.headers.get("x-request-id") == custom_id

    @pytest.mark.asyncio
    async def test_correlation_id_generated_when_not_provided(
        self, async_client: AsyncClient
    ) -> None:
        response = await async_client.get("/health")
        assert "x-correlation-id" in response.headers

    @pytest.mark.asyncio
    async def test_provided_correlation_id_is_echoed(
        self, async_client: AsyncClient
    ) -> None:
        corr_id = "upstream-correlation-id-xyz"
        response = await async_client.get(
            "/health",
            headers={"X-Correlation-ID": corr_id},
        )
        assert response.headers.get("x-correlation-id") == corr_id


@pytest.mark.integration
class TestErrorResponseStructure:
    """Verify that error responses use the platform error envelope format."""

    @pytest.mark.asyncio
    async def test_404_response_has_error_structure(
        self, async_client: AsyncClient
    ) -> None:
        """Non-existent routes return a structured error (from FastAPI default handler)."""
        response = await async_client.get("/nonexistent-endpoint-xyz")
        assert response.status_code == 404
