"""
Integration tests for DiscoveryRepository and BusinessRepository.
Requires a real test database (PostgreSQL). Uses an in-memory-style
transactional rollback pattern via the shared testing fixtures.

These tests are marked with the `integration` marker and require
TEST_DATABASE_URL or the Docker Compose test database to be running.
"""
from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from shared.database.base import Base
from backend.app.modules.discovery.models import Business, ScrapingJob  # noqa: F401 — registers models
from backend.app.modules.discovery.repository import BusinessRepository, DiscoveryRepository
from backend.app.modules.discovery.scrapers.base import RawBusiness

import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://ai_platform:dev_password@localhost:5432/ai_platform_test",
)

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def test_session():
    """Creates schema in a test database and yields a session; drops after test."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as exc:
        pytest.skip(f"Test database not available: {exc}")

    session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session
        await session.rollback()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.mark.asyncio
async def test_upsert_business_inserts_new(test_session: AsyncSession) -> None:
    repo = BusinessRepository()
    raw = RawBusiness(name="Test Dental", city="Bengaluru", source="justdial", category="dental_clinic")
    business, status = await repo.upsert_business(
        session=test_session,
        raw=raw,
        validated_phones=["+919876543210"],
        validated_emails=["test@example.com"],
        fingerprint="abc123_unique_fp_1",
    )
    assert status == "inserted"
    assert business is not None
    assert business.name == "Test Dental"


@pytest.mark.asyncio
async def test_upsert_business_deduplicates(test_session: AsyncSession) -> None:
    repo = BusinessRepository()
    raw = RawBusiness(name="Test Dental", city="Bengaluru", source="justdial", category="dental_clinic")
    _, s1 = await repo.upsert_business(test_session, raw, ["+91987"], [], "fp_xyz_dedup")
    _, s2 = await repo.upsert_business(test_session, raw, ["+91987"], [], "fp_xyz_dedup")
    assert s1 == "inserted"
    assert s2 == "duplicate"


@pytest.mark.asyncio
async def test_create_and_get_job(test_session: AsyncSession) -> None:
    repo = DiscoveryRepository()
    job = await repo.create_job(
        session=test_session,
        city="Mumbai",
        niche="gym",
        sources=["google_maps"],
        max_results=100,
    )
    fetched = await repo.get_job(test_session, job.id)
    assert fetched is not None
    assert fetched.city == "Mumbai"
    assert fetched.status == "queued"


@pytest.mark.asyncio
async def test_get_job_returns_none_for_missing(test_session: AsyncSession) -> None:
    repo = DiscoveryRepository()
    result = await repo.get_job(test_session, uuid.uuid4())
    assert result is None


@pytest.mark.asyncio
async def test_list_with_count_paginates(test_session: AsyncSession) -> None:
    repo = BusinessRepository()
    for i in range(3):
        raw = RawBusiness(name=f"Biz {i}", city="Pune", source="justdial", category="restaurant")
        await repo.upsert_business(test_session, raw, [], [], f"fp_list_{i}")

    businesses, total = await repo.list_with_count(test_session, city="Pune", limit=2, offset=0)
    assert total == 3
    assert len(businesses) == 2
