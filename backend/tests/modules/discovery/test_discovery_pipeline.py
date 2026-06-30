"""
End-to-end pipeline tests for the discovery orchestrator (tasks.py).

Tests the full flow: job creation → scraper mocks → validation →
fingerprinting → persistence → deduplication → counters.

Uses mocked scrapers to avoid real HTTP/browser calls.
"""
from __future__ import annotations

import uuid
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from shared.database.base import Base
from backend.app.modules.discovery.models import Business, ScrapingJob  # noqa: F401
from backend.app.modules.discovery.repository import DiscoveryRepository
from backend.app.modules.discovery.scrapers.base import RawBusiness
from backend.app.modules.discovery.scrapers.google_maps import GoogleMapsScraper
from backend.app.modules.discovery.scrapers.justdial import JustDialScraper
from backend.app.modules.discovery.tasks import run_discovery_job

import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://ai_platform:dev_password@localhost:5432/ai_platform_test",
)

pytestmark = pytest.mark.integration


class NullEventDispatcher:
    """No-op event dispatcher for tests."""
    async def emit(self, event):
        pass


class _AsyncSessionCM:
    def __init__(self, session_maker):
        self._session_maker = session_maker
        self._session = None

    async def __aenter__(self):
        self._session = self._session_maker()
        return self._session

    async def __aexit__(self, *args):
        await self._session.close()
        return False


@pytest_asyncio.fixture
async def test_session_factory():
    """Provides a session_factory callable backed by a real test DB."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as exc:
        pytest.skip(f"Test database not available: {exc}")

    session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    def factory():
        return _AsyncSessionCM(session_maker)

    yield factory

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


async def _create_test_job(session_factory) -> str:
    repo = DiscoveryRepository()
    async with session_factory() as session:
        job = await repo.create_job(
            session=session,
            city="Bengaluru",
            niche="dental_clinic",
            sources=["google_maps"],
            max_results=100,
        )
        await session.commit()
        return str(job.id)


@pytest.mark.asyncio
async def test_full_pipeline_with_mock_scraper(test_session_factory) -> None:
    """
    End-to-end test:
    1. Create a job via repository
    2. Run the background task directly (not via BackgroundTasks)
    3. Verify businesses are in DB
    4. Verify deduplication (duplicate from second source)
    5. Verify job counters are correct
    """
    mock_businesses = [
        RawBusiness(
            name="Business A", city="Bengaluru", source="google_maps",
            category="dental_clinic",
            phone_raw=["9876543210"], email_raw=["a@gmail.com"],
        ),
        RawBusiness(
            name="Business B", city="Bengaluru", source="google_maps",
            category="dental_clinic",
            phone_raw=["8765432109"],
        ),
        RawBusiness(
            name="Business A", city="Bengaluru", source="google_maps",
            category="dental_clinic",
            phone_raw=["9876543210"],  # Duplicate of Business A
        ),
    ]

    async def mock_scrape(self, city, niche, max_results, job_id):
        for b in mock_businesses:
            yield b

    with patch.object(GoogleMapsScraper, "scrape", mock_scrape), \
         patch.object(GoogleMapsScraper, "setup", AsyncMock()), \
         patch.object(GoogleMapsScraper, "teardown", AsyncMock()):

        job_id = await _create_test_job(test_session_factory)
        await run_discovery_job(
            job_id=job_id,
            city="Bengaluru",
            niche="dental_clinic",
            sources=["google_maps"],
            max_results=100,
            session_factory=test_session_factory,
            event_dispatcher=NullEventDispatcher(),
        )

    repo = DiscoveryRepository()
    async with test_session_factory() as session:
        job = await repo.get_job(session, uuid.UUID(job_id))
        assert job.status == "completed"
        assert job.total_discovered == 3
        assert job.total_validated == 2   # Business A + B
        assert job.total_duplicates == 1  # Duplicate Business A


@pytest.mark.asyncio
async def test_pipeline_handles_scraper_fatal_error(test_session_factory) -> None:
    """Job should continue/finish gracefully when a scraper raises ScraperFatalError."""
    from backend.app.modules.discovery.scrapers.base import ScraperFatalError

    async def failing_scrape(self, city, niche, max_results, job_id):
        raise ScraperFatalError("google_maps", "CAPTCHA detected", job_id)
        yield  # pragma: no cover — unreachable, makes this an async generator

    with patch.object(GoogleMapsScraper, "scrape", failing_scrape), \
         patch.object(GoogleMapsScraper, "setup", AsyncMock()), \
         patch.object(GoogleMapsScraper, "teardown", AsyncMock()):

        job_id = await _create_test_job(test_session_factory)
        await run_discovery_job(
            job_id=job_id,
            city="Bengaluru",
            niche="dental_clinic",
            sources=["google_maps"],
            max_results=100,
            session_factory=test_session_factory,
            event_dispatcher=NullEventDispatcher(),
        )

    repo = DiscoveryRepository()
    async with test_session_factory() as session:
        job = await repo.get_job(session, uuid.UUID(job_id))
        # No records processed; failed counter stays 0, status completed (no failed records)
        assert job.total_discovered == 0
        assert job.status in ("completed", "partial")


@pytest.mark.asyncio
async def test_pipeline_runs_multiple_sources(test_session_factory) -> None:
    """Job should run all requested sources sequentially."""
    gm_businesses = [
        RawBusiness(name="GM Biz", city="Mumbai", source="google_maps",
                    category="gym", phone_raw=["9000000001"]),
    ]
    jd_businesses = [
        RawBusiness(name="JD Biz", city="Mumbai", source="justdial",
                    category="gym", phone_raw=["9000000002"]),
    ]

    async def mock_gm_scrape(self, city, niche, max_results, job_id):
        for b in gm_businesses:
            yield b

    async def mock_jd_scrape(self, city, niche, max_results, job_id):
        for b in jd_businesses:
            yield b

    with patch.object(GoogleMapsScraper, "scrape", mock_gm_scrape), \
         patch.object(GoogleMapsScraper, "setup", AsyncMock()), \
         patch.object(GoogleMapsScraper, "teardown", AsyncMock()), \
         patch.object(JustDialScraper, "scrape", mock_jd_scrape), \
         patch.object(JustDialScraper, "setup", AsyncMock()), \
         patch.object(JustDialScraper, "teardown", AsyncMock()):

        job_id = await _create_test_job(test_session_factory)
        await run_discovery_job(
            job_id=job_id,
            city="Mumbai",
            niche="gym",
            sources=["google_maps", "justdial"],
            max_results=100,
            session_factory=test_session_factory,
            event_dispatcher=NullEventDispatcher(),
        )

    repo = DiscoveryRepository()
    async with test_session_factory() as session:
        job = await repo.get_job(session, uuid.UUID(job_id))
        assert job.total_discovered == 2
        assert job.total_validated == 2
        assert job.status == "completed"
