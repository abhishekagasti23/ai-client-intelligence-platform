"""
Pydantic schemas for the Discovery module.

Covers:
- JobCreateRequest: validated job creation payload
- JobResponse: job status returned to the API
- BusinessSummary: paginated business list item
- BusinessDetail: full business detail view
- BusinessListResponse: paginated list wrapper
- DiscoveryStats: aggregate statistics endpoint
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

VALID_SOURCES = Literal["google_maps", "justdial"]

VALID_JOB_STATUSES = Literal[
    "queued", "running", "completed", "failed", "cancelled", "partial"
]


class JobCreateRequest(BaseModel):
    """Request body for POST /api/v1/jobs."""

    city: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Target city name in English. E.g. 'Bengaluru'",
    )
    niche: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Business niche slug. E.g. 'dental_clinic'",
    )
    sources: list[VALID_SOURCES] = Field(
        default=["google_maps", "justdial"],
        min_length=1,
        description="Which scrapers to run. At least one required.",
    )
    max_results: int = Field(
        default=500,
        ge=10,
        le=2000,
        description="Max businesses to discover across all sources",
    )

    @field_validator("city")
    @classmethod
    def validate_city(cls, v: str) -> str:
        return v.strip().title()

    @field_validator("niche")
    @classmethod
    def validate_niche(cls, v: str) -> str:
        return v.strip().lower().replace(" ", "_")

    @field_validator("sources")
    @classmethod
    def deduplicate_sources(cls, v: list) -> list:
        return list(dict.fromkeys(v))  # Preserve order, remove dupes


class JobResponse(BaseModel):
    """Job status response — used for all job-related endpoints."""

    id: UUID
    city: str
    niche: str
    sources: list[str]
    max_results: int
    status: VALID_JOB_STATUSES
    total_discovered: int
    total_validated: int
    total_duplicates: int
    total_failed: int
    current_source: str | None
    current_page: int
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None
    metadata: dict[str, Any] = Field(default_factory=dict, alias="metadata_")

    model_config = {"from_attributes": True, "populate_by_name": True}


class BusinessSummary(BaseModel):
    """Single business item in paginated list response."""

    id: UUID
    name: str
    category: str
    city: str
    state: str | None
    address: str | None
    website: str | None
    rating: float | None
    review_count: int | None
    source: str
    status: str
    has_phone: bool
    has_email: bool
    created_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_business(cls, b: Any) -> "BusinessSummary":
        """Build from a Business ORM instance."""
        return cls(
            id=b.id,
            name=b.name,
            category=b.category,
            city=b.city,
            state=b.state,
            address=b.address,
            website=b.website,
            rating=float(b.rating) if b.rating is not None else None,
            review_count=b.review_count,
            source=b.source,
            status=b.status,
            has_phone=bool(b.phone and len(b.phone) > 0),
            has_email=bool(b.email and len(b.email) > 0),
            created_at=b.created_at,
        )


class BusinessDetail(BaseModel):
    """Full business detail returned by GET /api/v1/businesses/{id}."""

    id: UUID
    name: str
    category: str
    sub_category: str | None
    city: str
    state: str | None
    district: str | None
    address: str | None
    pin: str | None
    country: str
    lat: float | None
    lng: float | None
    website: str | None
    phone: list[str] | None
    email: list[str] | None
    whatsapp: str | None
    rating: float | None
    review_count: int | None
    description: str | None
    services: list[str] | None
    working_hours: dict
    social_links: dict
    source: str
    source_url: str | None
    status: str
    fingerprint: str
    google_place_id: str | None
    website_audit: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_business(cls, b: Any) -> "BusinessDetail":
        return cls(
            id=b.id,
            name=b.name,
            category=b.category,
            sub_category=b.sub_category,
            city=b.city,
            state=b.state,
            district=b.district,
            address=b.address,
            pin=b.pin,
            country=b.country,
            lat=float(b.lat) if b.lat is not None else None,
            lng=float(b.lng) if b.lng is not None else None,
            website=b.website,
            phone=b.phone,
            email=b.email,
            whatsapp=b.whatsapp,
            rating=float(b.rating) if b.rating is not None else None,
            review_count=b.review_count,
            description=b.description,
            services=b.services,
            working_hours=b.working_hours or {},
            social_links=b.social_links or {},
            source=b.source,
            source_url=b.source_url,
            status=b.status,
            fingerprint=b.fingerprint,
            google_place_id=b.google_place_id,
            website_audit=b.website_audit or {},
            created_at=b.created_at,
            updated_at=b.updated_at,
        )


class BusinessListResponse(BaseModel):
    """Paginated business list response."""

    items: list[BusinessSummary]
    total: int
    limit: int
    offset: int


class DiscoveryStats(BaseModel):
    """Aggregate statistics for the discovery dashboard."""

    total_businesses: int
    total_jobs: int
    jobs_running: int
    jobs_completed: int
    jobs_failed: int
    businesses_by_source: dict[str, int]
    businesses_by_status: dict[str, int]
    top_cities: list[dict[str, Any]]
