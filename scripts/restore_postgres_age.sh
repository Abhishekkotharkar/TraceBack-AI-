#!/usr/bin/env bash
set -Eeuo pipefail

if [[ $# -ne 1 || "$1" != *.age ]]; then
  echo "Usage: $0 /secure/backup/path/traceback-YYYYMMDD.dump.age" >&2
  exit 2
fi
: "${AGE_IDENTITY:?Set AGE_IDENTITY to the approved private recovery identity file}"
: "${PGHOST:?Set PGHOST to localhost or the private Compose database service}"
: "${PGPORT:?Set PGPORT to the local/private database port}"
: "${PGDATABASE:?Set PGDATABASE to a new traceback_restore_* disposable database}"
: "${PGUSER:?Set PGUSER to a restore-only database role}"
: "${PGPASSFILE:?Set PGPASSFILE to a private PostgreSQL password file}"
[[ "${RESTORE_CONFIRMATION:-}" == "restore-to-disposable-db" ]] || {
  echo "Set RESTORE_CONFIRMATION=restore-to-disposable-db after creating an empty disposable database." >&2
  exit 2
}
[[ "$PGDATABASE" == traceback_restore_* ]] || {
  echo "Refusing restore: target database must start with traceback_restore_." >&2
  exit 2
}
case "$PGHOST" in
  localhost|127.0.0.1|::1|db) ;;
  *) echo "Refusing restore: target host must be local/private (localhost, loopback, or Compose db)." >&2; exit 2 ;;
esac
command -v age >/dev/null || { echo "age is required" >&2; exit 127; }
command -v pg_restore >/dev/null || { echo "pg_restore is required" >&2; exit 127; }
[[ -r "$AGE_IDENTITY" && -r "$PGPASSFILE" ]] || { echo "Identity/password file is unreadable." >&2; exit 2; }

# Decrypt directly into pg_restore's stdin. The destination must be an empty
# disposable database created by the operator; this script never drops objects.
age --decrypt --identity "$AGE_IDENTITY" -- "$1" |
  pg_restore --no-password --exit-on-error --single-transaction --no-owner --no-acl \
    --host="$PGHOST" --port="$PGPORT" --username="$PGUSER" --dbname="$PGDATABASE"
echo "Encrypted backup restored to disposable database: $PGDATABASE"
