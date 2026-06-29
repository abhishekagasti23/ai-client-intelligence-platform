"""
Shared SQLAlchemy mixins for the AI Client Intelligence Platform.

Mixins:
- AuditMixin: created_at, updated_at timestamps
- TenantMixin: tenant_id for multi-tenancy (Phase 2, seeded in Stage 1)
- SoftDeleteMixin: deleted_at for soft deletion

Usage:
    class Business(Base, AuditMixin, TenantMixin):
        __tablename__ = "businesses"
        ...

Rules (IGF §7):
- AuditMixin is REQUIRED on every table
- TenantMixin is REQUIRED on all business data tables (future-proof for Phase 2)
- SoftDeleteMixin is optional, applied where data retention matters
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column


class AuditMixin:
    """
    Adds created_at and updated_at timestamps to a model.

    - created_at: Set once at insert time; never modified.
    - updated_at: Set at insert; auto-updated on every UPDATE via
      SQLAlchemy's server_default and onupdate.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        comment="Timestamp when the record was created (UTC)",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
        comment="Timestamp when the record was last updated (UTC)",
    )


class TenantMixin:
    """
    Adds tenant_id to a model for multi-tenancy support (Phase 2).

    In Stage 1, all records share the default tenant ID defined in settings.
    The column is present from day one to avoid a breaking migration in Phase 2.

    The foreign key reference to `tenants.id` is intentionally a string
    reference to avoid circular import issues between modules.
    """

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        server_default=text("'00000000-0000-0000-0000-000000000001'"),
        index=True,
        comment="Tenant identifier — Phase 2 multi-tenancy. Stage 1 uses default.",
    )


class SoftDeleteMixin:
    """
    Adds soft deletion support via a deleted_at timestamp.

    When deleted_at is NULL, the record is active.
    When deleted_at is set, the record is soft-deleted.

    Queries MUST filter out soft-deleted records by including:
        WHERE deleted_at IS NULL

    Use SQLAlchemy query filters or view definitions to enforce this.
    """

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        index=True,
        comment="Soft-delete timestamp. NULL = active record.",
    )

    @property
    def is_deleted(self) -> bool:
        """Return True if this record has been soft-deleted."""
        return self.deleted_at is not None
