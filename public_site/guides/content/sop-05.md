# SOP-05  Admin Site: Managing Admin Accounts

| SOP no. | SOP-05 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Admin(s) with “Can manage accounts” |
| **Used by** | Admins with “Can manage accounts” or “Can grant access” |
| **How often** | When someone joins, changes role or leaves; access review every quarter |
| **User test** | Not needed |
| **Related** | [SOP-01](/admin/guides/sop-01) (sign-in), [SOP-14](/admin/guides/sop-14) (access register for all systems) |

## 1\. Purpose

Give admin-site access only to the right people, with the right powers, and remove it promptly when no longer needed.

## 2\. Scope

Admin › Accounts: inviting admins, roles, status, powers, password resets, deactivation, deletion and the quarterly review. Access to other systems (Drive, GitHub, Render, domain, social pages) is in [SOP-14](/admin/guides/sop-14).

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Admin with “Can manage accounts” | Adds, edits, resets passwords for and deletes accounts. |
| Admin with “Can grant access” | Gives or removes the two account powers. |
| Allura Management | Approves who gets access and which role. |

## 4\. Before you start

* Management's approval (name, role).

* The person's email address (their login) and, optionally, a contact number.

## 5\. Procedure

![Admin Site: Managing Admin Accounts: flowchart](/guides-img/sops/sop-05-accounts.svg)

*Figure 5\. SOP-05 flow: joiners, movers and leavers*

### A. Invite a new admin

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | **Accounts** › **\+ Invite admin**; fill in name, email, role, status Active; leave powers off unless approved. | [6.2 Invite ↗](/admin/guides/manual-6#s-6-2) |
| 2 | **Send invite**. If “Account created, but the invite wasn't sent”, give the on-screen temporary password privately (never in a group chat). | [6.2 Invite ↗](/admin/guides/manual-6#s-6-2) |
| 3 | Ask the new admin to sign in and set their own password the same day ([SOP-01](/admin/guides/sop-01) B). Record it in the access register ([SOP-14](/admin/guides/sop-14)). | [2.2 First sign-in ↗](/admin/guides/manual-2#s-2-2) |

### B. Change role, status, contact details or powers

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Find the person › **Manage** › change › **Save changes**. | [6.3 Manage account ↗](/admin/guides/manual-6#s-6-3) |

### C. Remove access when someone leaves or changes job

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | On their last working day: **Manage** › Status **Inactive** › Save. | [6.3 Manage account ↗](/admin/guides/manual-6#s-6-3) |
| 2 | Reassign their open inquiries ([SOP-03](/admin/guides/sop-03)), and remove their access to other systems ([SOP-14](/admin/guides/sop-14)). | [4.2 Triage ↗](/admin/guides/manual-4#s-4-2) |
| 3 | After 30 days \[To confirm\], delete the account if not needed: **Manage** › **Delete account**. | [6.3 Manage account ↗](/admin/guides/manual-6#s-6-3) |

### D. Reset someone's password

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | **Manage** › **Reset & email a temporary password**. If it can't be emailed, give the on-screen password privately. | [6.3 Manage account ↗](/admin/guides/manual-6#s-6-3) |

### E. Quarterly access review (January, April, July, October)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Filter Accounts by “Any status”; check each account still needs access with the right role; check “Awaiting first login” and “Can manage accounts”. | [6.1 Accounts page ↗](/admin/guides/manual-6#s-6-1) |
| 2 | Deactivate anyone who no longer needs access; record the review in the access register. |  |

## 6\. Checks

* Only current Allura staff have Active accounts.

* At least two people can grant access.

* No account stays on a temporary password for more than 3 days.

* You can't deactivate or delete your own account; ask another admin.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| “View only” / “You don't have permission to add accounts.” | Ask an admin with “Can manage accounts”. |
| “This is the only active account that can grant access…” | Give “Can grant access” to another active admin first. |
| “The account couldn't be saved…” | Retry after a minute; if it repeats, report it ([SOP-13](/admin/guides/sop-13)). |

## 8\. Records

Accounts shows created date, last sign-in and password status. Each change is recorded in the access register ([SOP-14](/admin/guides/sop-14)).

## 9\. Open points for the final version

* Who holds “Can manage accounts” and “Can grant access” after turnover (C-09).

* How long an inactive account is kept before deletion.
