# ADR-001: Use In-Process Events in Stage 1, Redis Streams in Phase 2, Kafka in Phase 3

**Status:** Accepted
**Date:** 2025-01-01
**Deciders:** Platform Lead

## Context
The platform requires event-driven communication between modules. The long-term architecture targets Kafka for high-throughput event streaming. However, Stage 1 is a single-developer pilot on a local machine.

## Decision
- **Stage 1 (now):** In-process Python asyncio event dispatcher (`shared/events/dispatcher.py`). Zero infrastructure, zero latency, no serialization overhead.
- **Phase 2:** Redis Streams with consumer groups. Replace the dispatcher with a Redis-backed publisher. No changes to event publishers or subscribers.
- **Phase 3:** Apache Kafka with Schema Registry. Replace Redis Streams. Again, no changes to business logic.

The `EventPublisher` abstract interface in `shared/events/publisher.py` ensures publisher code is unchanged across all three phases.

## Consequences
- Stage 1 events are lost on process restart (acceptable for pilot).
- Stage 1 cannot fan out to multiple consumers (acceptable, single process).
- Migration to Redis Streams in Phase 2 requires creating one new concrete publisher class.
