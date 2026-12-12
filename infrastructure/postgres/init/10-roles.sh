#!/usr/bin/env bash
set -Eeuo pipefail

: "${TRACEBACK_RUNTIME_DB_PASSWORD:?Set a unique runtime database password}"
: "${TRACEBACK_MIGRATION_DB_PASSWORD:?Set a unique migration database password}"

# This script runs only on first initialization of a fresh PostgreSQL data
# directory. Keep the bootstrap account out of every application DSN.
psql \
  --set=ON_ERROR_STOP=1 \
  --set=runtime_password="$TRACEBACK_RUNTIME_DB_PASSWORD" \
  --set=migration_password="$TRACEBACK_MIGRATION_DB_PASSWORD" \
  --username="$POSTGRES_USER" \
  --dbname="$POSTGRES_DB" <<'SQL'
CREATE ROLE traceback_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD :'migration_password';
CREATE ROLE traceback_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD :'runtime_password';

CREATE EXTENSION IF NOT EXISTS postgis;
SELECT format('GRANT CONNECT ON DATABASE %I TO traceback_migrator, traceback_runtime', current_database()) \gexec
GRANT USAGE, CREATE ON SCHEMA public TO traceback_migrator;
GRANT USAGE ON SCHEMA public TO traceback_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO traceback_runtime;
GRANT USAGE, SELECT, UPDATE ON ALL SEQUENCES IN SCHEMA public TO traceback_runtime;
GRANT SELECT ON TABLE public.spatial_ref_sys TO traceback_runtime;

ALTER DEFAULT PRIVILEGES FOR ROLE traceback_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO traceback_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE traceback_migrator IN SCHEMA public
  GRANT USAGE, SELECT, UPDATE ON SEQUENCES TO traceback_runtime;
SQL
