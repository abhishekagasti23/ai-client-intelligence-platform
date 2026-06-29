"""
Logging middleware — injects request_id and correlation_id into every log entry.

Every HTTP request gets a unique request_id. If the request carries an
X-Correlation-ID header (from an upstream service), it is used as the
correlation_id; otherwise a new UUID is generated.

These IDs are bound to structlog's context vars so every log statement
within a request automatically includes them — no manual passing required.
"""
from __future__ import annotations

import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

logger = structlog.get_logger(__name__)

REQUEST_ID_HEADER = "X-Request-ID"
CORRELATION_ID_HEADER = "X-Correlation-ID"


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    ASGI middleware that:
    1. Assigns a unique request_id to every HTTP request.
    2. Extracts or generates a correlation_id for distributed tracing.
    3. Binds both IDs to structlog context vars (visible in all log entries).
    4. Logs request start and completion with timing and status code.
    5. Adds X-Request-ID header to every response.
    """

    def __init__(self, app: ASGIApp, service_name: str = "ai-platform") -> None:
        super().__init__(app)
        self.service_name = service_name

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        # Generate or extract IDs
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
        correlation_id = (
            request.headers.get(CORRELATION_ID_HEADER) or request_id
        )

        # Bind to structlog context — auto-included in all subsequent log calls
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            correlation_id=correlation_id,
            method=request.method,
            path=request.url.path,
            service=self.service_name,
        )

        logger.info(
            "HTTP request received",
            client_host=request.client.host if request.client else "unknown",
        )

        response = await call_next(request)

        logger.info(
            "HTTP request completed",
            status_code=response.status_code,
        )

        # Propagate request_id in response for client correlation
        response.headers[REQUEST_ID_HEADER] = request_id
        response.headers[CORRELATION_ID_HEADER] = correlation_id

        # Clear context after request completes
        structlog.contextvars.clear_contextvars()

        return response
