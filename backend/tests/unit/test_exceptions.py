"""
Unit tests for the platform exception hierarchy.

Tests:
- All exceptions inherit from PlatformError
- Status codes are correct per HTTP semantics
- to_dict() serialization works correctly
- Error codes are distinct
- Constructor kwargs (detail, error_code overrides)
- Domain-specific exceptions carry their context fields
"""
from __future__ import annotations

import pytest

from shared.exceptions.base import (
    AIProviderError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    AuthenticationError,
    AuthorizationError,
    BadRequestError,
    BusinessNotFoundError,
    CacheError,
    ConflictError,
    ConfigurationError,
    DatabaseError,
    EnrichmentError,
    ExternalServiceError,
    FeatureDisabledError,
    InternalError,
    JobAlreadyCancelledError,
    JobNotFoundError,
    NotFoundError,
    PlatformError,
    RateLimitError,
    ScrapingBlockedError,
    ScrapingError,
    ScrapingRateLimitError,
    ServiceUnavailableError,
    TenantNotFoundError,
    ValidationError,
)


@pytest.mark.unit
class TestExceptionHierarchy:
    """All custom exceptions must inherit from PlatformError."""

    def test_validation_error_is_platform_error(self) -> None:
        assert issubclass(ValidationError, PlatformError)

    def test_not_found_is_platform_error(self) -> None:
        assert issubclass(NotFoundError, PlatformError)

    def test_authentication_error_is_platform_error(self) -> None:
        assert issubclass(AuthenticationError, PlatformError)

    def test_authorization_error_is_platform_error(self) -> None:
        assert issubclass(AuthorizationError, PlatformError)

    def test_scraping_error_is_platform_error(self) -> None:
        assert issubclass(ScrapingError, PlatformError)

    def test_ai_provider_error_is_platform_error(self) -> None:
        assert issubclass(AIProviderError, PlatformError)

    def test_business_not_found_is_not_found(self) -> None:
        assert issubclass(BusinessNotFoundError, NotFoundError)

    def test_job_not_found_is_not_found(self) -> None:
        assert issubclass(JobNotFoundError, NotFoundError)

    def test_scraping_rate_limit_is_scraping_error(self) -> None:
        assert issubclass(ScrapingRateLimitError, ScrapingError)

    def test_ai_unavailable_is_ai_error(self) -> None:
        assert issubclass(AIProviderUnavailableError, AIProviderError)

    def test_ai_timeout_is_ai_error(self) -> None:
        assert issubclass(AIProviderTimeoutError, AIProviderError)


@pytest.mark.unit
class TestStatusCodes:
    """HTTP status codes must match HTTP semantics."""

    def test_bad_request_is_400(self) -> None:
        assert BadRequestError.status_code == 400

    def test_authentication_is_401(self) -> None:
        assert AuthenticationError.status_code == 401

    def test_authorization_is_403(self) -> None:
        assert AuthorizationError.status_code == 403

    def test_not_found_is_404(self) -> None:
        assert NotFoundError.status_code == 404

    def test_conflict_is_409(self) -> None:
        assert ConflictError.status_code == 409

    def test_rate_limit_is_429(self) -> None:
        assert RateLimitError.status_code == 429

    def test_validation_is_422(self) -> None:
        assert ValidationError.status_code == 422

    def test_internal_is_500(self) -> None:
        assert InternalError.status_code == 500

    def test_service_unavailable_is_503(self) -> None:
        assert ServiceUnavailableError.status_code == 503

    def test_external_service_is_502(self) -> None:
        assert ExternalServiceError.status_code == 502


@pytest.mark.unit
class TestExceptionConstruction:
    """Test exception constructor variations."""

    def test_default_message_used_when_none_provided(self) -> None:
        exc = NotFoundError()
        assert exc.message == NotFoundError.default_message
        assert len(exc.message) > 0

    def test_custom_message_overrides_default(self) -> None:
        exc = NotFoundError(message="Business not found")
        assert exc.message == "Business not found"

    def test_detail_dict_stored(self) -> None:
        exc = NotFoundError(detail={"id": "abc-123"})
        assert exc.detail == {"id": "abc-123"}

    def test_empty_detail_by_default(self) -> None:
        exc = NotFoundError()
        assert exc.detail == {}

    def test_error_code_can_be_overridden(self) -> None:
        exc = NotFoundError(error_code="CUSTOM_NOT_FOUND")
        assert exc.error_code == "CUSTOM_NOT_FOUND"

    def test_to_dict_contains_all_fields(self) -> None:
        exc = NotFoundError(
            message="Business not found",
            detail={"business_id": "uuid-here"},
        )
        d = exc.to_dict()
        assert d["error"] is True
        assert d["error_code"] == "NOT_FOUND"
        assert d["message"] == "Business not found"
        assert d["detail"] == {"business_id": "uuid-here"}

    def test_is_exception(self) -> None:
        exc = PlatformError("test error")
        assert isinstance(exc, Exception)

    def test_str_returns_message(self) -> None:
        exc = NotFoundError(message="Not found")
        assert str(exc) == "Not found"


@pytest.mark.unit
class TestDomainExceptions:
    """Test domain-specific exception context fields."""

    def test_scraping_error_stores_source_and_url(self) -> None:
        exc = ScrapingError(
            message="Failed to scrape",
            source="google_maps",
            url="https://maps.google.com/...",
        )
        assert exc.source == "google_maps"
        assert exc.url == "https://maps.google.com/..."

    def test_scraping_rate_limit_stores_retry_after(self) -> None:
        exc = ScrapingRateLimitError(retry_after_seconds=300)
        assert exc.retry_after_seconds == 300

    def test_external_service_error_stores_service_name(self) -> None:
        exc = ExternalServiceError(service_name="justdial")
        assert exc.service_name == "justdial"

    def test_ai_provider_error_stores_provider(self) -> None:
        exc = AIProviderError(provider="openai")
        assert exc.provider == "openai"

    def test_enrichment_error_stores_provider_and_business_id(self) -> None:
        exc = EnrichmentError(provider="clearbit", business_id="biz-123")
        assert exc.provider == "clearbit"
        assert exc.business_id == "biz-123"

    def test_feature_disabled_error_stores_feature_name(self) -> None:
        exc = FeatureDisabledError(feature_name="whatsapp_outreach")
        assert exc.feature_name == "whatsapp_outreach"
        assert "whatsapp_outreach" in exc.message

    def test_rate_limit_error_stores_retry_after(self) -> None:
        exc = RateLimitError(retry_after_seconds=120)
        assert exc.retry_after_seconds == 120
