#!/usr/bin/env bash
# Manual database backup and restore test (SOP-11 C and D).
# Usage:  DATABASE_URL="<External Database URL from Render>" ./scripts/backup_db.sh
# Run it from a folder OUTSIDE the project (the backup holds live data; *.dump is also in .gitignore).
#
# 1. Makes allura_db_YYYY-MM-DD.dump from the live database (read-only: pg_dump never changes anything) and checks it
#    can be read.
# 2. If a local PostgreSQL is running, restores it into a throw-away local database allura_db_restore_test (never into
#    allura_db) and compares the number of rows in EVERY table with the live database. Any difference or restore error
#    stops the script with an error (Dec 16, B6: before, restore errors were ignored and the check looked fine).
#
# Render's PostgreSQL writes "ALTER TABLE ... SET (pg_attver=...)" lines for columns added after a table was made.
# A normal PostgreSQL rejects them, so they are left out of the restore (they only matter to Render's own server).
# Needs the PostgreSQL client tools of the same major version as the server (18 on Render, Dec 2026) or newer.
set -euo pipefail
: "${DATABASE_URL:?Set DATABASE_URL to the External Database URL from Render}"
RESTORE_DB="${RESTORE_DB:-allura_db_restore_test}"
if [ "$RESTORE_DB" = "allura_db" ]; then echo "Refusing to restore into allura_db"; exit 1; fi

name="allura_db_$(date +%Y-%m-%d).dump"
start=$(date +%s)
PGOPTIONS='-c default_transaction_read_only=on' pg_dump "$DATABASE_URL" -Fc -f "$name"
pg_restore --list "$name" > /dev/null
echo "Backup written: $name ($(du -h "$name" | cut -f1)) in $(( $(date +%s) - start ))s"

if ! command -v createdb > /dev/null || ! pg_isready -q 2>/dev/null; then
  echo "No local PostgreSQL running: restore test skipped."
  exit 0
fi

start=$(date +%s)
dropdb --if-exists "$RESTORE_DB"
createdb "$RESTORE_DB"
pg_restore --no-owner --no-acl -f - "$name" | grep -v "SET (pg_attver=" \
  | psql -q -v ON_ERROR_STOP=1 -d "$RESTORE_DB" > /dev/null
echo "Restored into $RESTORE_DB in $(( $(date +%s) - start ))s"

tables_sql="SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE' ORDER BY 1"
diffs=0
printf "%-24s %8s %8s\n" "table" "live" "restored"
for t in $(PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL" -tA -c "$tables_sql"); do
  a=$(PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL" -tA -c "SELECT COUNT(*) FROM public.\"$t\"")
  b=$(psql -tA -d "$RESTORE_DB" -c "SELECT COUNT(*) FROM public.\"$t\"" 2>/dev/null || echo missing)
  mark=""; if [ "$a" != "$b" ]; then mark="  <-- DIFFERENT"; diffs=$((diffs + 1)); fi
  printf "%-24s %8s %8s%s\n" "$t" "$a" "$b" "$mark"
done
if [ "$diffs" != "0" ]; then echo "RESTORE TEST FAILED: $diffs table(s) differ."; exit 1; fi
echo "Restore test passed: every table has the same number of rows. Upload $name to 06 Codes › Database Backups,"
echo "then remove the local copy:  dropdb $RESTORE_DB"
