# ADR-002: Add tenant_id to All Business Data Tables from Day One

**Status:** Accepted
**Date:** 2025-01-01
**Deciders:** Platform Lead

## Context
Phase 2 requires multi-tenancy. Adding `tenant_id` to existing tables after launch requires a breaking migration, data backfill, and downtime.

## Decision
Add `tenant_id` (UUID, non-null, indexed) to every business data table from the first migration. In Stage 1, all records use `DEFAULT_TENANT_ID = 00000000-0000-0000-0000-000000000001`. The `TenantMixin` in `shared/database/mixins.py` automates this.

## Consequences
- Every table has a `tenant_id` column with a sensible default — no application change needed.
- Phase 2 multi-tenancy: enable by removing the default, adding Row-Level Security policies, and injecting `tenant_id` from JWT claims.
- Slight storage overhead (16 bytes per row) — acceptable.
