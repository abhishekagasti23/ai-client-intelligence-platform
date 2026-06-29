"""
Health and readiness endpoints for the AI Client Intelligence Platform.

GET /health — Liveness probe: Is the application process running?
GET /ready  — Readiness probe: Can the application serve traffic?

Health endpoints:
- Are unauthenticated (no JWT required)
- Are excluded from rate limiting
- Return fast (< 500ms)
- Are used by Docker health checks, Nginx, and monitoring

Readiness check verifies:
1. Database is reachable
2. Redis is reachable
3. AI provider is available (degraded if not)
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get(
    "/health",
    summary="Liveness probe",
    description="Returns 200 if the application process is running.",
    tags=["Health"],
    include_in_schema=True,
)
async def health() -> dict[str, str]:
    """
    Liveness probe — always returns 200 if the process is alive.

    Used by:
    - Docker HEALTHCHECK
    - Kubernetes liveness probe
    - Load balancer health check
    """
    return {"status": "ok"}


@router.get(
    "/ready",
    summary="Readiness probe",
    description="Returns 200 if the application can serve traffic (DB + Redis reachable).",
    tags=["Health"],
)
async def ready(request: Request) -> JSONResponse:
    """
    Readiness probe — checks all critical dependencies.

    Returns 200 if ready, 503 if any critical dependency is down.

    Response body includes status of each dependency for debugging.
    """
    start = time.perf_counter()
    checks: dict[str, Any] = {}
    is_ready = True

    # ── Database check ─────────────────────────────────────────────────────────
    try:
        engine = getattr(request.app.state, "engine", None)

        if engine is None:
            checks["database"] = {
                "status": "error",
                "detail": "Database engine not initialized",
            }
            is_ready = False
        else:
            async with engine.connect() as conn:
                from sqlalchemy import text
                await conn.execute(text("SELECT 1"))
            checks["database"] = {"status": "ok"}
            
    except Exception as exc:
        checks["database"] = {"status": "error", "detail": str(exc)}
        is_ready = False
        logger.error("Readiness check: database unreachable", error=str(exc))

    # ── Redis check ────────────────────────────────────────────────────────────
    try:
        import redis.asyncio as aioredis
        settings = request.app.state.settings
        r = aioredis.from_url(settings.redis_url_str, socket_timeout=2.0)
        await r.ping()
        await r.aclose()
        checks["redis"] = {"status": "ok"}
    except Exception as exc:
        checks["redis"] = {"status": "error", "detail": str(exc)}
        is_ready = False
        logger.error("Readiness check: Redis unreachable", error=str(exc))

    # ── AI provider check (non-critical — degrades gracefully) ─────────────────
    try:
        ai_provider = request.app.state.ai_provider
        is_ai_healthy = await ai_provider.health_check()
        checks["ai_provider"] = {
            "status": "ok" if is_ai_healthy else "degraded",
            "provider": ai_provider.provider_name,
            "model": ai_provider.model_name,
        }
        if not is_ai_healthy:
            logger.warning("AI provider degraded — AI features will be unavailable")
    except Exception as exc:
        checks["ai_provider"] = {"status": "degraded", "detail": str(exc)}
        # AI is non-critical — don't set is_ready = False

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    status_code = 200 if is_ready else 503

    return JSONResponse(
        status_code=status_code,
        content={
            "status": "ready" if is_ready else "not_ready",
            "checks": checks,
            "duration_ms": duration_ms,
        },
    )
