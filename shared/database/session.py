"""
Async SQLAlchemy session factory for the AI Client Intelligence Platform.

Usage:
    engine = create_async_engine_from_settings(settings)
    session_factory = get_async_session_factory(engine)

    async with session_factory() as session:
        result = await session.execute(select(Business))
"""
from __future__ import annotations

import logging
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from shared.config.base import PlatformSettings

logger = logging.getLogger(__name__)

# Type alias for the session factory
AsyncSessionFactory = async_sessionmaker[AsyncSession]


def create_async_engine_from_settings(settings: PlatformSettings) -> AsyncEngine:
    """
    Create an async SQLAlchemy engine from platform settings.

    Configures:
    - Connection pool (pool_size, max_overflow, pool_timeout)
    - SQL echo (development only)
    - Pool pre-ping for connection health checking
    """
    engine = create_async_engine(
        settings.database_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_timeout=settings.database_pool_timeout,
        pool_pre_ping=True,  # Verify connections before use
        echo=settings.database_echo,
        future=True,
    )
    logger.info(
        "Database engine created",
        extra={
            "pool_size": settings.database_pool_size,
            "max_overflow": settings.database_max_overflow,
        },
    )
    return engine


def get_async_session_factory(engine: AsyncEngine) -> AsyncSessionFactory:
    """
    Create an async session factory bound to the provided engine.

    The factory is configured with:
    - expire_on_commit=False — objects remain accessible after commit
    - autoflush=False — explicit flush control
    - autocommit=False — explicit transaction management
    """
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )


async def get_db_session(
    session_factory: AsyncSessionFactory,
) -> AsyncGenerator[AsyncSession, None]:
    """
    Async generator that yields a database session.

    Rolls back the session on exception. Always closes the session.
    Intended for use as a FastAPI dependency via the backend's
    `backend/app/core/dependencies.py` module.

    Usage in FastAPI:
        async def endpoint(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
