# SOP-11  Hosting, Domain and Database Upkeep

| SOP no. | SOP-11 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Render & Domain Account Holder (Allura employee) |
| **Used by** | Account holder; Technical Maintainer |
| **How often** | Daily alert check; weekly backup; restore test monthly at first, then quarterly; domain renewal yearly |
| **User test** | Not needed |
| **Related** | [SOP-10](/admin/guides/sop-10), [SOP-13](/admin/guides/sop-13), [SOP-14](/admin/guides/sop-14) |

## 1\. Purpose

Keep the website online, the database safe and the domain renewed on time.

## 2\. Scope

The Render web service and PostgreSQL database (live database allura\_db\_2y6q), uptime monitoring, backups and restores, the domain alluraenterpriseph.com, and what to do when the site is down.

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Render & Domain Account Holder | Holds the Render and domain accounts, pays renewals, gives access to logs and settings. |
| Technical Maintainer | Runs backups and restore tests, investigates outages. |
| Allura Management | Decides on paid plans. |

## 4\. Before you start

* Access to the Render dashboard (Allura employee).

* For backups: PostgreSQL tools (pg\_dump, pg\_restore) and the database's External Database URL (secret: it contains the password).

## 5\. Procedure

### A. Know the plan limits \[To confirm the plans in use\]

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Free plan: the web service sleeps after 15 minutes without visitors (next visit takes about a minute); free databases expire 30 days after creation and have no backups; outgoing email is blocked. |  |
| 2 | Recommendation for Management: paid plans for the web service and database before turnover (C-02, C-03). |  |

### B. Monitor the site

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | An uptime monitor checks the site every 5 minutes and emails the Technical Maintainer and account holder when it's down \[To confirm: to be set up, C-02\]. On an alert, follow E. |  |

### C. Back up the database (weekly)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Run pg\_dump with the External Database URL; upload the file to 06 Codes › Database Backups (restricted). | [11.5 Backups ↗](/admin/guides/manual-11#s-11-5) |
| 2 | Keep the last 8 weekly backups and one per month for 12 months; record each backup in the upkeep log. |  |

### D. Test a restore

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Restore into an empty local database, run the site against it, check items, inquiries, accounts and Website Content. Record the result. | [11.5 Backups ↗](/admin/guides/manual-11#s-11-5) |

![Hosting, Domain and Database Upkeep: flowchart](/guides-img/sops/sop-11-13-site-down.svg)

*Figure 9\. SOP-11 / [SOP-13](/admin/guides/sop-13) flow: when the website is down or broken*

### E. If the website is down

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Check whether it is only slow (a sleeping free service wakes in about a minute). |  |
| 2 | Check the Render dashboard: status, recent deploys, logs. Bad deploy: roll back ([SOP-10](/admin/guides/sop-10) E). Crash: Restart service. | [11.4 Rollback ↗](/admin/guides/manual-11#s-11-4) |
| 3 | Database unavailable or expired: create a new database, restore the latest backup, update DATABASE\_URL, redeploy. | [11.5 Backups ↗](/admin/guides/manual-11#s-11-5) |
| 4 | If down more than 10 minutes, inform Sir JPC (or the Management contact) the same day with the cause and fix. Log the incident. |  |

### F. Renew the domain

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Renew alluraenterpriseph.com at the start of Milestone 6 (November 23, 2026), then every year before expiry. \[To confirm registrar and expiry date\] |  |
| 2 | Turn on auto-renew, keep a valid payment method, set a reminder 30 days before expiry. Don't change DNS records unless the Technical Maintainer asks. |  |

### G. Keep settings safe

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Environment variables on Render hold the secrets; never copy them into documents, chats or code. At least two Allura employees can open the Render and domain accounts ([SOP-14](/admin/guides/sop-14)). | [11.6 Settings ↗](/admin/guides/manual-11#s-11-6) |

## 6\. Checks

* A backup exists for every week and the last restore test passed.

* Domain auto-renew on, expiry date recorded.

* Paid-plan decision recorded before turnover.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| Slow to open in the morning | Normal on the free plan. |
| pg\_dump connection refused or SSL error | Use the External (not Internal) Database URL; check the computer is online. |
| Database “expired” notice | Restore the latest backup into a new database (E); upgrade the plan. |

## 8\. Records

Upkeep log (Sheets): backups, restore tests, incidents, renewals. \[To confirm\] 06 Codes › Upkeep Log.

## 9\. Open points for the final version

* Render plans in use; who holds the Render and domain accounts.

* Registrar and exact expiry date.

* Paid-plan approval.
