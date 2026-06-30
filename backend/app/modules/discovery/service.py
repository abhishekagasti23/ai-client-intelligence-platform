"""
DiscoveryService — single entry point for all discovery operations.

The FastAPI router calls only this class.
Coordinates job creation, background task dispatch, and status retrieval.
Never imports scraper classes directly — delegates to tasks.py.
"""
from __future__ import annotations

import uuid
from typing import Any

import structlog
from fastapi import BackgroundTasks

from .repository import DiscoveryRepository, BusinessRepository
from .schemas import (
    BusinessDetail,
    BusinessListResponse,
    BusinessSummary,
    DiscoveryStats,
    JobCreateRequest,
    JobResponse,
)
from .tasks import run_discovery_job

log = structlog.get_logger(__name__)


class JobNotFoundError(Exception):
    """Raised when a job is not found by ID."""
    pass


class InvalidJobStateError(Exception):
    """Raised when an operation is invalid for the current job state."""
    pass


class BusinessNotFoundError(Exception):
    """Raised when a business is not found by ID."""
    pass


class DiscoveryService:
    """
    Orchestrates all discovery operations.
    This is the ONLY class the FastAPI router imports.
    All dependencies are injected via constructor for testability.
    """

    def __init__(
        self,
        session_factory: Any,
        event_dispatcher: Any,
    ) -> None:
        self._session_factory = session_factory
        self._dispatcher = event_dispatcher
        self._discovery_repo = DiscoveryRepository()
        self._business_repo = BusinessRepository()

    async def start_job(
        self,
        request: JobCreateRequest,
        background_tasks: BackgroundTasks,
        initiated_by: uuid.UUID | None = None,
    ) -> JobResponse:
        """
        Create a new scraping job record and enqueue it as a background task.
        Returns immediately with 202 Accepted.
        The job runs asynchronously; client polls for status.
        """
        async with self._session_factory() as session:
            job = await self._discovery_repo.create_job(
                session=session,
                city=request.city,
                niche=request.niche,
                sources=list(request.sources),
                max_results=request.max_results,
                initiated_by=initiated_by,
            )
            await session.commit()
            job_id = str(job.id)

        background_tasks.add_task(
            run_discovery_job,
            job_id=job_id,
            city=request.city,
            niche=request.niche,
            sources=list(request.sources),
            max_results=request.max_results,
            session_factory=self._session_factory,
            event_dispatcher=self._dispatcher,
        )

        log.info(
            "discovery_job_queued",
            job_id=job_id,
            city=request.city,
            niche=request.niche,
            sources=list(request.sources),
        )
        return await self.get_job(uuid.UUID(job_id))

    async def get_job(self, job_id: uuid.UUID) -> JobResponse:
        """Return current status of a job by ID."""
        async with self._session_factory() as session:
            job = await self._discovery_repo.get_job(session, job_id)
            if not job:
                raise JobNotFoundError(str(job_id))
            return JobResponse.model_validate(job, from_attributes=True)

    async def cancel_job(self, job_id: uuid.UUID) -> JobResponse:
        """
        Mark a job as cancelled.
        The background task checks this flag on its next iteration.
        Cannot cancel completed or failed jobs.
        """
        async with self._session_factory() as session:
            job = await self._discovery_repo.get_job(session, job_id)
            if not job:
                raise JobNotFoundError(str(job_id))
            if job.status in ("completed", "failed", "cancelled", "partial"):
                raise InvalidJobStateError(
                    f"Cannot cancel job in terminal state: {job.status}"
                )
            await self._discovery_repo.update_job_status(
                session, str(job_id), "cancelled"
            )
            await session.commit()
            log.info("discovery_job_cancelled", job_id=str(job_id))
            return await self.get_job(job_id)

    async def list_jobs(
        self,
        city: str | None = None,
        niche: str | None = None,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[JobResponse]:
        """List all jobs with optional filters. Used by admin UI job history."""
        async with self._session_factory() as session:
            jobs = await self._discovery_repo.list_jobs(
                session,
                city=city,
                niche=niche,
                status=status,
                limit=limit,
                offset=offset,
            )
            return [JobResponse.model_validate(j, from_attributes=True) for j in jobs]

    async def list_businesses(
        self,
        city: str | None = None,
        niche: str | None = None,
        status: str | None = None,
        source: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> BusinessListResponse:
        """Paginated business list for admin UI business table."""
        async with self._session_factory() as session:
            businesses, total = await self._business_repo.list_with_count(
                session,
                city=city,
                niche=niche,
                status=status,
                source=source,
                limit=limit,
                offset=offset,
            )
            items = [BusinessSummary.from_orm_business(b) for b in businesses]
            return BusinessListResponse(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    async def get_business(self, business_id: uuid.UUID) -> BusinessDetail:
        """Get full details of a single business."""
        async with self._session_factory() as session:
            business = await self._business_repo.get_business(session, business_id)
            if not business:
                raise BusinessNotFoundError(str(business_id))
            return BusinessDetail.from_orm_business(business)

    async def get_stats(self) -> DiscoveryStats:
        """Compute aggregate statistics for the discovery dashboard."""
        async with self._session_factory() as session:
            jobs = await self._discovery_repo.list_jobs(session, limit=10000)
            jobs_running = sum(1 for j in jobs if j.status == "running")
            jobs_completed = sum(1 for j in jobs if j.status in ("completed", "partial"))
            jobs_failed = sum(1 for j in jobs if j.status == "failed")

            biz_stats = await self._business_repo.get_stats(session)

            return DiscoveryStats(
                total_businesses=biz_stats["total_businesses"],
                total_jobs=len(jobs),
                jobs_running=jobs_running,
                jobs_completed=jobs_completed,
                jobs_failed=jobs_failed,
                businesses_by_source=biz_stats["by_source"],
                businesses_by_status=biz_stats["by_status"],
                top_cities=biz_stats["top_cities"],
            )
