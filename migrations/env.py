"""
Alembic migration environment — async SQLAlchemy configuration.

Supports:
- Async migrations using asyncpg
- Auto-generate from SQLAlchemy models
- Environment-based database URL (from settings, not alembic.ini)
- Target metadata includes all models registered via shared/database/base.py

Usage:
    alembic upgrade head           # Apply all pending migrations
    alembic downgrade -1           # Roll back one migration
    alembic revision --autogenerate -m "add foo table"  # Generate migration
    alembic history --verbose      # Show migration history
"""
from __future__ import annotations

import asyncio
import os
import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# ── Add shared/ and backend/ to Python path ──────────────────────────────────
repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))
sys.path.insert(0, str(repo_root / "backend"))

# ── Import all models so Alembic can detect them ─────────────────────────────
# Import shared base (registers metadata)
from shared.database.base import Base, metadata  # noqa: E402

# Import all ORM models here so autogenerate can find them.
# Add imports as each milestone's models are created.
# M1 (Stage 0): Users, tenants, roles, permissions
try:
    from backend.app.modules.auth import models as auth_models  # noqa: F401
except ImportError:
    pass  # Backend not yet bootstrapped

# M2+: additional model imports added per milestone

# ── Alembic config ────────────────────────────────────────────────────────────
config = context.config

# Configure logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Target metadata for autogenerate
target_metadata = metadata


def get_database_url() -> str:
    """Load the sync database URL from settings."""
    from shared.config.base import PlatformSettings
    settings = PlatformSettings()
    return settings.database_sync_url


def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode.

    Generates SQL without connecting to the database.
    Useful for reviewing migrations before applying.
    """
    url = get_database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        # Use platform schema
        include_schemas=True,
        version_table_schema="platform",
        # Compare types for autogenerate accuracy
        compare_type=True,
        compare_server_default=True,
        # Render as batch mode (SQLite compatibility, not needed for Postgres but harmless)
        render_as_batch=False,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Execute migrations within a connection context."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        include_schemas=True,
        version_table_schema="platform",
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations using the async engine."""
    url = get_database_url()
    connectable = async_engine_from_config(
        {"sqlalchemy.url": url},
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        future=True,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode (connected to the database)."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
