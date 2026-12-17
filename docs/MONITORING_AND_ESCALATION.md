# Monitoring and escalation – Allura website

Applies to the live website (https://alluraenterpriseph.com), its admin site and the database on Render.
Written with role names only; who holds each role is kept in the access register (SOP-14), not here.
Day-to-day steps are in SOP-11 (Hosting, backups and uptime). Times are Philippine time (UTC+8).

## Roles

| Role | In monitoring and escalation |
|---|---|
| Website Admin | Notices problems while using the site; reports them to the Technical Maintainer. |
| Technical Maintainer | Watches the alerts, investigates, fixes or rolls back, writes the incident log row. |
| Render & Domain Account Holder | Gives access to Render, GitHub and the domain; adds secrets; pays plans and renewals. |
| Operations Team | Informed of incidents that affect inquiries or quotations. |
| Allura Management | Informed of long outages and data risks; decides on paid plans and outside monitoring. |

## What is monitored

| What | How | How often | Alert goes to | Evidence |
|---|---|---|---|---|
| Website answers (Home, Contact Us, admin sign-in) | GitHub Actions "Uptime check" (`.github/workflows/uptime-check.yml`), 20 s per try, one retry | Set to every 10 min; GitHub actually runs it 1–4 times a day (median gap 8.6 h) | Failure email to the repository owner and a "Website down" issue in the repository | `docs/evidence/dec17/uptime_export.csv` |
| Website answers (proposed) | Outside monitor, e.g. UptimeRobot free plan | Every 5 min | Email to the Technical Maintainer and the Website Admin | Pending Management (incident I-04) |
| Weekly database backup | GitHub Actions "Database backup", encrypted, kept 90 days | Monday 02:00 | Failure email to the repository owner | `docs/evidence/dec17/backup_activation.md` |
| Website email | Sending window shows "Saved, but NOT emailed" with Try again | Each send | The staff member sending | `docs/evidence/dec16/email_tests.md` |
| Memory and errors | Render dashboard: Metrics and Logs | Weekly look; on any alert | – | `docs/memory_baseline.md` |
| Domain expiry | Registrar auto-renew and a reminder 30 days before | Yearly | Render & Domain Account Holder | SOP-11 F |

## Severity and response

| Level | Example | Respond within | Who acts | Who is told |
|---|---|---|---|---|
| 1 – Critical | Website or admin site down; data lost or exposed; sign-in broken for everyone | Start within 1 hour (working hours), same day otherwise | Technical Maintainer | Allura Management and Operations Team the same day |
| 2 – High | Inquiry forms or emails not working; backup failed; one admin page broken | Same working day | Technical Maintainer | Website Admin; Allura Management if longer than 1 working day |
| 3 – Medium | Slow pages; a wrong label or picture; one Website Content section wrong | Within 3 working days | Technical Maintainer or Website Admin | Website Admin |
| 4 – Low | Cosmetic issues, wording | Next planned change | Website Admin | – |

## Escalation steps

1. **Detect.** An alert email or "Website down" issue, a failed backup email, or a report from staff or a client.
2. **Confirm** (Technical Maintainer, within 15 min of seeing it): open the site in a private window; check the
   Render dashboard (status, latest deploy, logs) and the GitHub Actions run.
3. **Fix or roll back** (SOP-11 E, SOP-10 E): a bad deploy is rolled back in Render; a crash is restarted; a
   database problem follows SOP-11 E step 3 (restore the latest backup).
4. **Escalate** if Level 1, or not fixed within the response time: tell Allura Management with what happened,
   the impact and the expected fix time. If access is missing (Render, GitHub, domain), ask the Render & Domain
   Account Holder.
5. **Tell the users** if inquiries may have been lost: the Website Admin checks the Inquiries inbox and the
   info@ mailbox for anything received in the window.
6. **Record.** Add a row to the incident log (`docs/evidence/dec16/incident_log.md`): start, end, what happened,
   impact, cause, fix, preventive measure, owner and deadline, status.
7. **Review** at the next monthly check: close preventive actions or move them to the Defect Register.

## Known limits (Dec 17, 2026)

- GitHub's scheduled checks are best effort, so an outage can go unnoticed for hours (I-04). The outside
  monitor is the agreed improvement, pending Management.
- Alert emails go to the GitHub repository owner; make sure that account's notification email is read daily.
- Render keeps logs for a limited time; save the relevant lines into the incident log row when investigating.
