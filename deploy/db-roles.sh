#!/bin/sh
# Run against the initialized Postgres container before migrations and after a legacy restore.
set -eu
cd "$(dirname "$0")"
database=${1:-minibay}
docker compose -f docker-compose.yml --env-file .env exec -T db psql -X -v ON_ERROR_STOP=1 -U minibay -d "$database" <<'SQL'
\getenv app_password POSTGRES_APP_PASSWORD
\getenv migration_password POSTGRES_MIGRATOR_PASSWORD
BEGIN;
SELECT 'CREATE ROLE macyun_migrate' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'macyun_migrate') \gexec
SELECT 'CREATE ROLE macyun_app' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'macyun_app') \gexec
SELECT 'CREATE ROLE macyun_backup' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'macyun_backup') \gexec
ALTER ROLE macyun_migrate WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'migration_password';
ALTER ROLE macyun_app WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD :'app_password';
ALTER ROLE macyun_backup NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
SELECT format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database()) \gexec
SELECT format('GRANT CONNECT ON DATABASE %I TO macyun_app, macyun_migrate', current_database()) \gexec
ALTER SCHEMA public OWNER TO macyun_migrate;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO macyun_app, macyun_backup;

-- Transfer only objects in this application's schema on an existing volume.
SELECT format('ALTER %s %I.%I OWNER TO macyun_migrate',
              CASE c.relkind WHEN 'S' THEN 'SEQUENCE' WHEN 'v' THEN 'VIEW' WHEN 'm' THEN 'MATERIALIZED VIEW' ELSE 'TABLE' END,
              n.nspname, c.relname)
FROM pg_class c JOIN pg_namespace n ON c.relnamespace = n.oid
WHERE n.nspname = 'public' AND c.relkind IN ('r','p','v','m','S') AND c.relowner <> 'macyun_migrate'::regrole
ORDER BY (c.relkind = 'S'), c.oid \gexec
SELECT format('ALTER ROUTINE %I.%I(%s) OWNER TO macyun_migrate', n.nspname, p.proname, pg_get_function_identity_arguments(p.oid))
FROM pg_proc p JOIN pg_namespace n ON p.pronamespace = n.oid
WHERE n.nspname = 'public' AND p.proowner <> 'macyun_migrate'::regrole \gexec
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO macyun_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO macyun_app;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO macyun_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO macyun_backup;
SELECT format('REVOKE UPDATE, DELETE ON TABLE public.%I FROM macyun_app', relname)
FROM pg_class WHERE relnamespace = 'public'::regnamespace
AND relname IN ('audit_log', 'balance_txns', 'alembic_version') \gexec
SELECT 'REVOKE INSERT ON TABLE public.alembic_version FROM macyun_app'
WHERE to_regclass('public.alembic_version') IS NOT NULL \gexec
COMMIT;
SQL
