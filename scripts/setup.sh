#!/usr/bin/env bash
# Build the database from empty and import the course snapshot.
# Run as a PostgreSQL superuser. Passwords come from the environment, never from Git:
#   export ANALYST_PW=... REVIEWER_PW=... IMPORTER_PW=...
set -euo pipefail
cd "$(dirname "$0")/.."
DB=${1:-market_monitor}
: "${ANALYST_PW:?set ANALYST_PW}" "${REVIEWER_PW:?set REVIEWER_PW}" "${IMPORTER_PW:?set IMPORTER_PW}"

createdb "$DB"
psql -q -v ON_ERROR_STOP=1 -d "$DB" -f sql/01_tables.sql -f sql/02_summary.sql \
     -f sql/03_review.sql -f sql/04_roles.sql

make_user() {   # name, group role, password
  psql -q -v ON_ERROR_STOP=1 -d "$DB" -v u="$1" -v g="$2" -v p="$3" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN', :'u')
 WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'u') \gexec
ALTER ROLE :"u" PASSWORD :'p';
GRANT :"g" TO :"u";
SQL
}
make_user analyst  mp_analyst  "$ANALYST_PW"
make_user reviewer mp_reviewer "$REVIEWER_PW"
make_user importer mp_importer "$IMPORTER_PW"

PGHOST=${PGHOST:-localhost} PGUSER=importer PGPASSWORD="$IMPORTER_PW" PGDATABASE="$DB" \
  ${PYTHON:-python3} app/import_data.py
