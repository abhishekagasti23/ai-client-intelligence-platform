-- ============================================================
-- AI Client Intelligence Platform — PostgreSQL Initialisation
-- ============================================================
-- Executed once on first container start.
-- Creates the platform schema, roles, and base permissions.
-- ============================================================

-- Create the platform schema (logical namespace for all tables)
CREATE SCHEMA IF NOT EXISTS platform;

-- Grant the application user access to the schema
GRANT USAGE ON SCHEMA platform TO ai_platform;
GRANT ALL PRIVILEGES ON SCHEMA platform TO ai_platform;

-- Grant table-level privileges on future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA platform
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO ai_platform;

ALTER DEFAULT PRIVILEGES IN SCHEMA platform
    GRANT USAGE, SELECT ON SEQUENCES TO ai_platform;

-- Set default search path for the application user
ALTER USER ai_platform SET search_path TO platform, public;

-- Create test database if not exists (handled by postgres_test service)
-- Note: this init script runs in the primary DB only

-- Log completion
DO $$
BEGIN
    RAISE NOTICE 'AI Platform database initialised successfully';
END $$;
