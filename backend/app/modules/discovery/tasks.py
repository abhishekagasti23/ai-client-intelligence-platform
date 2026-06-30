"""
Discovery background task orchestrator.

run_discovery_job() is the core background task.
It receives all dependencies as arguments (no global state).
It iterates over the requested sources sequentially, running each scraper.
For each RawBusiness yielded, it validates contacts, computes a fingerprint,
and persists the record. Updates job counters every N records.

Never raises — all errors are logged; job status set to failed or partial.
"""
from __future__ import annotations

import time
import traceback
import uuid
from typing import Any

import structlog

from .scrapers.base import RawBusiness, ScraperFatalError
from .scrapers.google_maps import GoogleMapsScraper
from .scrapers.justdial import JustDialScraper
from .validators.phone import PhoneValidator
from .validators.email import EmailValidator
from .dedup.fingerprint import FingerprintEngine
from .repository import DiscoveryRepository, BusinessRepository
from .events.business import (
    BusinessDiscoveredEvent,
    JobStartedEvent,
    JobCompletedEvent,
    JobFailedEvent,
)

log = structlog.get_logger(__name__)

SCRAPER_REGISTRY: dict[str, type] = {
    "google_maps": GoogleMapsScraper,
    "justdial": JustDialScraper,
}

COUNTER_FLUSH_EVERY = 10  # Update DB counters every N records


async def run_discovery_job(
    job_id: str,
    city: str,
    niche: str,
    sources: list[str],
    max_results: int,
    session_factory: Any,
    event_dispatcher: Any,
) -> None:
    """
    Main background task for business discovery.
    Runs all requested scrapers sequentially.
    Updates job status and counters throughout.
    Never raises — all errors logged; job status set to failed or partial.
    """
    discovery_repo = DiscoveryRepository()
    business_repo = BusinessRepository()
    phone_validator = PhoneValidator()
    email_validator = EmailValidator()
    fingerprint_eng = FingerprintEngine()

    counters: dict[str, int] = {
        "discovered": 0,
        "validated": 0,
        "duplicates": 0,
        "failed": 0,
    }
    per_source: dict[str, dict] = {}
    start_time = time.monotonic()
    headless = True

    # Mark job as running
    async with session_factory() as session:
        await discovery_repo.update_job_status(session, job_id, "running")
        await session.commit()

    # Emit job started event
    await _safe_emit(
        event_dispatcher,
        JobStartedEvent(
            job_id=job_id,
            city=city,
            niche=niche,
            sources=sources,
        ),
    )

    for source in sources:
        scraper_cls = SCRAPER_REGISTRY.get(source)
        if not scraper_cls:
            log.warning("unknown_scraper_source", source=source, job_id=job_id)
            continue

        per_source[source] = {"found": 0, "duped": 0, "failed": 0}

        # GoogleMapsScraper accepts headless kwarg; JustDial doesn't
        if source == "google_maps":
            scraper = scraper_cls(headless=headless)
        else:
            scraper = scraper_cls()

        try:
            await scraper.setup()
            log.info("scraper_started", source=source, city=city, niche=niche, job_id=job_id)

            async with session_factory() as session:
                await discovery_repo.update_job_current_source(session, job_id, source)
                await session.commit()

            # Allocate max_results equally across sources
            source_limit = max(10, max_results // len(sources))

            async for raw in scraper.scrape(
                city=city,
                niche=niche,
                max_results=source_limit,
                job_id=job_id,
            ):
                # Check for cancellation before processing each record
                if await _is_cancelled(session_factory, discovery_repo, job_id):
                    log.info("job_cancelled_during_run", job_id=job_id)
                    return

                result = await _process_raw_business(
                    raw=raw,
                    phone_validator=phone_validator,
                    email_validator=email_validator,
                    fingerprint_eng=fingerprint_eng,
                    business_repo=business_repo,
                    session_factory=session_factory,
                    event_dispatcher=event_dispatcher,
                    job_id=job_id,
                )

                counters["discovered"] += 1
                per_source[source]["found"] += 1

                if result == "inserted":
                    counters["validated"] += 1
                elif result == "duplicate":
                    counters["duplicates"] += 1
                    per_source[source]["duped"] += 1
                elif result == "error":
                    counters["failed"] += 1
                    per_source[source]["failed"] += 1

                # Flush counters every N records for real-time UI polling
                if counters["discovered"] % COUNTER_FLUSH_EVERY == 0:
                    await _flush_counters(
                        session_factory, discovery_repo,
                        job_id, counters, per_source,
                    )

        except ScraperFatalError as exc:
            log.error(
                "scraper_fatal_error",
                source=source,
                reason=exc.reason,
                job_id=job_id,
            )
            per_source[source]["error"] = exc.reason
            await _safe_emit(
                event_dispatcher,
                JobFailedEvent(
                    job_id=job_id,
                    source=source,
                    error_type="ScraperFatalError",
                    error_message=exc.reason,
                ),
            )
        except Exception as exc:
            tb = traceback.format_exc()
            log.error(
                "scraper_unexpected_error",
                source=source,
                error=str(exc),
                job_id=job_id,
            )
            per_source[source]["error"] = str(exc)
            async with session_factory() as session:
                await discovery_repo.fail_job(
                    session=session,
                    job_id=job_id,
                    error_message=str(exc),
                    error_traceback=tb[:5000],
                )
                await session.commit()
        finally:
            try:
                await scraper.teardown()
            except Exception:
                pass

    # Final status update
    final_status = "completed" if counters["failed"] == 0 else "partial"
    duration_seconds = time.monotonic() - start_time

    async with session_factory() as session:
        await discovery_repo.complete_job(
            session=session,
            job_id=job_id,
            status=final_status,
            counters=counters,
            metadata={"per_source": per_source, "duration_seconds": round(duration_seconds, 1)},
        )
        await session.commit()

    await _safe_emit(
        event_dispatcher,
        JobCompletedEvent(
            job_id=job_id,
            status=final_status,
            total_discovered=counters["discovered"],
            total_validated=counters["validated"],
            duration_seconds=duration_seconds,
        ),
    )

    log.info(
        "discovery_job_finished",
        job_id=job_id,
        status=final_status,
        discovered=counters["discovered"],
        validated=counters["validated"],
        duplicates=counters["duplicates"],
        failed=counters["failed"],
        duration_seconds=round(duration_seconds, 1),
    )


async def _process_raw_business(
    raw: RawBusiness,
    phone_validator: PhoneValidator,
    email_validator: EmailValidator,
    fingerprint_eng: FingerprintEngine,
    business_repo: BusinessRepository,
    session_factory: Any,
    event_dispatcher: Any,
    job_id: str,
) -> str:
    """
    Process one RawBusiness: validate → fingerprint → persist → event.
    Returns "inserted" | "duplicate" | "error".
    """
    # Validate contacts
    validated_phones = phone_validator.validate_list(raw.phone_raw)
    validated_emails = await email_validator.validate_list(raw.email_raw)

    # Compute fingerprint
    primary_phone = validated_phones[0] if validated_phones else ""
    fingerprint = fingerprint_eng.compute(
        name=raw.name,
        city=raw.city,
        primary_phone=primary_phone,
    )

    # Persist
    async with session_factory() as session:
        business, status = await business_repo.upsert_business(
            session=session,
            raw=raw,
            validated_phones=validated_phones,
            validated_emails=validated_emails,
            fingerprint=fingerprint,
        )
        if business:
            await session.commit()
            # Emit event for M4+ consumers
            await _safe_emit(
                event_dispatcher,
                BusinessDiscoveredEvent(
                    business_id=str(business.id),
                    city=business.city,
                    category=business.category,
                    source=business.source,
                    job_id=job_id,
                ),
            )
        return status


async def _is_cancelled(
    session_factory: Any,
    repo: DiscoveryRepository,
    job_id: str,
) -> bool:
    """Check if job has been cancelled. Checked before each record."""
    async with session_factory() as session:
        job = await repo.get_job(session, uuid.UUID(job_id))
        return job is not None and job.status == "cancelled"


async def _flush_counters(
    session_factory: Any,
    repo: DiscoveryRepository,
    job_id: str,
    counters: dict[str, int],
    per_source: dict[str, dict],
) -> None:
    """Write live counters to DB for real-time UI polling."""
    try:
        async with session_factory() as session:
            await repo.update_job_counters(
                session=session,
                job_id=job_id,
                counters=counters,
                metadata={"per_source": per_source},
            )
            await session.commit()
    except Exception as exc:
        log.warning("counter_flush_failed", job_id=job_id, error=str(exc))


async def _safe_emit(dispatcher: Any, event: Any) -> None:
    """Emit an event, catching and logging any errors."""
    try:
        if hasattr(dispatcher, "emit"):
            await dispatcher.emit(event)
        elif hasattr(dispatcher, "publish"):
            await dispatcher.publish(event)
    except Exception as exc:
        log.warning("event_emit_failed", event_type=getattr(event, "event_type", "unknown"), error=str(exc))
