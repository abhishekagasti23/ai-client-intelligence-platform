"""
Full exception hierarchy for the AI Client Intelligence Platform.

Implements IGF §12 error handling governance.
All exceptions carry:
- HTTP status code (for FastAPI exception handlers)
- Error code (machine-readable, for clients)
- Message (human-readable)
- Optional detail (structured context)

Usage:
    raise NotFoundError(
        message="Business not found",
        detail={"business_id": str(business_id)},
        error_code="BUSINESS_NOT_FOUND",
    )
"""
from __future__ import annotations

from typing import Any


class PlatformError(Exception):
    """
    Base exception for all platform errors.

    All custom exceptions must inherit from this class.
    Carries HTTP status, error code, message, and optional detail.
    """

    status_code: int = 500
    error_code: str = "PLATFORM_ERROR"
    default_message: str = "An unexpected platform error occurred"

    def __init__(
        self,
        message: str | None = None,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.detail = detail or {}
        if error_code:
            self.error_code = error_code
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary for API error responses."""
        return {
            "error": True,
            "error_code": self.error_code,
            "message": self.message,
            "detail": self.detail,
        }

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"status_code={self.status_code}, "
            f"error_code={self.error_code!r}, "
            f"message={self.message!r})"
        )


# ── 4xx Client Errors ─────────────────────────────────────────────────────────


class BadRequestError(PlatformError):
    """400 — Malformed or invalid request."""

    status_code = 400
    error_code = "BAD_REQUEST"
    default_message = "The request is malformed or contains invalid data"


class ValidationError(PlatformError):
    """422 — Input validation failure."""

    status_code = 422
    error_code = "VALIDATION_ERROR"
    default_message = "One or more input fields failed validation"

    def __init__(
        self,
        message: str | None = None,
        field_errors: list[dict[str, Any]] | None = None,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(message=message, detail=detail, error_code=error_code)
        self.field_errors = field_errors or []


class AuthenticationError(PlatformError):
    """401 — Missing or invalid authentication credentials."""

    status_code = 401
    error_code = "AUTHENTICATION_ERROR"
    default_message = "Authentication credentials are missing or invalid"


class AuthorizationError(PlatformError):
    """403 — Authenticated but not permitted to perform action."""

    status_code = 403
    error_code = "AUTHORIZATION_ERROR"
    default_message = "You are not permitted to perform this action"


class NotFoundError(PlatformError):
    """404 — Requested resource does not exist."""

    status_code = 404
    error_code = "NOT_FOUND"
    default_message = "The requested resource was not found"


class ConflictError(PlatformError):
    """409 — Request conflicts with existing state."""

    status_code = 409
    error_code = "CONFLICT"
    default_message = "The request conflicts with the current state of the resource"


class RateLimitError(PlatformError):
    """429 — Too many requests."""

    status_code = 429
    error_code = "RATE_LIMIT_EXCEEDED"
    default_message = "Too many requests — please slow down"

    def __init__(
        self,
        message: str | None = None,
        retry_after_seconds: int = 60,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(message=message, detail=detail, error_code=error_code)
        self.retry_after_seconds = retry_after_seconds


# ── 5xx Server Errors ─────────────────────────────────────────────────────────


class InternalError(PlatformError):
    """500 — Unexpected internal error."""

    status_code = 500
    error_code = "INTERNAL_ERROR"
    default_message = "An internal error occurred"


class ServiceUnavailableError(PlatformError):
    """503 — Service is temporarily unavailable."""

    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"
    default_message = "The service is temporarily unavailable"


class ExternalServiceError(PlatformError):
    """502 — External service returned an error."""

    status_code = 502
    error_code = "EXTERNAL_SERVICE_ERROR"
    default_message = "An external service returned an unexpected error"

    def __init__(
        self,
        message: str | None = None,
        service_name: str | None = None,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(message=message, detail=detail, error_code=error_code)
        self.service_name = service_name


# ── Database Errors ───────────────────────────────────────────────────────────


class DatabaseError(PlatformError):
    """500 — Database operation failure."""

    status_code = 500
    error_code = "DATABASE_ERROR"
    default_message = "A database error occurred"


class CacheError(PlatformError):
    """500 — Cache operation failure (non-critical, should degrade gracefully)."""

    status_code = 500
    error_code = "CACHE_ERROR"
    default_message = "A cache operation failed"


class ConfigurationError(PlatformError):
    """500 — Application misconfiguration detected at runtime."""

    status_code = 500
    error_code = "CONFIGURATION_ERROR"
    default_message = "The application is misconfigured"


# ── Scraping Errors ───────────────────────────────────────────────────────────


class ScrapingError(PlatformError):
    """500 — Scraping operation failed."""

    status_code = 500
    error_code = "SCRAPING_ERROR"
    default_message = "A scraping operation failed"

    def __init__(
        self,
        message: str | None = None,
        source: str | None = None,
        url: str | None = None,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(message=message, detail=detail, error_code=error_code)
        self.source = source
        self.url = url


class ScrapingRateLimitError(ScrapingError):
    """429 — Scraping target returned rate limit response."""

    status_code = 429
    error_code = "SCRAPING_RATE_LIMITED"
    default_message = "The scraping target is rate-limiting our requests"

    def __init__(
        self,
        message: str | None = None,
        source: str | None = None,
        url: str | None = None,
        retry_after_seconds: int = 300,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(
            message=message, source=source, url=url, detail=detail, error_code=error_code
        )
        self.retry_after_seconds = retry_after_seconds


class ScrapingBlockedError(ScrapingError):
    """403 — Scraping target has blocked our requests."""

    status_code = 403
    error_code = "SCRAPING_BLOCKED"
    default_message = "The scraping target has blocked our requests"


# ── Enrichment Errors ─────────────────────────────────────────────────────────


class EnrichmentError(PlatformError):
    """500 — Business enrichment failed."""

    status_code = 500
    error_code = "ENRICHMENT_ERROR"
    default_message = "Business enrichment failed"

    def __init__(
        self,
        message: str | None = None,
        provider: str | None = None,
        business_id: str | None = None,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(message=message, detail=detail, error_code=error_code)
        self.provider = provider
        self.business_id = business_id


# ── AI Provider Errors ────────────────────────────────────────────────────────


class AIProviderError(PlatformError):
    """500 — AI provider returned an error."""

    status_code = 500
    error_code = "AI_PROVIDER_ERROR"
    default_message = "The AI provider returned an error"

    def __init__(
        self,
        message: str | None = None,
        provider: str | None = None,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(message=message, detail=detail, error_code=error_code)
        self.provider = provider


class AIProviderUnavailableError(AIProviderError):
    """503 — AI provider is not reachable."""

    status_code = 503
    error_code = "AI_PROVIDER_UNAVAILABLE"
    default_message = "The AI provider is not available"


class AIProviderTimeoutError(AIProviderError):
    """504 — AI provider did not respond in time."""

    status_code = 504
    error_code = "AI_PROVIDER_TIMEOUT"
    default_message = "The AI provider request timed out"


# ── Domain-Specific Errors ────────────────────────────────────────────────────


class JobNotFoundError(NotFoundError):
    """404 — Scraping or processing job not found."""

    error_code = "JOB_NOT_FOUND"
    default_message = "The specified job was not found"


class JobAlreadyCancelledError(ConflictError):
    """409 — Job is already in a terminal state."""

    error_code = "JOB_ALREADY_CANCELLED"
    default_message = "The job has already been cancelled or completed"


class BusinessNotFoundError(NotFoundError):
    """404 — Business record not found."""

    error_code = "BUSINESS_NOT_FOUND"
    default_message = "The specified business was not found"


class TenantNotFoundError(NotFoundError):
    """404 — Tenant not found (multi-tenancy, Phase 2)."""

    error_code = "TENANT_NOT_FOUND"
    default_message = "The specified tenant was not found"


class FeatureDisabledError(PlatformError):
    """403 — Feature is disabled via feature flag."""

    status_code = 403
    error_code = "FEATURE_DISABLED"
    default_message = "This feature is currently disabled"

    def __init__(
        self,
        feature_name: str,
        message: str | None = None,
        detail: dict[str, Any] | None = None,
        error_code: str | None = None,
    ) -> None:
        super().__init__(
            message=message or f"Feature '{feature_name}' is currently disabled",
            detail=detail,
            error_code=error_code,
        )
        self.feature_name = feature_name
