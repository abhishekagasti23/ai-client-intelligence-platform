#!/usr/bin/env bash
# Reset the test database — drop all tables and re-run migrations
set -euo pipefail

echo "Resetting test database..."
docker exec ai_platform_postgres_test psql -U ai_platform -d ai_platform_test \
    -c "DROP SCHEMA IF EXISTS platform CASCADE; CREATE SCHEMA platform;"
echo "Schema dropped and recreated."

cd backend && alembic -x env=test upgrade head && cd ..
echo "Test database reset complete."
