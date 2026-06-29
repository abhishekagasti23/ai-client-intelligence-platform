"""
SQLAlchemy declarative base and metadata for the platform.

All ORM models across all modules inherit from `Base`.
The shared metadata object is used by Alembic for migrations.
"""
from __future__ import annotations

import uuid

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID

# Naming convention for all constraints — required for Alembic autogenerate
# to produce deterministic, consistent constraint names.
NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Base(DeclarativeBase):
    """
    Declarative base for all ORM models.

    Provides:
    - UUID primary key (id) — all tables use UUIDs
    - Shared metadata with naming conventions for Alembic
    - PostgreSQL schema: "platform" (logical separation from pg defaults)
    """

    metadata = metadata

    # Every table has a UUID primary key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
        comment="Primary key — UUID v4",
    )

    def __repr__(self) -> str:
        """Generic repr showing class and id."""
        return f"<{self.__class__.__name__} id={self.id}>"
