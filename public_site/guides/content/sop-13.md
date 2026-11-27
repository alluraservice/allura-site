# SOP-13  Reporting and Fixing Website Problems

| SOP no. | SOP-13 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Technical Maintainer |
| **Used by** | Any Allura staff (reporting); Technical Maintainer (fixing) |
| **How often** | Whenever something on the website or admin site is wrong |
| **User test** | Not needed |
| **Related** | [SOP-10](/admin/guides/sop-10), [SOP-11](/admin/guides/sop-11) |

## 1\. Purpose

Make sure every website problem is reported with enough detail to fix it, reaches the right person, and is closed with a record.

## 2\. Scope

Problems on the public website or admin site: a page not loading, broken images or links, forms not sending, wrong behaviour, error messages. Wrong content is fixed through [SOP-06](/admin/guides/sop-06) or [SOP-12](/admin/guides/sop-12); outages through [SOP-11](/admin/guides/sop-11) E.

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Anyone who notices a problem | Reports it with the details below. |
| Technical Maintainer | Acknowledges, fixes or escalates, and records it. |
| Render & Domain Account Holder | Helps with hosting or domain causes ([SOP-11](/admin/guides/sop-11)). |
| Allura Management | Is informed of anything affecting clients for more than 10 minutes. |

## 4\. Before you start

* Check “On-screen messages and what to do” first: many messages have a simple fix ([User Manual 12 ↗](/admin/guides/manual-12)).

## 5\. Procedure

### A. Report the problem

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Write down: the page address, what you did, what you expected, what happened, the exact message, date and time, device and browser. |  |
| 2 | Take a screenshot. Never include passwords in the report. |  |
| 3 | Send it to the Technical Maintainer. \[To confirm\] Proposed: a “Website issues” sheet in 06 Codes, plus a message to the Technical Maintainer. |  |

### B. Judge how urgent it is

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | **Urgent**: the website is down, forms can't be sent, or admins can't sign in. Handle now ([SOP-11](/admin/guides/sop-11) E). |  |
| 2 | **Normal**: a page or feature is wrong but clients can still reach Allura. Fix within the week. |  |
| 3 | **Low**: cosmetic. Group with the next planned change. |  |

### C. Fix, check and close

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Reproduce the problem locally, fix it and publish ([SOP-10](/admin/guides/sop-10)). | [11.4 Publishing ↗](/admin/guides/manual-11#s-11-4) |
| 2 | Ask the person who reported it to confirm it's fixed; record cause and fix in the issues sheet. |  |

## 6\. Checks

* Every report has a page, a time and a screenshot.

* Urgent problems are acknowledged the same working day.

* Every issue is closed with its cause and fix recorded.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| It only happens on one computer | Try another browser, clear the cache, hard-refresh; include the browser in the report. |
| The Technical Maintainer can't be reached | For an outage, the Render account holder follows [SOP-11](/admin/guides/sop-11) E (restart, roll back). |

## 8\. Records

Website issues sheet: date, reporter, page, problem, urgency, cause, fix, closed date.

## 9\. Open points for the final version

* Where issues are logged and how the Technical Maintainer is contacted after turnover.
