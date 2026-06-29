"""
Pipeline stage constants for the AI Client Intelligence Platform.

All pipeline stages, CRM stages, and job statuses are defined here.
Import from this module — never redefine locally.
"""
from __future__ import annotations

from enum import StrEnum


class JobStatus(StrEnum):
    """Status of a background scraping or processing job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIAL = "partial"  # Completed with some errors


TERMINAL_JOB_STATUSES: frozenset[str] = frozenset(
    [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED, JobStatus.PARTIAL]
)

CANCELLABLE_JOB_STATUSES: frozenset[str] = frozenset(
    [JobStatus.PENDING, JobStatus.RUNNING]
)


class BusinessStatus(StrEnum):
    """Lifecycle status of a discovered business record."""

    RAW = "raw"              # Just scraped, not validated
    VALIDATED = "validated"  # Phone/email/address validated
    ENRICHED = "enriched"    # Contact and tech data enriched
    ANALYZED = "analyzed"    # Website and competitor analyzed
    AUDITED = "audited"      # AI audit generated
    SCORED = "scored"        # Lead score assigned
    OUTREACH = "outreach"    # In outreach pipeline
    CLIENT = "client"        # Converted to client
    REJECTED = "rejected"    # Rejected from pipeline (invalid, duplicate, etc.)


# Full CRM pipeline stages — 17 stages as specified in M11
CRM_PIPELINE_STAGES: list[str] = [
    "new_lead",
    "contacted",
    "response_received",
    "interested",
    "demo_scheduled",
    "demo_completed",
    "proposal_sent",
    "negotiation",
    "verbal_commit",
    "contract_sent",
    "contract_signed",
    "invoice_sent",
    "payment_received",
    "onboarding_started",
    "onboarding_completed",
    "active_client",
    "churned",
]

TERMINAL_CRM_STAGES: frozenset[str] = frozenset(
    ["active_client", "churned"]
)

WON_CRM_STAGES: frozenset[str] = frozenset(
    ["payment_received", "onboarding_started", "onboarding_completed", "active_client"]
)


class OutreachChannel(StrEnum):
    """Supported outreach channels."""

    EMAIL = "email"
    WHATSAPP = "whatsapp"
    LINKEDIN = "linkedin"
    INSTAGRAM = "instagram"


class OutreachStatus(StrEnum):
    """Status of an outreach message."""

    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    REPLIED = "replied"
    BOUNCED = "bounced"
    FAILED = "failed"
    OPT_OUT = "opt_out"


class DigitalMaturityTier(StrEnum):
    """Digital maturity classification for a business."""

    NO_PRESENCE = "no_presence"      # No website, no social
    BASIC = "basic"                  # Social only, no website
    DEVELOPING = "developing"        # Basic website, minimal SEO
    ESTABLISHED = "established"      # Good website, some SEO
    ADVANCED = "advanced"            # Strong digital presence
    LEADER = "leader"                # Best-in-class digital


class LeadTier(StrEnum):
    """Lead priority tier for outreach sequencing."""

    PLATINUM = "platinum"   # Score 90-100 — immediate priority
    GOLD = "gold"           # Score 75-89 — high priority
    SILVER = "silver"       # Score 50-74 — medium priority
    BRONZE = "bronze"       # Score 25-49 — low priority
    DISQUALIFIED = "disqualified"  # Score 0-24 — do not contact


# Score thresholds for tier assignment
LEAD_TIER_THRESHOLDS: dict[str, int] = {
    LeadTier.PLATINUM: 90,
    LeadTier.GOLD: 75,
    LeadTier.SILVER: 50,
    LeadTier.BRONZE: 25,
    LeadTier.DISQUALIFIED: 0,
}


def get_lead_tier(score: float) -> LeadTier:
    """Return the lead tier for a given score (0–100)."""
    if score >= LEAD_TIER_THRESHOLDS[LeadTier.PLATINUM]:
        return LeadTier.PLATINUM
    if score >= LEAD_TIER_THRESHOLDS[LeadTier.GOLD]:
        return LeadTier.GOLD
    if score >= LEAD_TIER_THRESHOLDS[LeadTier.SILVER]:
        return LeadTier.SILVER
    if score >= LEAD_TIER_THRESHOLDS[LeadTier.BRONZE]:
        return LeadTier.BRONZE
    return LeadTier.DISQUALIFIED
