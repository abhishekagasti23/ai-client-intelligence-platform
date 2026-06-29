"""
Test database setup and teardown helpers.

Provides utilities for creating isolated test databases,
running migrations, and seeding test data for integration tests.
"""
from __future__ import annotations

import asyncio
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine


async def create_test_engine(database_url: str) -> AsyncEngine:
    """Create an async SQLAlchemy engine for tests."""
    from sqlalchemy.ext.asyncio import create_async_engine
    return create_async_engine(
        database_url,
        echo=False,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
    )


async def create_tables(engine: AsyncEngine) -> None:
    """Create all tables using the shared Base metadata."""
    from shared.database.base import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables(engine: AsyncEngine) -> None:
    """Drop all tables — used for test teardown."""
    from shared.database.base import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def truncate_all_tables(session: AsyncSession) -> None:
    """
    Truncate all tables between tests (faster than drop/recreate).

    Respects foreign key constraints by truncating in reverse dependency order.
    """
    from sqlalchemy import text
    await session.execute(text("SET session_replication_role = replica;"))
    from shared.database.base import Base
    for table in reversed(Base.metadata.sorted_tables):
        await session.execute(text(f"TRUNCATE TABLE {table.name} CASCADE;"))
    await session.execute(text("SET session_replication_role = DEFAULT;"))
    await session.commit()
