# B6 · Weekly database backup: activation (Dec 17, 2026)

Environment: **live production** (the GitHub Actions job backs up the live Render database).
Closes **D16-12** (Defect Register).

## What was done
| Step | When (Manila) | Who | Result |
|---|---|---|---|
| Added the GitHub secrets `ALLURA_DATABASE_URL` and `BACKUP_PASSPHRASE` (Settings › Secrets and variables › Actions) | Dec 17, 2026 | Developer | Set. Values are kept only in GitHub and the password manager; never in this repository. |
| Manual runs #5, #6 and #7 (Run workflow) | Dec 17, 18:28 to 19:33 | Developer | Success. Extra runs during setup; not the run of record. |
| **Manual run #8 (run of record)** | **Dec 17, 19:33:29 to 19:34:08 (39 s)** | Developer | **Success.** All steps passed: check the secrets are set, install the PostgreSQL client, dump and encrypt (the dump is checked with `pg_restore --list` before it is encrypted), keep the encrypted backup. |

Run #8 artifact: `allura_db_2026-12-17` (338,976 bytes, an AES-256 GPG-encrypted `.dump.gpg`), kept until
Mar 17, 2027 (90 days). GitHub run id 50043181335 (Actions › Database backup › run #8).

## Earlier failures (cause)
| Run | Date (Manila) | Trigger | Result | Cause |
|---|---|---|---|---|
| #1 | Nov 23, 07:16 | schedule | Failed (7 s) | Secrets not set |
| #2 | Nov 30, 07:43 | schedule | Failed (7 s) | Secrets not set |
| #3 | Dec 7, 07:57 | schedule | Failed (5 s) | Secrets not set |
| #4 | Dec 14, 15:23 | schedule | Failed (6 s) | Secrets not set |

(Scheduled runs start late when GitHub is busy; the schedule is Sunday 18:00 UTC = Monday 02:00 Manila.)

## Next
- Next scheduled run: **Monday Dec 21, 2026, 02:00 Manila** (cron `0 18 * * 0`). Check it on Dec 21 and record it.
- Restore test of a GitHub artifact: decrypt with the passphrase and restore into an empty local database
  (steps at the top of `.github/workflows/database-backup.yml`). Needs the passphrase holder; the restore steps
  themselves were proven on Dec 16 (`docs/evidence/dec16/backup_restore_test.md`).
- SOP-11 part C updated (one-time guide update `2026_12_17_guides_backup_active`): automatic Monday backup,
  monthly copy to Drive, manual fallback.

## Evidence
- Developer's screenshots of the GitHub secrets page (names only) and run #8: Google Sheet
  "Evidences (Dec 17, 2026)" (link in the Dec 17 report; not stored in this public repository).
- Run list and run #8 steps/artifact read from the GitHub Actions API on Dec 17, 2026 (figures above).
