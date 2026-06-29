"""
Database package for the AI Client Intelligence Platform.

Provides:
- SQLAlchemy async engine factory
- Async session factory
- DeclarativeBase with UUID primary keys
- Shared mixins: AuditMixin, TenantMixin, SoftDeleteMixin
"""
from shared.database.base import Base, metadata
from shared.database.session import (
    create_async_engine_from_settings,
    get_async_session_factory,
    AsyncSessionFactory,
)
from shared.database.mixins import AuditMixin, TenantMixin, SoftDeleteMixin

__all__ = [
    "Base",
    "metadata",
    "create_async_engine_from_settings",
    "get_async_session_factory",
    "AsyncSessionFactory",
    "AuditMixin",
    "TenantMixin",
    "SoftDeleteMixin",
]
