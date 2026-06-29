"""
Event models and publisher interface for the AI Client Intelligence Platform.

Implements IGF §9 event governance.
All domain events use the canonical EventMetadata envelope.

Event naming convention: {domain}.{entity}.{action}
Examples:
  discovery.business.discovered
  discovery.business.validated
  intelligence.business.enriched
  website.analysis.completed
  audit.audit.generated
  scoring.lead.scored
  outreach.sequence.started
  outreach.message.sent
  crm.pipeline.stage_changed
  crm.deal.won
"""
from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class EventMetadata(BaseModel):
    """
    Canonical event envelope — wraps every domain event.

    The envelope fields are fixed and must never change without a major
    version bump (IGF §9.2). Business data goes in the `payload` field.
    """

    event_id: uuid.UUID = Field(
        default_factory=uuid.uuid4,
        description="Unique event identifier",
    )
    event_type: str = Field(
        description="Canonical event name: {domain}.{entity}.{action}",
    )
    event_version: str = Field(
        default="1.0",
        description="Schema version for this event type",
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when the event was published",
    )
    source_service: str = Field(
        description="Name of the service that published this event",
    )
    tenant_id: str = Field(
        default="00000000-0000-0000-0000-000000000001",
        description="Tenant context — Stage 1 uses default tenant",
    )
    correlation_id: str | None = Field(
        default=None,
        description="Request correlation ID for distributed tracing",
    )
    payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Event-specific payload data",
    )

    model_config = {"frozen": True}  # Events are immutable once created


class DomainEvent(BaseModel):
    """
    Base class for all domain events.

    Concrete events inherit from this and define their payload fields.
    They are wrapped in EventMetadata before publishing.
    """

    def to_envelope(
        self,
        event_type: str,
        source_service: str,
        correlation_id: str | None = None,
        tenant_id: str = "00000000-0000-0000-0000-000000000001",
    ) -> EventMetadata:
        """Wrap this event in the canonical EventMetadata envelope."""
        return EventMetadata(
            event_type=event_type,
            source_service=source_service,
            tenant_id=tenant_id,
            correlation_id=correlation_id,
            payload=self.model_dump(),
        )


# ── Canonical Event Type Constants ────────────────────────────────────────────
# All event type strings — import these, never hardcode event names.


class EventTypes:
    """Canonical event type name registry."""

    # Discovery events (M2/M3)
    BUSINESS_DISCOVERED = "discovery.business.discovered"
    BUSINESS_VALIDATED = "discovery.business.validated"
    JOB_STARTED = "discovery.job.started"
    JOB_COMPLETED = "discovery.job.completed"
    JOB_FAILED = "discovery.job.failed"

    # Business Intelligence events (M4)
    BUSINESS_ENRICHED = "intelligence.business.enriched"

    # Website Intelligence events (M5)
    WEBSITE_ANALYSIS_COMPLETED = "website.analysis.completed"
    WEBSITE_ANALYSIS_FAILED = "website.analysis.failed"

    # Competitor Intelligence events (M6)
    COMPETITOR_ANALYSIS_COMPLETED = "competitor.analysis.completed"

    # AI Intelligence events (M7)
    EMBEDDING_GENERATED = "ai.embedding.generated"

    # Audit events (M8)
    AUDIT_GENERATED = "audit.audit.generated"
    AUDIT_FAILED = "audit.audit.failed"

    # Scoring events (M9)
    LEAD_SCORED = "scoring.lead.scored"

    # Outreach events (M10)
    SEQUENCE_STARTED = "outreach.sequence.started"
    MESSAGE_SENT = "outreach.message.sent"
    MESSAGE_BOUNCED = "outreach.message.bounced"
    OPT_OUT_REGISTERED = "outreach.opt_out.registered"

    # CRM events (M11)
    PIPELINE_STAGE_CHANGED = "crm.pipeline.stage_changed"
    DEAL_WON = "crm.deal.won"
    DEAL_LOST = "crm.deal.lost"
