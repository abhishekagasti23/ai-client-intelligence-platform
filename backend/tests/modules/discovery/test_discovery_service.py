"""
Unit tests for DiscoveryService.
Coverage requirement: ≥ 80%. All DB and dispatcher calls mocked.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from backend.app.modules.discovery.service import (
    BusinessNotFoundError,
    DiscoveryService,
    InvalidJobStateError,
    JobNotFoundError,
)
from backend.app.modules.discovery.schemas import JobCreateRequest


def _make_mock_job(status: str = "queued", **overrides):
    job = MagicMock()
    job.id = overrides.get("id", uuid.uuid4())
    job.city = overrides.get("city", "Bengaluru")
    job.niche = overrides.get("niche", "dental_clinic")
    job.sources = overrides.get("sources", ["google_maps"])
    job.max_results = overrides.get("max_results", 500)
    job.status = status
    job.total_discovered = overrides.get("total_discovered", 0)
    job.total_validated = overrides.get("total_validated", 0)
    job.total_duplicates = overrides.get("total_duplicates", 0)
    job.total_failed = overrides.get("total_failed", 0)
    job.current_source = overrides.get("current_source", None)
    job.current_page = overrides.get("current_page", 0)
    job.created_at = overrides.get("created_at", datetime.now(timezone.utc))
    job.started_at = overrides.get("started_at", None)
    job.completed_at = overrides.get("completed_at", None)
    job.error_message = overrides.get("error_message", None)
    job.metadata_ = overrides.get("metadata_", {})
    return job


class _AsyncSessionCM:
    """Mimics `async with session_factory() as session:`."""
    def __init__(self, session: AsyncMock) -> None:
        self._session = session

    async def __aenter__(self):
        return self._session

    async def __aexit__(self, *args):
        return False


def _make_session_factory(session: AsyncMock):
    def factory():
        return _AsyncSessionCM(session)
    return factory


@pytest.fixture
def mock_session() -> AsyncMock:
    session = AsyncMock()
    session.commit = AsyncMock()
    return session


@pytest.fixture
def service(mock_session: AsyncMock) -> DiscoveryService:
    session_factory = _make_session_factory(mock_session)
    dispatcher = AsyncMock()
    return DiscoveryService(session_factory=session_factory, event_dispatcher=dispatcher)


@pytest.mark.asyncio
async def test_start_job_creates_and_enqueues(service: DiscoveryService, mock_session: AsyncMock) -> None:
    mock_job = _make_mock_job()

    with patch.object(service._discovery_repo, "create_job", AsyncMock(return_value=mock_job)), \
         patch.object(service._discovery_repo, "get_job", AsyncMock(return_value=mock_job)):
        background_tasks = MagicMock()
        request = JobCreateRequest(city="Bengaluru", niche="dental_clinic")
        result = await service.start_job(request, background_tasks, initiated_by=None)

    assert result.id == mock_job.id
    background_tasks.add_task.assert_called_once()


@pytest.mark.asyncio
async def test_get_job_returns_response(service: DiscoveryService) -> None:
    mock_job = _make_mock_job()
    with patch.object(service._discovery_repo, "get_job", AsyncMock(return_value=mock_job)):
        result = await service.get_job(mock_job.id)
    assert result.id == mock_job.id
    assert result.city == "Bengaluru"


@pytest.mark.asyncio
async def test_get_job_raises_not_found(service: DiscoveryService) -> None:
    with patch.object(service._discovery_repo, "get_job", AsyncMock(return_value=None)):
        with pytest.raises(JobNotFoundError):
            await service.get_job(uuid.uuid4())


@pytest.mark.asyncio
async def test_cancel_job_success(service: DiscoveryService, mock_session: AsyncMock) -> None:
    mock_job = _make_mock_job(status="running")
    cancelled_job = _make_mock_job(status="cancelled", id=mock_job.id)

    with patch.object(service._discovery_repo, "get_job", AsyncMock(side_effect=[mock_job, cancelled_job])), \
         patch.object(service._discovery_repo, "update_job_status", AsyncMock()):
        result = await service.cancel_job(mock_job.id)

    assert result.status == "cancelled"


@pytest.mark.asyncio
async def test_cancel_job_not_found(service: DiscoveryService) -> None:
    with patch.object(service._discovery_repo, "get_job", AsyncMock(return_value=None)):
        with pytest.raises(JobNotFoundError):
            await service.cancel_job(uuid.uuid4())


@pytest.mark.asyncio
async def test_cancel_job_invalid_state(service: DiscoveryService) -> None:
    mock_job = _make_mock_job(status="completed")
    with patch.object(service._discovery_repo, "get_job", AsyncMock(return_value=mock_job)):
        with pytest.raises(InvalidJobStateError):
            await service.cancel_job(mock_job.id)


@pytest.mark.asyncio
async def test_list_jobs_returns_list(service: DiscoveryService) -> None:
    mock_jobs = [_make_mock_job(), _make_mock_job()]
    with patch.object(service._discovery_repo, "list_jobs", AsyncMock(return_value=mock_jobs)):
        result = await service.list_jobs()
    assert len(result) == 2


@pytest.mark.asyncio
async def test_list_businesses_returns_paginated(service: DiscoveryService) -> None:
    mock_business = MagicMock()
    mock_business.id = uuid.uuid4()
    mock_business.name = "Test Biz"
    mock_business.category = "dental_clinic"
    mock_business.city = "Bengaluru"
    mock_business.state = "Karnataka"
    mock_business.address = "123 Main St"
    mock_business.website = None
    mock_business.rating = 4.5
    mock_business.review_count = 10
    mock_business.source = "google_maps"
    mock_business.status = "validated"
    mock_business.phone = ["+919876543210"]
    mock_business.email = None
    mock_business.created_at = datetime.now(timezone.utc)

    with patch.object(
        service._business_repo, "list_with_count",
        AsyncMock(return_value=([mock_business], 1)),
    ):
        result = await service.list_businesses()

    assert result.total == 1
    assert len(result.items) == 1
    assert result.items[0].has_phone is True
    assert result.items[0].has_email is False


@pytest.mark.asyncio
async def test_get_business_not_found(service: DiscoveryService) -> None:
    with patch.object(service._business_repo, "get_business", AsyncMock(return_value=None)):
        with pytest.raises(BusinessNotFoundError):
            await service.get_business(uuid.uuid4())


@pytest.mark.asyncio
async def test_get_stats_returns_aggregates(service: DiscoveryService) -> None:
    mock_jobs = [
        _make_mock_job(status="running"),
        _make_mock_job(status="completed"),
        _make_mock_job(status="failed"),
    ]
    biz_stats = {
        "total_businesses": 100,
        "by_source": {"google_maps": 60, "justdial": 40},
        "by_status": {"validated": 100},
        "top_cities": [{"city": "Bengaluru", "count": 50}],
    }
    with patch.object(
        service._discovery_repo, "list_jobs", AsyncMock(return_value=mock_jobs)
    ), patch.object(service._business_repo, "get_stats", AsyncMock(return_value=biz_stats)):
        result = await service.get_stats()

    assert result.total_businesses == 100
    assert result.jobs_running == 1
    assert result.jobs_completed == 1
    assert result.jobs_failed == 1
