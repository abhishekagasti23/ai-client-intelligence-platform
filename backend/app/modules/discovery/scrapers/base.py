"""
AbstractScraper protocol and RawBusiness dataclass.

All scrapers implement the AbstractScraper protocol via structural subtyping.
The orchestrator (tasks.py) only interacts with the protocol.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import AsyncIterator, Protocol, runtime_checkable


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class RawBusiness:
    """
    Immutable value object produced by every scraper.
    All fields are optional except name, city, and source.
    Validation and normalisation occur downstream in the pipeline.
    """
    # Required
    name: str
    city: str
    source: str  # "google_maps" | "justdial"

    # Classification
    category: str = ""
    sub_category: str = ""

    # Contact (raw, not yet normalised)
    phone_raw: list[str] = field(default_factory=list)
    email_raw: list[str] = field(default_factory=list)
    whatsapp_raw: str = ""

    # Location
    address: str = ""
    pin: str = ""
    state: str = ""
    district: str = ""
    lat: float | None = None
    lng: float | None = None

    # Business profile
    website: str = ""
    rating: float | None = None
    review_count: int | None = None
    description: str = ""
    services: list[str] = field(default_factory=list)
    working_hours: dict = field(default_factory=dict)
    photos: list[str] = field(default_factory=list)
    social_links: dict = field(default_factory=dict)

    # Source metadata
    source_url: str = ""
    source_listing_id: str = ""
    google_place_id: str = ""

    # Internal
    scraped_at: datetime = field(default_factory=_utcnow)


@runtime_checkable
class AbstractScraper(Protocol):
    """
    Protocol (structural subtyping) for all scrapers.
    Implement this interface to add a new data source.
    Do NOT inherit from this class — use structural subtyping.
    """

    async def scrape(
        self,
        city: str,
        niche: str,
        max_results: int,
        job_id: str,
    ) -> AsyncIterator[RawBusiness]:
        """
        Yield RawBusiness objects one at a time.
        Never raise for individual record failures — log and continue.
        Raise ScraperFatalError only for unrecoverable conditions.
        """
        ...

    async def setup(self) -> None:
        """Initialise browser / HTTP session. Called once before scrape()."""
        ...

    async def teardown(self) -> None:
        """Release browser / HTTP session. Called once after scrape()."""
        ...


class ScraperFatalError(Exception):
    """Raised when the scraper cannot continue (e.g. blocked, captcha)."""

    def __init__(self, source: str, reason: str, job_id: str) -> None:
        self.source = source
        self.reason = reason
        self.job_id = job_id
        super().__init__(f"Scraper {source} fatal: {reason} (job={job_id})")
