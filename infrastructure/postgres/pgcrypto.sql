-- Enable pgcrypto extension for UUID generation and hashing
-- Must run as superuser (postgres), which docker-entrypoint-initdb.d scripts do.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";   -- trigram indexes for fuzzy search

-- Log
DO $$
BEGIN
    RAISE NOTICE 'PostgreSQL extensions enabled: pgcrypto, uuid-ossp, pg_trgm';
END $$;
