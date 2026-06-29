# ADR-005: Modular Monorepo — Single Repository, Single Backend Process

**Status:** Accepted
**Date:** 2025-01-01

## Context
SPEP mandates simplicity for Stage 1. A microservices architecture would require service discovery, inter-service networking, distributed tracing, and significantly more operational overhead for a single developer.

## Decision
Single Git repository (monorepo) with:
- `shared/` — installable Python library, imported by backend
- `backend/` — single FastAPI process with internal modules
- `frontend/` — React application
- `migrations/` — single Alembic migration history for all modules

Modules (`backend/app/modules/*`) are logically separated but run in one process. Each module owns its models, routes, services, and tests. Extraction to microservices in Phase 3 requires only: containerise the module, replace in-process calls with HTTP/gRPC, and replace the event dispatcher with Redis Streams.

## Consequences
- Stage 1: one `uvicorn` process, one PostgreSQL, one Redis.
- Phase 3: extract modules without rewriting business logic.
- Shared state between modules is via PostgreSQL (preferred) or in-memory (for same-request flow).
