#!/usr/bin/env bash
set -Eeuo pipefail

if [[ $# -ne 1 || "$1" != *.age ]]; then
  echo "Usage: $0 /secure/backup/path/traceback-YYYYMMDD.dump.age" >&2
  exit 2
fi
: "${AGE_RECIPIENT:?Set AGE_RECIPIENT to the approved backup public recipient}"
: "${PGPASSFILE:?Set PGPASSFILE to a private PostgreSQL password file}"
command -v pg_dump >/dev/null || { echo "pg_dump is required" >&2; exit 127; }
command -v age >/dev/null || { echo "age is required" >&2; exit 127; }

destination="$1"
directory="$(dirname -- "$destination")"
mkdir -p -- "$directory"
temporary="$(mktemp "${destination}.partial.XXXXXX")"
cleanup() { rm -f -- "$temporary"; }
trap cleanup EXIT INT TERM
chmod 600 "$temporary"

# No plaintext dump is written to disk. The PostgreSQL password is read only
# from PGPASSFILE; the public age recipient is not secret.
pg_dump --no-password --format=custom --no-owner --no-acl | age --encrypt --recipient "$AGE_RECIPIENT" --output "$temporary"
mv -- "$temporary" "$destination"
trap - EXIT INT TERM
echo "Encrypted backup created: $destination"
