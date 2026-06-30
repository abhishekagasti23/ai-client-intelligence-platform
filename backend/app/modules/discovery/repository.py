"""
Discovery repositories — all database operations for the Discovery module.

DiscoveryRepository: scraping_jobs table operations
BusinessRepository: businesses table operations

Design:
- All methods are async
- Never raise for expected conditions (duplicate, not-found) — return status
- Raise only for unexpected DB errors after logging
- PII fields never logged in plain text
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import structlog
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Business, ScrapingJob
from .scrapers.base import RawBusiness

log = structlog.get_logger(__name__)


class DiscoveryRepository:
    """
    Repository for ScrapingJob operations.
    Manages job lifecycle: create → running → completed/failed/cancelled.
    """

    async def create_job(
        self,
        session: AsyncSession,
        city: str,
        niche: str,
        sources: list[str],
        max_results: int,
        initiated_by: uuid.UUID | None = None,
    ) -> ScrapingJob:
        """Create a new scraping job in 'queued' state."""
        job = ScrapingJob(
            city=city,
            niche=niche,
            sources=sources,
            max_results=max_results,
            initiated_by=initiated_by,
            status="queued",
            metadata_={},
        )
        session.add(job)
        await session.flush()
        log.info("scraping_job_created", job_id=str(job.id), city=city, niche=niche)
        return job

    async def get_job(
        self,
        session: AsyncSession,
        job_id: uuid.UUID | str,
    ) -> ScrapingJob | None:
        """Retrieve a single job by ID. Returns None if not found."""
        if isinstance(job_id, str):
            job_id = uuid.UUID(job_id)
        result = await session.get(ScrapingJob, job_id)
        return result

    async def list_jobs(
        self,
        session: AsyncSession,
        city: str | None = None,
        niche: str | None = None,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ScrapingJob]:
        """List jobs with optional filters, ordered by created_at DESC."""
        stmt = select(ScrapingJob).order_by(ScrapingJob.created_at.desc())
        if city:
            stmt = stmt.where(ScrapingJob.city.ilike(f"%{city}%"))
        if niche:
            stmt = stmt.where(ScrapingJob.niche == niche)
        if status:
            stmt = stmt.where(ScrapingJob.status == status)
        stmt = stmt.limit(limit).offset(offset)
        result = await session.execute(stmt)
        return list(result.scalars().all())

    async def update_job_status(
        self,
        session: AsyncSession,
        job_id: str,
        status: str,
        error_message: str | None = None,
        error_traceback: str | None = None,
    ) -> None:
        """Update a job's status field."""
        values: dict[str, Any] = {"status": status}
        if status == "running":
            values["started_at"] = datetime.now(timezone.utc)
        if error_message:
            values["error_message"] = error_message
        if error_traceback:
            values["error_traceback"] = error_traceback

        stmt = (
            update(ScrapingJob)
            .where(ScrapingJob.id == uuid.UUID(job_id))
            .values(**values)
        )
        await session.execute(stmt)

    async def update_job_current_source(
        self,
        session: AsyncSession,
        job_id: str,
        current_source: str,
    ) -> None:
        """Update which source is currently being scraped."""
        stmt = (
            update(ScrapingJob)
            .where(ScrapingJob.id == uuid.UUID(job_id))
            .values(current_source=current_source)
        )
        await session.execute(stmt)

    async def update_job_counters(
        self,
        session: AsyncSession,
        job_id: str,
        counters: dict[str, int],
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Flush live progress counters to the database."""
        values: dict[str, Any] = {
            "total_discovered": counters.get("discovered", 0),
            "total_validated": counters.get("validated", 0),
            "total_duplicates": counters.get("duplicates", 0),
            "total_failed": counters.get("failed", 0),
        }
        if metadata:
            values["metadata_"] = metadata
        stmt = (
            update(ScrapingJob)
            .where(ScrapingJob.id == uuid.UUID(job_id))
            .values(**values)
        )
        await session.execute(stmt)

    async def complete_job(
        self,
        session: AsyncSession,
        job_id: str,
        status: str,
        counters: dict[str, int],
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Mark job as complete with final counters."""
        values: dict[str, Any] = {
            "status": status,
            "completed_at": datetime.now(timezone.utc),
            "total_discovered": counters.get("discovered", 0),
            "total_validated": counters.get("validated", 0),
            "total_duplicates": counters.get("duplicates", 0),
            "total_failed": counters.get("failed", 0),
        }
        if metadata:
            values["metadata_"] = metadata
        stmt = (
            update(ScrapingJob)
            .where(ScrapingJob.id == uuid.UUID(job_id))
            .values(**values)
        )
        await session.execute(stmt)

    async def fail_job(
        self,
        session: AsyncSession,
        job_id: str,
        error_message: str,
        error_traceback: str | None = None,
    ) -> None:
        """Mark a job as failed with error details."""
        values: dict[str, Any] = {
            "status": "failed",
            "completed_at": datetime.now(timezone.utc),
            "error_message": error_message,
        }
        if error_traceback:
            values["error_traceback"] = error_traceback
        stmt = (
            update(ScrapingJob)
            .where(ScrapingJob.id == uuid.UUID(job_id))
            .values(**values)
        )
        await session.execute(stmt)


class BusinessRepository:
    """
    Repository for Business CRUD operations.
    Handles deduplication via fingerprint checks and DB constraint catches.
    """

    async def upsert_business(
        self,
        session: AsyncSession,
        raw: RawBusiness,
        validated_phones: list[str],
        validated_emails: list[str],
        fingerprint: str,
    ) -> tuple[Business | None, str]:
        """
        Insert a new business or detect duplicate.
        Returns (Business, "inserted" | "duplicate" | "error").
        Never raises. Caller uses the status string to update job counters.

        Deduplication:
        1. SELECT by fingerprint → "duplicate" if found
        2. INSERT → catch IntegrityError → "duplicate" on constraint violation
        """
        # Step 1: Check for exact fingerprint match
        existing = await session.scalar(
            select(Business).where(Business.fingerprint == fingerprint)
        )
        if existing:
            log.debug(
                "business_duplicate_exact",
                fingerprint=fingerprint[:16],
                existing_id=str(existing.id),
            )
            return None, "duplicate"

        # Step 2: Attempt insert
        # google_place_id must be None (not "") to avoid unique constraint conflict
        google_place_id = raw.google_place_id or None

        business = Business(
            name=raw.name,
            city=raw.city,
            category=raw.category,
            sub_category=raw.sub_category or None,
            google_place_id=google_place_id,
            phone=validated_phones or None,
            email=validated_emails or None,
            whatsapp=raw.whatsapp_raw or None,
            address=raw.address or None,
            pin=raw.pin or None,
            state=raw.state or None,
            district=raw.district or None,
            lat=raw.lat,
            lng=raw.lng,
            website=raw.website or None,
            rating=raw.rating,
            review_count=raw.review_count,
            description=raw.description or None,
            services=raw.services or None,
            photos=raw.photos or None,
            working_hours=raw.working_hours or {},
            social_links=raw.social_links or {},
            source=raw.source,
            source_url=raw.source_url or None,
            source_listing_id=raw.source_listing_id or None,
            fingerprint=fingerprint,
            status="validated",
            website_audit={},
        )
        session.add(business)
        try:
            await session.flush()  # Triggers constraint check
            log.debug(
                "business_inserted",
                business_id=str(business.id),
                has_phone=bool(validated_phones),
                has_email=bool(validated_emails),
            )
            return business, "inserted"
        except IntegrityError:
            await session.rollback()
            log.info("business_duplicate_on_insert", fingerprint=fingerprint[:16])
            return None, "duplicate"
        except Exception as exc:
            await session.rollback()
            log.error("business_insert_error", error=str(exc))
            return None, "error"

    async def get_business(
        self,
        session: AsyncSession,
        business_id: uuid.UUID | str,
    ) -> Business | None:
        """Get a single business by ID."""
        if isinstance(business_id, str):
            business_id = uuid.UUID(business_id)
        return await session.get(Business, business_id)

    async def list_with_count(
        self,
        session: AsyncSession,
        city: str | None = None,
        niche: str | None = None,
        status: str | None = None,
        source: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Business], int]:
        """
        Paginated business list with total count.
        Returns (businesses, total_count).
        """
        base_stmt = select(Business).where(Business.deleted_at.is_(None))

        if city:
            base_stmt = base_stmt.where(Business.city.ilike(f"%{city}%"))
        if niche:
            base_stmt = base_stmt.where(Business.category == niche)
        if status:
            base_stmt = base_stmt.where(Business.status == status)
        if source:
            base_stmt = base_stmt.where(Business.source == source)

        # Count query
        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = await session.scalar(count_stmt) or 0

        # Data query
        data_stmt = (
            base_stmt.order_by(Business.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await session.execute(data_stmt)
        businesses = list(result.scalars().all())

        return businesses, int(total)

    async def get_stats(
        self,
        session: AsyncSession,
    ) -> dict[str, Any]:
        """Compute aggregate statistics for the discovery dashboard."""
        total = await session.scalar(
            select(func.count(Business.id)).where(Business.deleted_at.is_(None))
        ) or 0

        # By source
        source_rows = await session.execute(
            select(Business.source, func.count(Business.id))
            .where(Business.deleted_at.is_(None))
            .group_by(Business.source)
        )
        by_source = {row[0]: row[1] for row in source_rows}

        # By status
        status_rows = await session.execute(
            select(Business.status, func.count(Business.id))
            .where(Business.deleted_at.is_(None))
            .group_by(Business.status)
        )
        by_status = {row[0]: row[1] for row in status_rows}

        # Top cities
        city_rows = await session.execute(
            select(Business.city, func.count(Business.id).label("count"))
            .where(Business.deleted_at.is_(None))
            .group_by(Business.city)
            .order_by(func.count(Business.id).desc())
            .limit(10)
        )
        top_cities = [{"city": row[0], "count": row[1]} for row in city_rows]

        return {
            "total_businesses": int(total),
            "by_source": by_source,
            "by_status": by_status,
            "top_cities": top_cities,
        }
