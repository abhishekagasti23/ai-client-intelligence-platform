# AI Client Intelligence Platform — Developer Workflow
# =====================================================

.PHONY: help install lint typecheck test test-unit test-integration test-e2e \
        ci format clean infra-up infra-down services-up services-down \
        migrate migrate-create db-reset seed pre-commit-install \
        backend-dev frontend-dev docker-build

# Default target
.DEFAULT_GOAL := help

PYTHON := python3.12
PIP    := pip
PYTEST := pytest
RUFF   := ruff
MYPY   := mypy
BLACK  := black

# ──────────────────────────────────────────────
# Help
# ──────────────────────────────────────────────
help: ## Show this help message
	@echo ""
	@echo "AI Client Intelligence Platform — Make Targets"
	@echo "================================================"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-25s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ──────────────────────────────────────────────
# Setup
# ──────────────────────────────────────────────
install: ## Install all Python and Node dependencies
	@echo "Installing Python dependencies..."
	cd backend && $(PIP) install -e ".[dev]"
	cd shared && $(PIP) install -e ".[dev]"
	@echo "Installing Node dependencies..."
	cd frontend/admin-dashboard && npm install
	@echo "Done."

pre-commit-install: ## Install pre-commit hooks
	pre-commit install
	pre-commit install --hook-type commit-msg

# ──────────────────────────────────────────────
# Code Quality
# ──────────────────────────────────────────────
lint: ## Run Ruff linter on all Python code
	$(RUFF) check shared/ backend/ migrations/
	@echo "Lint passed ✓"

format: ## Run Black formatter on all Python code
	$(BLACK) shared/ backend/ migrations/
	$(RUFF) check --fix shared/ backend/ migrations/
	@echo "Format complete ✓"

format-check: ## Check formatting without modifying files
	$(BLACK) --check shared/ backend/ migrations/
	@echo "Format check passed ✓"

typecheck: ## Run MyPy type checker
	$(MYPY) shared/ backend/app/ --config-file pyproject.toml
	@echo "Type check passed ✓"

# ──────────────────────────────────────────────
# Testing
# ──────────────────────────────────────────────
test: ## Run all tests with coverage
	$(PYTEST) backend/tests/ tests/ -v --cov=backend/app --cov=shared \
		--cov-report=term-missing --cov-report=xml:coverage.xml

test-unit: ## Run unit tests only (fast)
	$(PYTEST) backend/tests/unit/ -v -x --tb=short

test-integration: ## Run integration tests (requires running infra)
	$(PYTEST) backend/tests/integration/ -v --tb=short

test-e2e: ## Run end-to-end tests (requires full stack)
	$(PYTEST) tests/e2e/ -v --tb=short

test-watch: ## Run tests in watch mode
	$(PYTEST) backend/tests/unit/ -v -x --tb=short -f

# ──────────────────────────────────────────────
# CI Pipeline
# ──────────────────────────────────────────────
ci: lint format-check typecheck test ## Run full CI pipeline locally
	@echo ""
	@echo "✅ All CI checks passed"

# ──────────────────────────────────────────────
# Infrastructure
# ──────────────────────────────────────────────
infra-up: ## Start infrastructure services (Postgres, Redis, pgAdmin)
	docker compose -f docker-compose.infra.yml up -d
	@echo "Infrastructure started. pgAdmin: http://localhost:5050"

infra-down: ## Stop infrastructure services
	docker compose -f docker-compose.infra.yml down

infra-logs: ## Tail infrastructure logs
	docker compose -f docker-compose.infra.yml logs -f

services-up: ## Start application services (backend, frontend)
	docker compose -f docker-compose.services.yml up -d

services-down: ## Stop application services
	docker compose -f docker-compose.services.yml down

services-build: ## Build application service images
	docker compose -f docker-compose.services.yml build

up: infra-up ## Alias: start infrastructure (Stage 0 development)
	@echo "Run 'make backend-dev' to start the backend."

down: infra-down ## Alias: stop infrastructure

# ──────────────────────────────────────────────
# Database
# ──────────────────────────────────────────────
migrate: ## Run Alembic migrations (upgrade head)
	cd backend && alembic upgrade head

migrate-create: ## Create new Alembic migration (usage: make migrate-create MSG="add foo table")
	cd backend && alembic revision --autogenerate -m "$(MSG)"

migrate-downgrade: ## Downgrade one migration step
	cd backend && alembic downgrade -1

migrate-history: ## Show migration history
	cd backend && alembic history --verbose

db-reset: ## Drop and recreate the test database
	./infrastructure/scripts/reset_db.sh

seed: ## Seed development data
	cd backend && $(PYTHON) ../infrastructure/scripts/seed_dev_data.py

# ──────────────────────────────────────────────
# Development Servers
# ──────────────────────────────────────────────
backend-dev: ## Start FastAPI backend in development mode with hot reload
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

frontend-dev: ## Start React frontend dev server
	cd frontend/admin-dashboard && npm run dev

# ──────────────────────────────────────────────
# Cleanup
# ──────────────────────────────────────────────
clean: ## Remove build artifacts, caches, and compiled files
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true
	find . -name "coverage.xml" -delete
	find . -name ".coverage" -delete
	@echo "Clean complete ✓"

clean-docker: ## Remove all Docker volumes and containers for this project
	docker compose -f docker-compose.infra.yml down -v --remove-orphans
	docker compose -f docker-compose.services.yml down -v --remove-orphans 2>/dev/null || true
	@echo "Docker clean complete ✓"

# ──────────────────────────────────────────────
# Documentation
# ──────────────────────────────────────────────
docs-serve: ## Serve documentation locally (requires mkdocs)
	mkdocs serve

.PHONY: check-env
check-env: ## Verify required environment variables are set
	@python3 -c "
import os, sys
required = ['POSTGRES_URL', 'REDIS_URL', 'SECRET_KEY']
missing = [v for v in required if not os.getenv(v)]
if missing:
    print(f'Missing env vars: {missing}')
    sys.exit(1)
else:
    print('Environment OK ✓')
"
