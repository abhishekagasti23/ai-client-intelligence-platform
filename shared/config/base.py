"""
PlatformSettings — Base configuration class for the AI Client Intelligence Platform.

All service-specific settings classes extend this base.
Configuration is loaded from environment variables via Pydantic Settings.
No hardcoded values. Every value that differs across environments lives here.
"""
from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnvironment(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(StrEnum):
    JSON = "json"
    CONSOLE = "console"


class AIProvider(StrEnum):
    LOCAL = "local"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    MOCK = "mock"


class PlatformSettings(BaseSettings):
    """
    Base settings for the AI Client Intelligence Platform.

    Loaded from environment variables. In development, values come from .env.
    In production, values come from secrets/environment injection.

    All services inherit from this class and add service-specific settings.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    app_env: AppEnvironment = Field(
        default=AppEnvironment.DEVELOPMENT,
        description="Runtime environment",
    )
    app_name: str = Field(
        default="ai-client-intelligence-platform",
        description="Application name used in logs and OpenAPI",
    )
    app_version: str = Field(default="0.1.0")
    debug: bool = Field(default=False)

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: str = Field(
        default="postgresql+asyncpg://ai_platform:dev_password_change_in_prod@localhost:5432/ai_platform",
        description="Async PostgreSQL connection URL",
    )

    database_sync_url: str = Field(
        default="postgresql+asyncpg://ai_platform:dev_password_change_in_prod@localhost:5432/ai_platform",
        description="Database connection URL for Alembic",
    )
    database_pool_size: int = Field(default=10, ge=1, le=50)
    database_max_overflow: int = Field(default=20, ge=0, le=100)
    database_pool_timeout: int = Field(default=30, ge=1)
    database_echo: bool = Field(default=False, description="Log SQL — dev only")

    # ── Redis ─────────────────────────────────────────────────────────────────
    redis_url: str = Field(default="redis://localhost:6379/0")
    redis_max_connections: int = Field(default=20, ge=1, le=100)

    # ── Security ──────────────────────────────────────────────────────────────
    secret_key: str = Field(
        default="dev-secret-key-change-me-in-production-must-be-32-chars",
        min_length=32,
        description="Secret key for JWT signing",
    )
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=30, ge=1)
    jwt_refresh_token_expire_days: int = Field(default=7, ge=1)
    allowed_hosts: list[str] = Field(default=["localhost", "127.0.0.1"])
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"]
    )
    cors_allow_credentials: bool = Field(default=True)

    # ── AI Provider ───────────────────────────────────────────────────────────
    ai_provider: AIProvider = Field(default=AIProvider.LOCAL)
    local_ai_model_path: str = Field(default="./models")
    local_ai_model_name: str = Field(
        default="mistral-7b-instruct-v0.1.Q4_0.gguf"
    )
    local_ai_max_tokens: int = Field(default=2048, ge=64)
    local_ai_temperature: float = Field(default=0.1, ge=0.0, le=2.0)

    lm_studio_base_url: str = Field(default="http://localhost:1234/v1")
    lm_studio_model: str = Field(default="local-model")

    openai_api_key: str = Field(default="")
    openai_base_url: str = Field(default="https://api.openai.com/v1")
    openai_model: str = Field(default="gpt-4o-mini")
    openai_max_tokens: int = Field(default=2048)

    anthropic_api_key: str = Field(default="")
    anthropic_model: str = Field(default="claude-3-haiku-20240307")
    anthropic_max_tokens: int = Field(default=2048)

    # ── Logging ───────────────────────────────────────────────────────────────
    log_level: LogLevel = Field(default=LogLevel.INFO)
    log_format: LogFormat = Field(default=LogFormat.CONSOLE)

    # ── Multi-tenancy ─────────────────────────────────────────────────────────
    default_tenant_id: str = Field(
        default="00000000-0000-0000-0000-000000000001"
    )
    default_tenant_name: str = Field(default="default")

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    rate_limit_enabled: bool = Field(default=True)
    rate_limit_requests_per_minute: int = Field(default=60, ge=1)
    rate_limit_burst: int = Field(default=10, ge=1)

    # ── Feature Flags ─────────────────────────────────────────────────────────
    feature_ai_audit_enabled: bool = Field(default=True)
    feature_lead_scoring_enabled: bool = Field(default=True)
    feature_outreach_enabled: bool = Field(default=False)
    feature_whatsapp_enabled: bool = Field(default=False)
    feature_linkedin_enabled: bool = Field(default=False)

    # ── PDF Storage ───────────────────────────────────────────────────────────
    pdf_storage_path: str = Field(default="/data/pdfs")

    # ── Scrapers ──────────────────────────────────────────────────────────────
    scraper_max_concurrent: int = Field(default=3, ge=1, le=20)
    scraper_request_delay_ms: int = Field(default=2000, ge=500)
    scraper_max_retries: int = Field(default=3, ge=0, le=10)
    scraper_timeout_seconds: int = Field(default=30, ge=5)
    proxy_enabled: bool = Field(default=False)
    proxy_url: str = Field(default="")

    # ── Validators ────────────────────────────────────────────────────────────
    @field_validator("allowed_hosts", mode="before")
    @classmethod
    def parse_allowed_hosts(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [h.strip() for h in v.split(",") if h.strip()]
        return v

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    # ── Convenience properties ────────────────────────────────────────────────
    @property
    def is_development(self) -> bool:
        return self.app_env == AppEnvironment.DEVELOPMENT

    @property
    def is_test(self) -> bool:
        return self.app_env == AppEnvironment.TEST

    @property
    def is_production(self) -> bool:
        return self.app_env == AppEnvironment.PRODUCTION


@lru_cache(maxsize=1)
def get_platform_settings() -> PlatformSettings:
    """
    Return the cached platform settings instance.

    Cached to ensure only one settings object is created per process.
    In tests, call get_platform_settings.cache_clear() to reset.
    """
    return PlatformSettings()
