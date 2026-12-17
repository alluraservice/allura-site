# Incident log – Allura website

How to use: add a row whenever the website or an automatic job fails in a way that staff or visitors could notice,
or that could lose data. Follow SOP-11 E (website down) while it is happening; write the row afterwards.
Times are Philippine time (UTC+8). Sources: GitHub Actions history (`uptime_history.csv`, and the full export `../dec17/uptime_export.csv`), the Dec 16 and Dec 17 checks. Environment: live production.

| # | Started | Ended / duration | What happened | Impact | Cause | Fix | Preventive measure | Owner, deadline | Status |
|---|---|---|---|---|---|---|---|---|---|
| I-01 | Nov 23, 2026 09:21 | Within the run: 4 min 33 s of failed attempts; next check at 17:25 passed | Uptime check failed: Home did not answer 200 in 6 attempts (run #10, the only failure in 65 runs, `../dec17/uptime_export.csv`). | Visitors in that window may have waited or seen an error. No data lost. | Most likely the free Render plan's wake-up (service asleep after 15 idle minutes) taking longer than the check allowed. Logs are only kept 90 days and were not saved. | None needed at the time; the next check passed. | Since Dec 15 the site no longer sleeps (idle-wake checks Dec 15 and Dec 17 answered in 0.1–0.3 s, `idle_wake_test.csv`). Check tightened and a "Website down" issue opened on failure (below). Outside monitor proposed (I-04). | Lorenz Gerolaga – done Dec 16 | Closed |
| I-02 | Nov 22, 2026 (first run) | Runs #1 to #4 (Nov 23 – Dec 14), all failed | Weekly database backup job failed at "Check the secrets are set". | No automatic off-site backup until Dec 17. The live database was not affected. | The two GitHub secrets `ALLURA_DATABASE_URL` and `BACKUP_PASSPHRASE` were never added. The job would also have failed later: it used the version 16 PostgreSQL client against Render's version 18 (D16-02, fixed). | Secrets added Dec 17; manual run #8 passed in 39 s with an encrypted artifact (`../dec17/backup_activation.md`). Manual backup and restore test done Dec 15 (`backup_restore_test.md`). | A failed run emails the repository owner; SOP-11 part C now says to check the secrets and re-run; check the Dec 21 scheduled run. | Lorenz Gerolaga with Allura IT – closed Dec 17 | Closed |
| I-03 | Found Dec 15, 2026 | – | The backup script's restore step skipped 7 of 23 tables without stopping (D16-01). | A restore made with the old script would have been incomplete. No real restore was ever needed. | Render's PostgreSQL 18 adds `pg_attver` lines that a normal PostgreSQL rejects; the script ignored errors. | Script fixed: filters those lines, stops on any error. | The script compares row counts of every table after each restore test (all 23 match); restore test monthly at first (SOP-11 D). | Lorenz Gerolaga – done Dec 16 | Closed |
| I-04 | Nov 20 – Dec 17, 2026 | Ongoing | The uptime check is set to run every 10 minutes but GitHub ran it only 1–4 times a day (65 runs in 26 days; median gap 8.6 h, longest 24.2 h; `../dec17/uptime_export.csv`). | An outage could go unnoticed for up to a day. | GitHub runs scheduled workflows "best effort" and delays or drops them when busy, especially on frequent schedules. | Documented in the workflow; check tightened (below). | Add an outside monitor (e.g. UptimeRobot free plan, every 5 minutes, alerts by email); see `docs/MONITORING_AND_ESCALATION.md`. | Management decision; Allura IT – Dec 22, 2026 | Open – Pending Management |

## Uptime check: tightened on Dec 16 (B4)

| | Before | After |
|---|---|---|
| Pages checked | Home, Contact Us | Home, Contact Us, admin sign-in |
| Time allowed per try | 30 s | 20 s (pages answer in 0.1–0.3 s today) |
| Tries per page | 6, 15 s apart (up to ~4.5 min, to let the free plan wake up) | 2, 10 s apart (one retry for a network blip) |
| Job time limit | 6 min | 3 min |
| Alert | Failure email to repository admins (if their GitHub notification setting allows) | Failure email **and** a "Website down" issue opened on the first failed run (one at a time), which alerts everyone watching the repository |

File: `.github/workflows/uptime-check.yml`. The alert step uses the workflow's own token (`issues: write`); no secret is needed.
