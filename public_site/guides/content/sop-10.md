# SOP-10  Website Code: Maintenance and Publishing Updates

| SOP no. | SOP-10 |
| :---- | :---- |
| **Version** | 1.0 (December 2026) |
| **Owner** | Technical Maintainer (see [SOP-00](/admin/guides/sop-00) for the position in each tier) |
| **Used by** | Technical Maintainer |
| **How often** | As needed; dependency and security check every quarter |
| **Related** | [SOP-11](/admin/guides/sop-11), [SOP-12](/admin/guides/sop-12), [SOP-13](/admin/guides/sop-13) |

## 1\. Purpose

Let a technical person safely change, test and publish the website code, and roll back if something breaks.

## 2\. Scope

The repository alluraservice/allura-site (branch main), running the site locally, publishing to Render, rolling back, and quarterly maintenance. Everyday text, contact and photo changes are no longer code changes ([SOP-06](/admin/guides/sop-06)).

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Technical Maintainer | Makes and tests code changes, publishes them, keeps the change log. |
| Render & Domain Account Holder | Gives access to Render logs and settings when needed ([SOP-11](/admin/guides/sop-11)). |

## 4\. Before you start

* A GitHub account with write access to alluraservice/allura-site.

* Git, Python 3 with pip, PostgreSQL and a code editor on the computer.

## 5\. Procedure

![Website Code: Maintenance and Publishing Updates: flowchart](/guides-img/sops/sop-10-code-publishing.svg)

*Figure 8\. SOP-10 flow: change, test, publish, check or roll back*

### A. Know the structure

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Read the code map and where content now lives. | [11.1 Code structure ↗](/admin/guides/manual-11#s-11-1) |

### B. Run the site on your computer

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Clone, install packages, create the local database allura\_db, run python index.py. | [11.3 Run locally ↗](/admin/guides/manual-11#s-11-3) |

### C. Make and test a change

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | git pull; one change at a time; test at computer and phone width; commit with a clear message. | [11.4 Publishing ↗](/admin/guides/manual-11#s-11-4) |

### D. Publish

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | git push to main; wait for the Render deploy to go live; check the changed pages (Ctrl+F5). | [11.4 Publishing ↗](/admin/guides/manual-11#s-11-4) |
| 2 | Record the change (date, what, commit link) in the change log. |  |

| Note  Render publishes main automatically when Auto-Deploy is on in the web service settings; otherwise use Manual Deploy › Deploy latest commit. |
| :---- |

### E. Roll back a broken update

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | git revert &lt;commit id&gt; and git push, or redeploy the previous deploy in Render. Fix locally before publishing again. | [11.4 Publishing ↗](/admin/guides/manual-11#s-11-4) |

### F. Quarterly maintenance

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Check the main pages and admin functions: sign-in, add item, reply to inquiry, print, save in Website Content. |  |
| 2 | Review dependency updates and security alerts; update packages one at a time, testing locally first. |  |
| 3 | Confirm no passwords, .env files, backups or client data are in the repository. |  |

## 6\. Checks

* Every change tested locally and checked live.

* Never commit passwords, .env files, backups or client data.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| Local “Connection refused” or database error | Start PostgreSQL, then run python index.py again. |
| A page shows “error404” | The address isn't in the routes in public\_site/index.py. |
| Style changes don't show | Hard-refresh; CSS files load in name order, so a later file can override. |
| Emails not sent | SMTP settings missing or blocked; messages go to outbox/. |
| Render deploy fails | Read the build log; usually a package in requirements\_v02.txt or a Python error. Fix locally, push again. |

## 8\. Records

GitHub history plus the change log in 06 Codes › Change Log (Sheets).
