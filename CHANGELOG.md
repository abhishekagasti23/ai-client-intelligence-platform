# Changelog

All notable changes to this project are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

### Added
- Stage 0: Repository Bootstrap — complete engineering foundation
  - Shared library skeleton (config, database, events, logging, security, constants, exceptions, ai, testing)
  - Docker Compose infrastructure (PostgreSQL, Redis, pgAdmin)
  - Alembic migration environment (async, multi-tenant ready)
  - CI/CD skeleton (build, lint, type-check, test, security scan)
  - Documentation: README, GOVERNANCE, ADRs 001–005
  - Developer tooling: Makefile, pre-commit, ruff, black, mypy, pytest
  - Initial database migration (0001): users, tenants, roles, permissions, refresh_tokens

---

## Version History

| Milestone | Version | Description |
|-----------|---------|-------------|
| Stage 0 | 0.1.0 | Repository Bootstrap |
| M2 | 0.2.0 | Platform Core + Business Discovery |
| M3 | 0.3.0 | Additional Discovery Sources |
| M4 | 0.4.0 | Business Intelligence |
| M5 | 0.5.0 | Website Intelligence |
| M6 | 0.6.0 | Competitor Intelligence |
| M7 | 0.7.0 | AI Intelligence Layer |
| M8 | 0.8.0 | AI Audit Engine |
| M9 | 0.9.0 | Lead Scoring |
| M10 | 0.10.0 | Outreach Engine |
| M11 | 0.11.0 | CRM |
| M12 | 0.12.0 | Dashboards |
| M13 | 1.0.0 | Production Hardening |
