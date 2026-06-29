# AI Client Intelligence & Automation Platform

A nationwide AI-powered client acquisition engine for Indian businesses.

## Overview

This platform discovers, enriches, scores, and outreaches to businesses across India using AI-native automation. It evolves from an agency tool to a full SaaS product through multiple stages.

**Current Stage:** Stage 1 — AI Client Intelligence & Automation Platform

## Quick Start

### Prerequisites
- Python 3.12+
- Docker & Docker Compose
- Node.js 20+
- Make

### First-Time Setup

```bash
# Clone the repository
git clone <repo-url>
cd ai-client-intelligence-platform

# Copy environment template
cp .env.example .env

# Run bootstrap script
./infrastructure/scripts/bootstrap.sh

# Start infrastructure services
docker compose -f docker-compose.infra.yml up -d

# Run database migrations
cd backend && alembic upgrade head

# Start the application
docker compose -f docker-compose.services.yml up
```

### Development

```bash
# Install all dependencies
make install

# Run linting
make lint

# Run type checking
make typecheck

# Run tests
make test

# Run full CI pipeline locally
make ci
```

## Repository Structure

```
ai-client-intelligence-platform/
├── shared/          # Cross-cutting shared libraries
├── backend/         # Modular monolith FastAPI application
├── frontend/        # React admin dashboard
├── infrastructure/  # Docker, Nginx, Postgres configuration
├── migrations/      # Alembic database migrations
├── docs/            # Architecture docs, ADRs, runbooks
├── models/          # Local AI model storage (gitignored)
└── tests/           # End-to-end tests
```

## Architecture

See [docs/architecture/](docs/architecture/) for:
- Architecture Decision Records (ADRs)
- Service interaction diagrams
- Database schema narrative

## Governance

See [GOVERNANCE.md](GOVERNANCE.md) and [docs/governance/](docs/governance/) for the Implementation Governance Framework (IGF) and Repository Integration Blueprint (RIB).

## Pipeline

```
Discover Businesses → Enrich → Analyze Websites → AI Audit → Score → CRM → Outreach → Dashboard
```

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2 |
| Frontend | React 18, TypeScript, Vite |
| Database | PostgreSQL 16 |
| Cache | Redis 7 |
| AI | GPT4All (local), provider-abstracted |
| Infrastructure | Docker Compose |
| Quality | Ruff, Black, MyPy, Pytest |

## License

Private — All rights reserved.
