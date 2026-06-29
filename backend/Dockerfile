# ============================================================
# AI Client Intelligence Platform — Backend Dockerfile
# ============================================================
# Multi-stage build:
# 1. builder: installs Python dependencies
# 2. runtime: minimal production image
# ============================================================

FROM python:3.12-slim AS builder

WORKDIR /build

# Install system dependencies for build
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency files first (Docker layer caching)
COPY shared/pyproject.toml /build/shared/
COPY backend/pyproject.toml /build/backend/

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e /build/shared && \
    pip install --no-cache-dir -e /build/backend

# ── Runtime Stage ──────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

WORKDIR /app

# Install runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid appgroup --no-create-home appuser

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application source
COPY shared/ /app/shared/
COPY backend/ /app/backend/
COPY migrations/ /app/migrations/

# Create PDF storage directory
RUN mkdir -p /data/pdfs && chown -R appuser:appgroup /data

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

# Default command (override in docker-compose for development)
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "1", "--log-config", "/dev/null"]
