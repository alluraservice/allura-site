# SOP-01  Admin Site: Signing In and Account Security

| SOP no. | SOP-01 |
| :---- | :---- |
| **Version** | 1.0 (December 2026) |
| **Owner** | Website Administrator (Allura) (see [SOP-00](/admin/guides/sop-00) for the position in each tier) |
| **Used by** | Everyone with an admin account |
| **How often** | Every sign-in; password change at least every 6 months |
| **Related** | [SOP-05](/admin/guides/sop-05) (accounts), [SOP-14](/admin/guides/sop-14) (access register) |

## 1\. Purpose

Make sure only authorized Allura staff can open the admin site, and that every admin can sign in, change a password, recover a forgotten one and sign out safely.

## 2\. Scope

The Login pop-up, My Account, password rules, password recovery and logging out. Adding or removing admins is in [SOP-05](/admin/guides/sop-05).

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Every admin user | Keeps their password private, sets their own password on first sign-in, keeps their personal (backup) email current, logs out on shared computers. |
| Admin with “Can manage accounts” | Resets a colleague's password when email recovery isn't possible ([SOP-05](/admin/guides/sop-05)). |
| Technical Maintainer | Fixes sign-in errors caused by the system ([SOP-13](/admin/guides/sop-13)). |

## 4\. Before you start

* Your login email (the address your invite was sent to) and your password; on first sign-in, the temporary password from your invite.

* A computer or phone you trust. On a shared computer, log out and close the browser afterwards.

## 5\. Procedure

![Admin Site: Signing In and Account Security: flowchart](/guides-img/sops/sop-01-sign-in.svg)

*Figure 2\. SOP-01 flow: signing in and recovering a password*

### A. Sign in

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Open the website and click the person icon (Login). | [1.2 Signing in ↗](/admin/guides/manual-1#s-1-2) |
| 2 | Enter your login email and password, then **LOGIN**. You land on the admin Home page; with a temporary password, on My Account. | [1.2 Signing in ↗](/admin/guides/manual-1#s-1-2) |
| 3 | If a message appears, follow the troubleshooting table below. | [12 Messages ↗](/admin/guides/manual-12) |

### B. Set your own password (first sign-in) or change it

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Open **My Account** (person icon in the admin menu). | [2.1 My Account ↗](/admin/guides/manual-2#s-2-1) |
| 2 | Type the current (or temporary) password, then a new one that meets every rule, twice. Click **Update password**. | [2.2 First sign-in ↗](/admin/guides/manual-2#s-2-2) |

### C. Keep your profile current

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | On My Account, check Full name, Personal email and Contact number, then **Save changes**. The personal email must be one you can always open. | [2.1 My Account ↗](/admin/guides/manual-2#s-2-1) |

### D. Recover a forgotten password

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Login pop-up › **Forgot password?** › enter your login or personal email › **Send recovery email**. When it has gone, the button reads **Send another recovery email** with “Recovery email sent at <time>” under it; use it only if the first email doesn't arrive within a few minutes (each new link cancels the previous one). | [2.3 Forgot password ↗](/admin/guides/manual-2#s-2-3) |
| 2 | Open the link within 60 minutes, set and confirm a new password, **Set new password**. | [2.3 Forgot password ↗](/admin/guides/manual-2#s-2-3) |
| 3 | If the email can't be sent, ask an admin with “Can manage accounts” to reset it ([SOP-05](/admin/guides/sop-05) D). | [6.3 Manage account ↗](/admin/guides/manual-6#s-6-3) |

| Note  If the recovery email can't be sent, you see “We couldn't send the recovery email right now.” Ask an admin with “Can manage accounts” to reset your password ([SOP-05](/admin/guides/sop-05)). |
| :---- |

### E. Sign out

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Click **Logout** › **YES**. On a shared computer also close the browser window. | [1.4 Signing out ↗](/admin/guides/manual-1#s-1-4) |

## 6\. Checks

* No one stays on a temporary password (Accounts shows them as “Awaiting first login”).

* Passwords are never shared, written down, or sent in chat or email.

* Each admin's personal email on My Account is current.

* The default admin password has been changed.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| “Incorrect email or password.” | Check spelling and Caps Lock; use Forgot password, or ask an admin to reset it. |
| “Too many incorrect attempts… sign-in is paused for 5 minutes.” | After 5 wrong passwords in a row the account is paused for 5 minutes (even the right password is refused during the pause; the message says how long is left). Wait, then type the password carefully. If you have forgotten it, use Forgot password; a new password ends the pause at once. |
| “This account is inactive.” | An admin with “Can manage accounts” sets your Status to Active ([SOP-05](/admin/guides/sop-05)). |
| “This link has expired or was already used” | Request a new link and use it within 60 minutes. |
| “Please sign in to continue…” | Your session ended (tab closed). Sign in again. |

## 8\. Records

The system records each admin's last sign-in and when the password was last changed (Accounts page).
