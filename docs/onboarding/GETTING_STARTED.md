# Getting Started — AI Client Intelligence Platform

Welcome. This guide gets you from a fresh clone to a running local development environment in under 15 minutes.

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.12+ | [python.org](https://python.org) |
| Docker | Latest | [docker.com](https://docker.com) |
| Docker Compose | v2+ | Included with Docker Desktop |
| Node.js | 20+ | [nodejs.org](https://nodejs.org) |
| Git | Any | System package manager |

## Step 1 — Clone and Bootstrap

```bash
git clone <repo-url> ai-client-intelligence-platform
cd ai-client-intelligence-platform
./infrastructure/scripts/bootstrap.sh
```

The bootstrap script:
1. Copies `.env.example` to `.env`
2. Creates a Python virtual environment
3. Installs all Python and Node dependencies
4. Starts PostgreSQL and Redis via Docker Compose
5. Runs the initial database migration

## Step 2 — Start Development Servers

Open two terminals:

**Terminal 1 — Backend:**
```bash
source .venv/bin/activate
make backend-dev
```
Backend available at: http://localhost:8000
API docs: http://localhost:8000/docs

**Terminal 2 — Frontend:**
```bash
make frontend-dev
```
Frontend available at: http://localhost:5173

## Step 3 — Verify the Setup

```bash
# Run the test suite
make test

# Run the full CI pipeline locally
make ci

# Check health endpoints
curl http://localhost:8000/health
curl http://localhost:8000/ready
```

## Environment Variables

All configuration is driven by environment variables. The `.env.example` file
documents every variable with its type and default.

**Critical variables for local development:**

```bash
APP_ENV=development
DATABASE_URL=postgresql+asyncpg://ai_platform:dev_password@localhost:5432/ai_platform
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=<change-me-at-least-32-chars>
AI_PROVIDER=mock   # Use 'local' once you have a model downloaded
```

## AI Model Setup (Optional for Stage 0)

For local AI inference, download a GGUF model:

```bash
# Using GPT4All Python
python3 -c "
from gpt4all import GPT4All
model = GPT4All('mistral-7b-instruct-v0.1.Q4_0.gguf', allow_download=True, model_path='./models')
print('Model downloaded successfully')
"
```

Then set `AI_PROVIDER=local` in `.env`.

Alternatively, install [LM Studio](https://lmstudio.ai), load any GGUF model, start the server on port 1234, and set `AI_PROVIDER=local` (the local provider auto-detects LM Studio when no .gguf file is found).

## Useful Commands

```bash
make help              # Show all available commands
make lint              # Run Ruff linter
make typecheck         # Run MyPy
make test              # Run all tests
make test-unit         # Fast unit tests only
make infra-up          # Start infrastructure
make infra-down        # Stop infrastructure
make migrate           # Run pending migrations
make db-reset          # Reset test database
make seed              # Seed development data
```

## Repository Structure

```
shared/          → Cross-cutting libraries (config, database, auth, AI)
backend/         → FastAPI modular monolith
frontend/        → React admin dashboard
migrations/      → Alembic database migrations
infrastructure/  → Docker, Nginx, scripts
docs/            → ADRs, runbooks, API specs
```

## Governance

Before making changes, read:
- [GOVERNANCE.md](../../GOVERNANCE.md) — governance overview
- [IGF](../governance/IGF_v1.0.md) — engineering constitution
- [RIB](../governance/RIB_v1.0.md) — what goes where

## Getting Help

- Architecture questions: check `docs/architecture/adr/`
- API questions: http://localhost:8000/docs (once backend is running)
- Database schema: `docs/architecture/database-schema.md`
