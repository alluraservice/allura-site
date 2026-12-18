# SOP-11  Hosting, Domain and Database Upkeep

| SOP no. | SOP-11 |
| :---- | :---- |
| **Version** | 1.0 (December 2026) |
| **Owner** | Render & Domain Account Holder (Allura employee) (see [SOP-00](/admin/guides/sop-00) for the position in each tier) |
| **Used by** | Account holder; Technical Maintainer |
| **How often** | Daily alert check; weekly backup; restore test monthly at first, then quarterly; domain renewal yearly |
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
| Allura Management | Approves hosting plans. |

## 4\. Before you start

* Access to the Render dashboard (Allura employee).

* For backups: PostgreSQL tools (pg\_dump, pg\_restore) and the database's External Database URL (secret: it contains the password).

## 5\. Procedure

### A. Know the hosting setup

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | The website runs on Render: one web service for the site and one PostgreSQL database. The plan for each is shown in the Render dashboard. |  |
| 2 | Allura Management approves any change of plan; the Render & Domain Account Holder makes it. |  |

### B. Monitor the site

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | An uptime check (GitHub Actions) opens the website every 10 minutes; if the site doesn't answer, GitHub emails the repository owner. On an alert, follow E. |  |

### C. Back up the database (weekly)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | The backup runs by itself every Monday at 02:00 (Manila) on GitHub (Actions › Database backup): it copies the database, encrypts it with the backup passphrase and keeps the file for 90 days. It needs the two GitHub secrets ALLURA\_DATABASE\_URL and BACKUP\_PASSPHRASE (set Dec 17, 2026). If a run fails, GitHub emails the repository owner: check the two secrets, then click **Run workflow** to run it again. | [11.5 Backups ↗](/admin/guides/manual-11#s-11-5) |
| 2 | Monthly: download the latest encrypted backup from the run's page and upload it to 06 Codes › Database Backups (restricted). Keep one per month for 12 months; record each in the upkeep log. Keep the passphrase in the password manager, never in Drive or chat. |  |
| 3 | If GitHub is not available: run pg\_dump with the External Database URL (or scripts/backup\_db.sh) and upload the file the same way. | [11.5 Backups ↗](/admin/guides/manual-11#s-11-5) |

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
| 1 | Renew alluraenterpriseph.com every year before it expires. The Render & Domain Account Holder keeps the registrar and expiry date in the access register. |  |
| 2 | Turn on auto-renew, keep a valid payment method, set a reminder 30 days before expiry. Don't change DNS records unless the Technical Maintainer asks. |  |

### G. Keep settings safe

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Environment variables on Render hold the secrets; never copy them into documents, chats or code. At least two Allura employees can open the Render and domain accounts ([SOP-14](/admin/guides/sop-14)). | [11.6 Settings ↗](/admin/guides/manual-11#s-11-6) |

## 6\. Checks

* A backup exists for every week and the last restore test passed.

* Domain auto-renew on, expiry date recorded.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| pg\_dump connection refused or SSL error | Use the External (not Internal) Database URL; check the computer is online. |
| Database “expired” notice | Restore the latest backup into a new database (E); upgrade the plan. |

## 8\. Records

Upkeep log in 06 Codes › Upkeep Log (Sheets): backups, restore tests, incidents, renewals.
