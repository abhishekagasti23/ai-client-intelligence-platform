"""
FastAPI router for the Discovery module.

Endpoints:
- POST /api/v1/jobs            Create and start a discovery job
- GET  /api/v1/jobs            List jobs with filters
- GET  /api/v1/jobs/{job_id}   Get job status
- POST /api/v1/jobs/{job_id}/cancel  Cancel a running job
- GET  /api/v1/businesses      List discovered businesses
- GET  /api/v1/businesses/{id} Get business detail
- GET  /api/v1/discovery/stats Aggregate discovery statistics
"""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request

from .service import (
    BusinessNotFoundError,
    DiscoveryService,
    InvalidJobStateError,
    JobNotFoundError,
)
from .schemas import (
    BusinessDetail,
    BusinessListResponse,
    DiscoveryStats,
    JobCreateRequest,
    JobResponse,
)

router = APIRouter(prefix="/api/v1", tags=["discovery"])


def _get_session_factory(request: Request):
    """Get the async session factory from app state."""
    return request.app.state.session_factory


def _get_event_dispatcher(request: Request):
    """Get the event dispatcher from app state."""
    return request.app.state.event_dispatcher


def get_discovery_service(request: Request) -> DiscoveryService:
    """Dependency: construct DiscoveryService from app state."""
    return DiscoveryService(
        session_factory=_get_session_factory(request),
        event_dispatcher=_get_event_dispatcher(request),
    )


# ── Job Management ─────────────────────────────────────────────────────────────


@router.post(
    "/jobs",
    response_model=JobResponse,
    status_code=202,
    summary="Create and start a discovery job",
    description="Triggers an async discovery job. Returns immediately with job ID. Poll /jobs/{id} for status.",
)
async def create_job(
    request: JobCreateRequest,
    background_tasks: BackgroundTasks,
    service: DiscoveryService = Depends(get_discovery_service),
) -> JobResponse:
    """Create and enqueue a new discovery job."""
    return await service.start_job(
        request=request,
        background_tasks=background_tasks,
        initiated_by=None,  # TODO: extract from auth token in M2
    )


@router.get(
    "/jobs",
    response_model=list[JobResponse],
    summary="List discovery jobs",
)
async def list_jobs(
    city: str | None = Query(None, description="Filter by city"),
    niche: str | None = Query(None, description="Filter by niche slug"),
    status: str | None = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: DiscoveryService = Depends(get_discovery_service),
) -> list[JobResponse]:
    """List discovery jobs with optional filters."""
    return await service.list_jobs(
        city=city, niche=niche, status=status, limit=limit, offset=offset
    )


@router.get(
    "/jobs/{job_id}",
    response_model=JobResponse,
    summary="Get discovery job status",
)
async def get_job(
    job_id: UUID,
    service: DiscoveryService = Depends(get_discovery_service),
) -> JobResponse:
    """Get the current status of a discovery job."""
    try:
        return await service.get_job(job_id)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")


@router.post(
    "/jobs/{job_id}/cancel",
    response_model=JobResponse,
    summary="Cancel a running discovery job",
)
async def cancel_job(
    job_id: UUID,
    service: DiscoveryService = Depends(get_discovery_service),
) -> JobResponse:
    """Cancel a queued or running discovery job."""
    try:
        return await service.cancel_job(job_id)
    except JobNotFoundError:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    except InvalidJobStateError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


# ── Business Endpoints ─────────────────────────────────────────────────────────


@router.get(
    "/businesses",
    response_model=BusinessListResponse,
    summary="List discovered businesses",
)
async def list_businesses(
    city: str | None = Query(None, description="Filter by city"),
    niche: str | None = Query(None, description="Filter by niche/category"),
    status: str | None = Query(None, description="Filter by pipeline status"),
    source: str | None = Query(None, description="Filter by source: google_maps | justdial"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    service: DiscoveryService = Depends(get_discovery_service),
) -> BusinessListResponse:
    """Paginated list of discovered businesses with optional filters."""
    return await service.list_businesses(
        city=city,
        niche=niche,
        status=status,
        source=source,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/businesses/{business_id}",
    response_model=BusinessDetail,
    summary="Get business detail",
)
async def get_business(
    business_id: UUID,
    service: DiscoveryService = Depends(get_discovery_service),
) -> BusinessDetail:
    """Get full details of a single business."""
    try:
        return await service.get_business(business_id)
    except BusinessNotFoundError:
        raise HTTPException(status_code=404, detail=f"Business {business_id} not found")


# ── Statistics ─────────────────────────────────────────────────────────────────


@router.get(
    "/discovery/stats",
    response_model=DiscoveryStats,
    summary="Aggregate discovery statistics",
)
async def get_discovery_stats(
    service: DiscoveryService = Depends(get_discovery_service),
) -> DiscoveryStats:
    """Returns aggregate counts and breakdowns for the discovery dashboard."""
    return await service.get_stats()
