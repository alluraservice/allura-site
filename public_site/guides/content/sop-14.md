# SOP-14  Access Register and Turnover of Accounts

| SOP no. | SOP-14 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Allura Management |
| **Used by** | Management; Render & Domain Account Holder; Brand Custodian; Social Media Point Person |
| **How often** | When someone joins or leaves; quarterly review; once at turnover (December 18, 2026\) |
| **User test** | Not needed |
| **Related** | [SOP-05](/admin/guides/sop-05) (admin site accounts), [SOP-08](/admin/guides/sop-08), [SOP-11](/admin/guides/sop-11) |

## 1\. Purpose

Allura always knows who holds access to every system the website depends on, and never depends on one person (or on the developer) to get in.

## 2\. Scope

Admin site, Google Drive (Allura Website Files), GitHub repository, Render, domain registrar, Facebook page, LinkedIn page, the info@ mailbox and the email service.

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Allura Management | Keeps the access register and approves every access change. |
| Each system's owner (see register) | Adds and removes people in that system and updates the register. |

## 4\. Before you start

* The access register. \[To confirm\] Proposed: 08 Org Structure › Access Register (Sheets), restricted to Management.

## 5\. Procedure

### A. Keep the register

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | One row per system: system, link, owner (Allura employee), people with access and their level, at least one backup person, last review date. Never store passwords in it. |  |
| 2 | Every system has at least two Allura people with full access. |  |

| System | Access is managed in | Minimum holders |
| :---- | :---- | :---- |
| Admin site | Admin › Accounts ([SOP-05](/admin/guides/sop-05), [User Manual 6 ↗](/admin/guides/manual-6)) | 2 with “Can grant access” |
| Google Drive › Allura Website Files | Drive › Share (owner: Allura account) | Owner \+ 1 editor |
| GitHub alluraservice/allura-site | GitHub › Settings › Collaborators | 2 admins |
| Render (web service and database) | Render › Team / Account settings | 2 Allura employees |
| Domain registrar | Registrar account | 2 Allura employees |
| Facebook and LinkedIn pages | Page access / Manage admins ([User Manual 9.5 ↗](/admin/guides/manual-9#s-9-5)) | 2 admins |
| info@ mailbox and email service | Email provider | 2 Allura employees |

### B. Someone joins, changes role or leaves

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Management approves; each system owner adds or removes access the same day (on a leaver's last working day, before they leave). |  |
| 2 | Admin site: [SOP-05](/admin/guides/sop-05). Shared passwords the leaver knew (for example a shared mailbox): change them. | [6.3 Manage account ↗](/admin/guides/manual-6#s-6-3) |
| 3 | Update the register. |  |

### C. Quarterly review

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Check every row against current staff; remove unneeded access; record the review date. |  |

### D. Turnover from the developer (December 18, 2026\)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Transfer ownership of Allura Website Files to the Allura-owned account ([SOP-08](/admin/guides/sop-08)). |  |
| 2 | Move or confirm the GitHub repository under an Allura-owned account (C-08) and remove the developer's admin role unless Allura keeps him on call. |  |
| 3 | Confirm Render and domain accounts are held by Allura employees only (the developer no longer has Render access). |  |
| 4 | Change the default admin password and any password the developer knew (C-01); remove his admin-site account or set it Inactive. |  |
| 5 | Hand over this SOP set and the User Manual; record the turnover in the register. |  |

## 6\. Checks

* Every system has at least two Allura holders.

* No system depends on a personal account of someone outside Allura.

* The register matches reality at each quarterly review.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| Nobody at Allura can get into a system | Use the registrar's or platform's account-recovery process with the company documents; add a second holder right after. |

## 8\. Records

The access register, with a dated row for every change and review.

## 9\. Open points for the final version

* Where the register lives and who in Management keeps it.

* Whether the developer stays on call after turnover, and with what access.
