# Incident log – Allura website

How to use: add a row whenever the website or an automatic job fails in a way that staff or visitors could notice,
or that could lose data. Follow SOP-11 E (website down) while it is happening; write the row afterwards.
Times are Philippine time (UTC+8). Sources: GitHub Actions history (`uptime_history.csv`), the Dec 16 checks.

| # | Started | Ended / duration | What happened | Impact | Cause | Action taken | Follow-up (owner, deadline) | Status |
|---|---|---|---|---|---|---|---|---|
| I-01 | Nov 23, 2026 09:21 | Within the run: 4 min 33 s of failed attempts; next check at 17:25 passed | Uptime check failed: Home did not answer 200 in 6 attempts. | Visitors in that window may have waited or seen an error. No data lost. | Most likely the free Render plan's wake-up (service asleep after 15 idle minutes) taking longer than the check allowed. Logs are only kept 90 days and were not saved. | None at the time. On Dec 15 the site no longer slept: 3 visits 20 min apart answered in 0.2–0.3 s (`idle_wake_test.csv`), as expected on a paid Render plan (plan to be confirmed in the Render dashboard). | Keep the tightened check (below). Lorenz Gerolaga – done Dec 16. | Closed |
| I-02 | Nov 22, 2026 (first run) | Every Monday since: 4 runs, all failed | Weekly database backup job failed at "Check the secrets are set". | No automatic off-site backup exists yet. The live database is not affected. | The two GitHub secrets `ALLURA_DATABASE_URL` and `BACKUP_PASSPHRASE` were never added. The job would also have failed later: it used the version 16 PostgreSQL client against Render's version 18 (D16-02, fixed). | Manual backup and restore test done Dec 15 (`backup_restore_test.md`). | Render/GitHub account holder adds the two secrets, then runs the job once by hand (Actions › Database backup › Run workflow). Lorenz Gerolaga with Allura IT – Dec 19, 2026. | Open |
| I-03 | Found Dec 15, 2026 | – | The backup script's restore step skipped 7 of 23 tables without stopping (D16-01). | A restore made with the old script would have been incomplete. No real restore was ever needed. | Render's PostgreSQL 18 adds `pg_attver` lines that a normal PostgreSQL rejects; the script ignored errors. | Script fixed: filters those lines, stops on any error, compares row counts of every table (all 23 match). | – | Closed |
| I-04 | Nov 20 – Dec 15, 2026 | Ongoing | The uptime check is set to run every 10 minutes but GitHub ran it only 1–4 times a day (median gap 8.6 h, longest 24.2 h; 60 runs in 25 days). | An outage could go unnoticed for up to a day. | GitHub runs scheduled workflows "best effort" and delays or drops them when busy, especially on frequent schedules. | Documented in the workflow; tightened the check (below). | Management decision: add an outside monitor (e.g. UptimeRobot free plan, every 5 minutes, alerts by email). Owner: Allura IT – Dec 22, 2026. | Open – Pending Management |

## Uptime check: tightened on Dec 16 (B4)

| | Before | After |
|---|---|---|
| Pages checked | Home, Contact Us | Home, Contact Us, admin sign-in |
| Time allowed per try | 30 s | 20 s (pages answer in 0.1–0.3 s today) |
| Tries per page | 6, 15 s apart (up to ~4.5 min, to let the free plan wake up) | 2, 10 s apart (one retry for a network blip) |
| Job time limit | 6 min | 3 min |
| Alert | Failure email to repository admins (if their GitHub notification setting allows) | Failure email **and** a "Website down" issue opened on the first failed run (one at a time), which alerts everyone watching the repository |

File: `.github/workflows/uptime-check.yml`. The alert step uses the workflow's own token (`issues: write`); no secret is needed.
