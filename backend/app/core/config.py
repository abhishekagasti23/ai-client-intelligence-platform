"""
BackendSettings — service-specific configuration for the FastAPI backend.

Extends PlatformSettings with backend-specific settings.
All shared settings are inherited; backend-only settings are added here.
"""
from __future__ import annotations

from functools import lru_cache

from shared.config.base import PlatformSettings


class BackendSettings(PlatformSettings):
    """
    Backend-specific settings.

    Extends PlatformSettings with:
    - API-specific configuration
    - Background task limits
    - Service-specific timeouts
    """

    # ── API ────────────────────────────────────────────────────────────────────
    api_v1_prefix: str = "/api/v1"
    api_title: str = "AI Client Intelligence Platform API"

    # ── Background Tasks ───────────────────────────────────────────────────────
    # Maximum concurrent background tasks (FastAPI BackgroundTasks, not Celery)
    max_concurrent_background_tasks: int = 10

    # ── Pagination ─────────────────────────────────────────────────────────────
    default_page_size: int = 20
    max_page_size: int = 100

    # ── Worker Timeouts ────────────────────────────────────────────────────────
    discovery_job_timeout_seconds: int = 7200   # 2 hours
    enrichment_job_timeout_seconds: int = 1800  # 30 minutes
    audit_job_timeout_seconds: int = 300        # 5 minutes


@lru_cache(maxsize=1)
def get_backend_settings() -> BackendSettings:
    """Return the cached backend settings instance."""
    return BackendSettings()
