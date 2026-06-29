#!/usr/bin/env bash
# =============================================================================
# AI Client Intelligence Platform — First-Time Setup Bootstrap
# =============================================================================
# Run once after cloning the repository.
# Sets up the local development environment from scratch.
# =============================================================================

set -euo pipefail

BOLD='\033[1m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_info()    { echo -e "${GREEN}[INFO]${NC}  $*"; }
log_warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
log_error()   { echo -e "${RED}[ERROR]${NC} $*"; }
log_section() { echo -e "\n${BOLD}── $* ──${NC}"; }

log_section "AI Client Intelligence Platform — Bootstrap"

# ── 1. Prerequisites Check ────────────────────────────────────────────────────
log_section "Checking prerequisites"

command -v python3 >/dev/null 2>&1 || { log_error "Python 3.12+ is required. Install from python.org"; exit 1; }
PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
log_info "Python ${PYTHON_VERSION} found"

command -v docker >/dev/null 2>&1 || { log_error "Docker is required. Install from docker.com"; exit 1; }
log_info "Docker found"

command -v docker compose >/dev/null 2>&1 || { log_error "Docker Compose v2 is required."; exit 1; }
log_info "Docker Compose found"

command -v node >/dev/null 2>&1 || { log_warn "Node.js not found — frontend will not work. Install from nodejs.org"; }
command -v git >/dev/null 2>&1 || { log_error "Git is required."; exit 1; }

# ── 2. Environment File ───────────────────────────────────────────────────────
log_section "Setting up environment"

if [ ! -f .env ]; then
    cp .env.example .env
    log_info "Created .env from .env.example"
    log_warn "IMPORTANT: Edit .env and set SECRET_KEY and database passwords before production use"
else
    log_info ".env already exists — skipping"
fi

# ── 3. Python Virtual Environment ─────────────────────────────────────────────
log_section "Setting up Python environment"

if [ ! -d .venv ]; then
    python3 -m venv .venv
    log_info "Created virtual environment at .venv"
fi

# Activate
source .venv/bin/activate

# Upgrade pip
pip install --quiet --upgrade pip

# Install shared library
log_info "Installing shared library..."
cd shared && pip install --quiet -e ".[dev]" && cd ..

# Install backend
log_info "Installing backend..."
cd backend && pip install --quiet -e ".[dev]" && cd ..

log_info "Python dependencies installed"

# ── 4. Pre-commit Hooks ───────────────────────────────────────────────────────
log_section "Installing pre-commit hooks"

if pip show pre-commit >/dev/null 2>&1; then
    pre-commit install
    pre-commit install --hook-type commit-msg
    log_info "Pre-commit hooks installed"
else
    log_warn "pre-commit not found — skipping hook installation"
fi

# ── 5. Node.js (Frontend) ─────────────────────────────────────────────────────
if command -v node >/dev/null 2>&1; then
    log_section "Setting up frontend"
    cd frontend/admin-dashboard && npm install --silent && cd ../..
    log_info "Frontend dependencies installed"
fi

# ── 6. Infrastructure ─────────────────────────────────────────────────────────
log_section "Starting infrastructure services"

docker compose -f docker-compose.infra.yml up -d
log_info "Infrastructure started (PostgreSQL, Redis)"

# Wait for PostgreSQL
log_info "Waiting for PostgreSQL to be ready..."
timeout 60 bash -c 'until docker exec ai_platform_postgres pg_isready -U ai_platform -d ai_platform > /dev/null 2>&1; do sleep 2; done'
log_info "PostgreSQL is ready"

# ── 7. Database Migrations ────────────────────────────────────────────────────
log_section "Running database migrations"

cd backend && alembic upgrade head && cd ..
log_info "Database migrations complete"

# ── 8. Models Directory ───────────────────────────────────────────────────────
log_section "Setting up AI models directory"

mkdir -p models
if [ ! -f models/README.md ]; then
    cat > models/README.md << 'MDEOF'
# Local AI Models

Place GGUF model files in this directory for local AI inference.

## Recommended: Mistral 7B Instruct (Q4_0)

Download from Hugging Face:
```
wget https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.1-GGUF/resolve/main/mistral-7b-instruct-v0.1.Q4_0.gguf
```

Or use GPT4All to download automatically:
```python
from gpt4all import GPT4All
model = GPT4All("mistral-7b-instruct-v0.1.Q4_0.gguf", allow_download=True)
```

## Alternative: LM Studio
1. Download LM Studio from https://lmstudio.ai
2. Load any GGUF model
3. Start the local server on port 1234
4. Set AI_PROVIDER=local in .env (falls back to LM Studio if no .gguf file found)
MDEOF
fi
log_info "Models directory ready. See models/README.md for download instructions."

# ── 9. Final Summary ──────────────────────────────────────────────────────────
log_section "Bootstrap Complete"

echo ""
echo -e "${GREEN}✅ Platform ready for development!${NC}"
echo ""
echo "Next steps:"
echo "  1. Start backend:   make backend-dev"
echo "  2. Start frontend:  make frontend-dev"
echo "  3. Run tests:       make test"
echo "  4. Run CI checks:   make ci"
echo ""
echo "pgAdmin:  http://localhost:5050  (admin@local.dev / admin)"
echo "API:      http://localhost:8000  (after make backend-dev)"
echo "Frontend: http://localhost:5173  (after make frontend-dev)"
echo ""
