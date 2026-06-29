"""Platform-wide constants and enumerations."""
from shared.constants.platform import (
    INDIAN_STATES,
    TIER_1_CITIES,
    TIER_2_CITIES,
    TARGET_BUSINESS_NICHES,
    DISCOVERY_SOURCES,
    DEFAULT_COUNTRY_CODE,
    DEFAULT_PAGE_SIZE,
    MAX_PAGE_SIZE,
)
from shared.constants.pipeline_stages import (
    JobStatus,
    BusinessStatus,
    CRM_PIPELINE_STAGES,
    OutreachChannel,
    OutreachStatus,
    DigitalMaturityTier,
    LeadTier,
    TERMINAL_JOB_STATUSES,
    get_lead_tier,
)

__all__ = [
    "INDIAN_STATES",
    "TIER_1_CITIES",
    "TIER_2_CITIES",
    "TARGET_BUSINESS_NICHES",
    "DISCOVERY_SOURCES",
    "DEFAULT_COUNTRY_CODE",
    "DEFAULT_PAGE_SIZE",
    "MAX_PAGE_SIZE",
    "JobStatus",
    "BusinessStatus",
    "CRM_PIPELINE_STAGES",
    "OutreachChannel",
    "OutreachStatus",
    "DigitalMaturityTier",
    "LeadTier",
    "TERMINAL_JOB_STATUSES",
    "get_lead_tier",
]
