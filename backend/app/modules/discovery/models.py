"""
SQLAlchemy ORM models for the Discovery module.

Models:
- ScrapingJob: tracks every discovery job
- Business: central data asset — discovered business records

Schema mirrors the EDS businesses and scraping_jobs table specifications.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from shared.database.base import Base
from shared.database.mixins import AuditMixin, TenantMixin, SoftDeleteMixin


class ScrapingJob(Base, AuditMixin, TenantMixin):
    """
    Tracks every discovery job.
    Provides the persistence layer behind the job management API.
    """

    __tablename__ = "scraping_jobs"

    # Job specification (immutable after creation)
    city: Mapped[str] = mapped_column(Text, nullable=False, comment="Target city")
    niche: Mapped[str] = mapped_column(Text, nullable=False, comment="Business niche slug")
    sources: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, comment="Scraper sources: [google_maps, justdial]"
    )
    max_results: Mapped[int] = mapped_column(
        Integer, nullable=False, default=500, comment="Maximum businesses to discover"
    )
    initiated_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True, comment="User who triggered the job"
    )

    # Execution state
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="queued",
        comment="Job status",
    )

    # Progress counters (updated in real-time)
    total_discovered: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_validated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_duplicates: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_failed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_source: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_page: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Timing
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Result and error metadata
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_traceback: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        comment="Per-source counters and additional metadata",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('queued','running','completed','failed','cancelled','partial')",
            name="ck_scraping_jobs_status",
        ),
    )


class Business(Base, AuditMixin, TenantMixin, SoftDeleteMixin):
    """
    Central data asset — one record per discovered unique business.
    Persisted by the discovery pipeline; enriched by M4+.
    """

    __tablename__ = "businesses"

    # Core classification
    name: Mapped[str] = mapped_column(Text, nullable=False, comment="Business name")
    category: Mapped[str] = mapped_column(
        Text, nullable=False, comment="Normalised category slug e.g. dental_clinic"
    )
    sub_category: Mapped[str | None] = mapped_column(Text, nullable=True)
    google_place_id: Mapped[str | None] = mapped_column(
        Text, nullable=True, unique=True, comment="Google Place ID — unique across all sources"
    )

    # Contact (raw; M4 enriches these)
    phone: Mapped[list[str] | None] = mapped_column(
        ARRAY(Text), nullable=True, comment="E.164 normalised phone numbers"
    )
    whatsapp: Mapped[str | None] = mapped_column(Text, nullable=True)
    email: Mapped[list[str] | None] = mapped_column(
        ARRAY(Text), nullable=True, comment="Validated email addresses"
    )

    # Location
    website: Mapped[str | None] = mapped_column(Text, nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    pin: Mapped[str | None] = mapped_column(String(10), nullable=True)
    city: Mapped[str] = mapped_column(Text, nullable=False)
    district: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[str | None] = mapped_column(Text, nullable=True)
    country: Mapped[str] = mapped_column(Text, nullable=False, default="IN")
    lat: Mapped[float | None] = mapped_column(Numeric(10, 8), nullable=True)
    lng: Mapped[float | None] = mapped_column(Numeric(11, 8), nullable=True)

    # Business profile
    rating: Mapped[float | None] = mapped_column(Numeric(2, 1), nullable=True)
    review_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    working_hours: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    photos: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    services: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    social_links: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    # Discovery metadata
    source: Mapped[str] = mapped_column(
        Text, nullable=False, comment="google_maps | justdial"
    )
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_listing_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    fingerprint: Mapped[str] = mapped_column(
        Text, nullable=False, unique=True, comment="SHA-256 dedup fingerprint"
    )

    # Pipeline state
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="discovered"
    )

    # AI audit (Stage 1 JSONB storage; Stage 2 → MongoDB)
    website_audit: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    audit_pdf_path: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint(
            """status IN (
                'discovered','validated','enriched','audited','scored',
                'outreach_queued','outreach_sent','opened','replied',
                'interested','meeting_scheduled','meeting_done',
                'proposal_sent','negotiation','won','onboarding',
                'active_client','disqualified','lost','opted_out'
            )""",
            name="ck_businesses_status",
        ),
    )
