"""
FastAPI application factory for the AI Client Intelligence Platform.

Implements IGF §3.2 service module structure.
Uses lifespan context manager for startup/shutdown (FastAPI best practice).

Registered in sequence:
1. Logging configuration
2. Database engine + session factory
3. AI provider
4. In-process event dispatcher
5. Middleware (security headers, CORS, request logging)
6. Exception handlers
7. API routers
8. Health endpoints
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from backend.app.core.config import BackendSettings
from shared.logging.config import configure_logging
from shared.logging.middleware import RequestLoggingMiddleware
from shared.security.middleware import SecurityHeadersMiddleware

logger = structlog.get_logger(__name__)


def create_app(settings: BackendSettings | None = None) -> FastAPI:
    """
    Application factory — create and configure the FastAPI application.

    Args:
        settings: Optional settings override (useful for testing)

    Returns:
        Configured FastAPI application instance
    """
    if settings is None:
        from backend.app.core.config import get_backend_settings
        settings = get_backend_settings()

    # Configure logging before anything else
    configure_logging(
        log_level=settings.log_level.value,
        log_format=settings.log_format.value,
        service_name=settings.app_name,
        app_version=settings.app_version,
    )

    app = FastAPI(
        title="AI Client Intelligence Platform",
        description=(
            "AI-powered client acquisition engine for Indian businesses. "
            "Discovers, enriches, scores, and outreaches to prospects nationwide."
        ),
        version=settings.app_version,
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=_lifespan_handler,
    )

    # Attach settings to app state (accessible via request.app.state.settings)
    app.state.settings = settings

    # ── Middleware (applied in reverse order — last added = first executed) ────
    # Security headers — outermost, applied to all responses
    app.add_middleware(
        SecurityHeadersMiddleware,
        is_production=settings.is_production,
    )

    # CORS — must be before request logging
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Correlation-ID"],
    )

    # Request logging — innermost middleware (runs last on request, first on response)
    app.add_middleware(
        RequestLoggingMiddleware,
        service_name=settings.app_name,
    )

    # ── Exception Handlers ────────────────────────────────────────────────────
    _register_exception_handlers(app)

    # ── Routers ───────────────────────────────────────────────────────────────
    _register_routers(app)

    return app


@asynccontextmanager
async def _lifespan_handler(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    FastAPI lifespan context manager.

    Startup: initialise database, AI provider, event dispatcher.
    Shutdown: cleanly close all connections.
    """
    settings: BackendSettings = app.state.settings
    logger.info("Platform starting up", env=settings.app_env, version=settings.app_version)

    # ── Startup ──────────────────────────────────────────────────────────────
    # Database engine and session factory
    from shared.database.session import create_async_engine_from_settings, get_async_session_factory
    engine = create_async_engine_from_settings(settings)
    session_factory = get_async_session_factory(engine)
    app.state.engine = engine
    app.state.session_factory = session_factory
    logger.info("Database engine initialised")

    # AI provider
    from shared.ai.factory import create_ai_provider
    ai_provider = create_ai_provider(settings)
    app.state.ai_provider = ai_provider
    is_healthy = await ai_provider.health_check()
    if is_healthy:
        logger.info("AI provider ready", provider=ai_provider.provider_name)
    else:
        logger.warning(
            "AI provider health check failed — AI features will degrade gracefully",
            provider=ai_provider.provider_name,
        )

    # In-process event dispatcher
    from backend.app.core.events import InProcessEventDispatcher
    dispatcher = InProcessEventDispatcher()
    app.state.event_dispatcher = dispatcher
    logger.info("Event dispatcher initialised")

    logger.info("Platform startup complete — ready to accept requests")
    yield

    # ── Shutdown ─────────────────────────────────────────────────────────────
    logger.info("Platform shutting down...")
    await engine.dispose()
    logger.info("Database connections closed")
    logger.info("Platform shutdown complete")


def _register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers for all platform exceptions."""
    from fastapi import Request
    from fastapi.responses import JSONResponse
    from shared.exceptions.base import PlatformError, ValidationError

    @app.exception_handler(PlatformError)
    async def platform_error_handler(request: Request, exc: PlatformError) -> JSONResponse:
        """Handle all PlatformError subclasses with structured error responses."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": True,
                "error_code": exc.error_code,
                "message": exc.message,
                "detail": exc.detail,
                "path": str(request.url.path),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Catch-all for unhandled exceptions — log and return 500."""
        logger.error(
            "Unhandled exception",
            path=request.url.path,
            error=str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "detail": {},
            },
        )


def _register_routers(app: FastAPI) -> None:
    """Register all API routers."""
    from backend.app.api.v1 import health
    from backend.app.modules.discovery.router import router as discovery_router

    # Health endpoints — no auth, no versioning
    app.include_router(health.router, tags=["Health"])
    # Discovery Module (Milestone 3)
    app.include_router(discovery_router)

    # V1 API router (added in M2 when feature modules are bootstrapped)
    # from backend.app.api.v1.router import api_v1_router
    # app.include_router(api_v1_router, prefix="/api/v1")


# Application instance (used by uvicorn)
app = create_app()
