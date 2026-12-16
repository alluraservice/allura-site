# B6 · Backup and restore test (Dec 15, 2026)

**Result: Met.** The live database (`allura_db_2y6q`, Render, PostgreSQL 18.7) was backed up with
`scripts/backup_db.sh` and restored into a separate local database, `allura_db_restore_test` (not the developer's
`allura_db`). All **23 tables** have the same number of rows in the live database and in the restored copy.

The live database was only read: every live connection ran with `default_transaction_read_only=on`, and `pg_dump`
never writes. The backup file was made outside the project folder and is not in the repository.

## Commands

```bash
# From a folder outside the project; DATABASE_URL = External Database URL from Render (never written to a file in the repo)
export PATH=/Library/PostgreSQL/18/bin:$PATH          # PostgreSQL 18 client tools
export PGHOST=localhost PGUSER=postgres                # local server for the restore (password from PGPASSWORD)
DATABASE_URL="<external url>" /path/to/allura-site/scripts/backup_db.sh
```

What the script does: `pg_dump -Fc` (read-only) → `pg_restore --list` (file readable) → create `allura_db_restore_test`
→ restore with errors stopping the script → count the rows of every table in both databases.

## Timings

| Step | Time |
|---|---|
| Backup (`pg_dump`, 256 KB file) | 5 s |
| Restore into `allura_db_restore_test` | under 1 s |
| Whole script including the row-count comparison | 24 s |

## Row counts (live vs restored)

| Table | Live | Restored | |
|---|---:|---:|---|
| about_sections | 0 | 0 | match |
| accounts | 1 | 1 | match |
| admin_docs | 33 | 33 | match |
| admin_docs_history | 0 | 0 | match |
| admin_users | 0 | 0 | match |
| categories | 6 | 6 | match |
| email_log | 0 | 0 | match |
| inquiries | 23 | 23 | match |
| inquiry_messages | 16 | 16 | match |
| items | 36 | 36 | match |
| modalities | 10 | 10 | match |
| news_articles | 0 | 0 | match |
| news_posts | 0 | 0 | match |
| password_resets | 0 | 0 | match |
| schema_migrations | 10 | 10 | match |
| site_content | 2 | 2 | match |
| site_content_history | 1 | 1 | match |
| site_settings | 1 | 1 | match |
| social_templates | 9 | 9 | match |
| types | 2 | 2 | match |
| uploaded_files | 0 | 0 | match |
| uploaded_icons | 0 | 0 | match |
| uploaded_images | 3 | 3 | match |

Full output: `B6_backup_restore_run.txt`. The counts also confirm the Dec 15 deploy reached the database: the new
tables exist and `admin_docs` has 33 guides (31 + Chapter 13 + SOP-16).

## Problems found and fixed during this test

| ID | Problem | Fix |
|---|---|---|
| D16-01 | The first run of the old script **looked successful but restored only 16 of 23 tables** (items, accounts and 5 others were missing). Render's PostgreSQL writes `ALTER TABLE … SET (pg_attver=…)` lines that a normal PostgreSQL rejects, and the script ignored restore errors (`|| true`) and counted only 4 tables. | `scripts/backup_db.sh` leaves those lines out, stops on any restore error, compares **every** table with the live database, and fails if any count differs. It refuses to restore into `allura_db`. |
| D16-02 | The weekly backup workflow installs the PostgreSQL **16** client; the live server is **18**, and `pg_dump` aborts on a newer server. The weekly backup would fail once the secrets are added. | `.github/workflows/database-backup.yml` installs `postgresql-client-18`; the restore note in it includes the `pg_attver` step. |
| D16-03 | `.gitignore` did not exclude backup files, so a backup made inside the project could be committed (the repository is public). | `*.dump`, `*.dump.gpg` and `restore.sql` added to `.gitignore`. |

## GitHub secrets for the weekly backup (`database-backup.yml`)

Add under GitHub › `alluraservice/allura-site` › Settings › Secrets and variables › Actions › New repository secret:

| Secret | Value |
|---|---|
| `ALLURA_DATABASE_URL` | the **External Database URL** from Render (Database › Connect) |
| `BACKUP_PASSPHRASE` | a long passphrase kept in Allura's password manager; needed to decrypt (restore) every backup |

Then run it once by hand: Actions › Database backup › Run workflow, and check the artifact appears.

## Clean-up

The local copy `allura_db_restore_test` and the backup file are deleted at the end of Part B (the backup file is
not kept on the developer's machine; the official copy comes from the weekly workflow).
