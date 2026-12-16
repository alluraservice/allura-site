# Dec 16 evidence – Part B (testing, security, hosting, email, backup)

Prepared Dec 15–16, 2026 by Lorenz Gerolaga with Claude Code. All times are Philippine time (UTC+8).

**How the tests were run.** The live website (alluraenterpriseph.com) was only *read*: pages opened signed out,
nothing submitted, no sign-in, no test data. The live database was read with a read-only connection to take a
backup. Everything that changes data (forms, inquiries, items, accounts, news, website content) was tested on a
**separate local copy** of that backup (`allura_db_restore_test`), never on the live database and never on the
developer's own `allura_db`. Test data was removed and the copy deleted afterwards.

## Summary against the acceptance criteria

| Part | What was checked | Acceptance criterion | Result | Status | Evidence |
|---|---|---|---|---|---|
| B1 | UAT Round 3: 73 cases: the Round 2 cases and tasks, the 6 deferred cases (S-02, S-03, S-04, S-07, A-09, R-01) and new cases for search, the Products menu, News, datasheets, favicon/404, guides, reports and print/PDF. 65 automated (Playwright, Chrome); 8 need a person (marked "Manual – to run with Allura tester") | 100% of Critical cases pass; no open Critical or High UAT defect | **Critical passed: 4/4 = 100%. Overall passed: 65/65 = 100%. Open Critical/High from UAT: 0.** (65 cases: 4 Critical, 25 High, 24 Medium, 12 Low.) Defects found while testing (D16-05, D16-06, D16-13) were fixed and their cases re-run; cases touched by later fixes (sign-in, inquiry forms, replies) were re-run too. | Met (automated) · Pending (8 manual cases) | [uat_round3_results.csv](uat_round3_results.csv), [uat3/](uat3/) |
| B2 | Defect register | Every open defect has a root cause, owner and dated deadline | 19 entries (D15-01…D15-05, D16-01…D16-13, D-17); 0 open Critical; 2 open High, both waiting on Allura account holders (D16-12 backup secrets, D-17 email) | Met (register) · Pending Management (D16-12, D-17) | [../../defect_register.md](../../defect_register.md) |
| B3 | Security checks S-01…S-10 | All pass; no secrets in the repository or its history | 12/12 pass (after fixing D16-04). No secrets in history; the published old default password appears only as the value the site *refuses*. History not rewritten. | Met | [security_checks.csv](security_checks.csv), `B3_*.png` |
| B4a | Site no longer sleeps | Answers fast after 15+ idle minutes | 3 visits 20 min apart: 0.20 s, 0.33 s, 0.27 s to first byte | Met | [idle_wake_test.csv](idle_wake_test.csv) |
| B4b | Uptime history | History exported and summarised | 60 runs Nov 20 – Dec 15; 1 failure (Nov 23, 09:21, ~4.5 min); longest seen outage = that one run. But GitHub ran the "every 10 minutes" check only 1–4 times a day (median gap 8.6 h, longest 24.2 h). | Met (export) · Pending Management (outside monitor, D16-11) | [uptime_history.csv](uptime_history.csv), [incident_log.md](incident_log.md) |
| B4c | Uptime check tightened | Shorter timeout, alert on first failure, documented | 20 s per try, 2 tries, 3 pages, 3 min job limit; first failure emails admins and opens a "Website down" issue | Met | `.github/workflows/uptime-check.yml`, [incident_log.md](incident_log.md) |
| B4d | Incident log | Written | 4 incidents (2 closed, 2 open) | Met | [incident_log.md](incident_log.md) |
| B4e | Page speed, desktop and phone | Pages usable in a few seconds | Content shown in 0.5–1.6 s (median of 3 cold loads) on Home, Products, a product page, Contact Us and admin sign-in, in Chrome and Safari (WebKit), desktop and phone; slowest single load 2.3 s. Admin dashboard (local copy): 0.14–0.22 s after sign-in (measured on the local copy, so without internet delay; not comparable with the live figures). Product photos made 74% lighter (D16-13). | Met | [performance.csv](performance.csv), [perf/](perf/) |
| B4f | Browsers | Chrome, Safari, Edge | Chrome and Safari (WebKit engine) tested. **Edge is not installed on the test Mac**; Edge uses the same engine as Chrome, but it was not run. | Partly met | [perf/](perf/) |
| B5 | 5 automatic emails | Each received, not in spam, correct reference | Not run: website email is off until the SMTP settings are added on Render (D-17). The 5th email (new-inquiry notice to Allura) did not exist and was added (D16-07). | Pending Management | [email_tests.csv](email_tests.csv) |
| B6 | Backup and restore | Backup restores with every table's row count matching | 23/23 tables match; dump 5 s, restore under 1 s. Script fixed (D16-01); weekly job fixed (D16-02) but waits for its two GitHub secrets (D16-12). | Met (manual) · Pending (weekly job) | [backup_restore_test.md](backup_restore_test.md), [B6_backup_restore_run.txt](B6_backup_restore_run.txt) |

**Lighthouse** was not available on the test machine (no Node.js/npx), so the speed figures come from the browser's
own timing (Navigation Timing API, via Playwright): time to first byte, page load, and "content shown" (the page's
main element visible).

## What the Allura team needs to do

1. **Website email (D-17, B5).** On Render › the web service › Environment, add: `SMTP_HOST`, `SMTP_PORT` (587, or 465),
   `SMTP_USER` (the sending mailbox), `SMTP_PASSWORD` (for Google Workspace: an App Password), `SMTP_FROM`
   (optional, defaults to `SMTP_USER`), `SMTP_FROM_NAME` (optional, "Allura Enterprise"), `SITE_URL`
   (`https://alluraenterpriseph.com`) and, optionally, `INQUIRY_NOTIFY_TO` (who gets the new-inquiry notice;
   default is the site email). Then run the 5 tests in `email_tests.csv`.
2. **Weekly backup (D16-12, B6).** On GitHub › Settings › Secrets and variables › Actions, add
   `ALLURA_DATABASE_URL` (Render's External Database URL) and `BACKUP_PASSPHRASE` (a long passphrase kept in
   Allura's password manager). Then Actions › Database backup › Run workflow once.
3. **Outside uptime monitor (D16-11).** Decide whether to add a free outside monitor (e.g. UptimeRobot).
4. **Manual UAT cases.** Run the cases marked "Manual – to run with Allura tester" in `uat_round3_results.csv`,
   including one sign-in on the live site with the real admin account.
5. **Database password.** Rotate the Render database password (it was shared in a chat during testing) and update
   `DATABASE_URL` on Render and the backup secret.
