"""
Discovery domain events.

EDS event contracts for business discovery.
In Stage 1: in-process dispatch.
In Stage 2: Redis Streams transport (payload unchanged).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_event_id() -> str:
    return str(uuid4())


@dataclass
class BusinessDiscoveredEvent:
    """
    Emitted once for each new business inserted into the DB.
    EDS event type: business.discovered
    """
    event_type: str = "business.discovered"
    event_id: str = field(default_factory=_new_event_id)
    timestamp: str = field(default_factory=_utcnow_iso)

    business_id: str = ""
    city: str = ""
    category: str = ""
    source: str = ""
    job_id: str = ""
    tenant_id: str = "00000000-0000-0000-0000-000000000001"


@dataclass
class JobStartedEvent:
    """Emitted when a discovery job transitions to 'running' state."""
    event_type: str = "job.started"
    event_id: str = field(default_factory=_new_event_id)
    timestamp: str = field(default_factory=_utcnow_iso)

    job_id: str = ""
    city: str = ""
    niche: str = ""
    sources: list[str] = field(default_factory=list)
    initiated_by: str = ""
    tenant_id: str = "00000000-0000-0000-0000-000000000001"


@dataclass
class JobCompletedEvent:
    """Emitted when a discovery job finishes (completed or partial)."""
    event_type: str = "job.completed"
    event_id: str = field(default_factory=_new_event_id)
    timestamp: str = field(default_factory=_utcnow_iso)

    job_id: str = ""
    status: str = ""
    total_discovered: int = 0
    total_validated: int = 0
    duration_seconds: float = 0.0
    tenant_id: str = "00000000-0000-0000-0000-000000000001"


@dataclass
class JobFailedEvent:
    """Emitted when a discovery job fails fatally."""
    event_type: str = "job.failed"
    event_id: str = field(default_factory=_new_event_id)
    timestamp: str = field(default_factory=_utcnow_iso)

    job_id: str = ""
    source: str = ""
    error_type: str = ""
    error_message: str = ""
    tenant_id: str = "00000000-0000-0000-0000-000000000001"
