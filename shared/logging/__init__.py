"""Logging configuration for the AI Client Intelligence Platform."""
from shared.logging.config import configure_logging
from shared.logging.middleware import RequestLoggingMiddleware

__all__ = ["configure_logging", "RequestLoggingMiddleware"]
