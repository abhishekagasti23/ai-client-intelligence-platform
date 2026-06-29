"""
structlog configuration for the AI Client Intelligence Platform.

Implements IGF §11 logging governance:
- Every log entry includes: timestamp, level, logger, request_id, tenant_id
- JSON format in production (log aggregation compatible)
- Console (pretty) format in development
- Never log PII (phone numbers, email addresses, names) — use IDs only

Usage:
    import structlog
    logger = structlog.get_logger(__name__)
    logger.info("Business discovered", business_id=str(business.id), source="google_maps")
"""
from __future__ import annotations

import logging
import sys
from typing import Any

import structlog
from structlog.types import EventDict, WrappedLogger


def add_service_context(
    logger: WrappedLogger,
    method: str,
    event_dict: EventDict,
) -> EventDict:
    """Add service_name and app_version to every log entry."""
    # These are set once at startup via structlog.contextvars.bind_contextvars()
    return event_dict


def drop_color_message_key(
    logger: WrappedLogger,
    method: str,
    event_dict: EventDict,
) -> EventDict:
    """Remove uvicorn's 'color_message' key from log entries."""
    event_dict.pop("color_message", None)
    return event_dict


def configure_logging(
    log_level: str = "INFO",
    log_format: str = "console",
    service_name: str = "ai-platform",
    app_version: str = "0.1.0",
) -> None:
    """
    Configure structlog for the application.

    Call this once at application startup (in FastAPI lifespan).

    Args:
        log_level: Log level string (DEBUG, INFO, WARNING, ERROR)
        log_format: "json" for production, "console" for development
        service_name: Name of the service (included in every log entry)
        app_version: Application version (included in every log entry)
    """
    # Set stdlib logging level
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper(), logging.INFO),
    )

    # Shared processors used in both JSON and console modes
    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        drop_color_message_key,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
    ]

    if log_format == "json":
        # Production: structured JSON for log aggregators (ELK, Cloud Logging)
        processors = [
            *shared_processors,
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Development: human-readable colored console output
        processors = [
            *shared_processors,
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper(), logging.INFO)
        ),
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Bind service-level context to all log entries
    structlog.contextvars.bind_contextvars(
        service=service_name,
        version=app_version,
    )

    logger = structlog.get_logger(__name__)
    logger.info(
        "Logging configured",
        log_level=log_level,
        log_format=log_format,
        service=service_name,
    )
