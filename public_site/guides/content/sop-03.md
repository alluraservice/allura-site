# SOP-03  Admin Site: Handling Inquiries and Quotations

| SOP no. | SOP-03 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Website Administrator (Allura) |
| **Used by** | Admins who answer clients; Sales; Operations |
| **How often** | Every working day (check the Inbox at least once) |
| **User test** | Yes, validated in the UAT on November 17, 2026 |
| **Related** | [SOP-04](/admin/guides/sop-04) (reports), [SOP-07](/admin/guides/sop-07) (inquiries from social media) |

## 1\. Purpose

Every quote and service request from the website is acknowledged, assigned to an owner, followed up and closed, with a complete record and a reference number.

## 2\. Scope

Inquiries from the three website forms (Contact Sales on a product page, the Service Inquiry form, Contact Us): reading, assigning, replying, internal notes, statuses, labels, archiving, exporting, and printing inquiry records and quotations.

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Website Administrator | Checks the Inbox daily, acknowledges and assigns new inquiries, keeps statuses current. |
| Assigned staff member | Handles the client, logs calls and visits as notes, prepares the quotation, resolves the inquiry. |
| Operations Team | Validates the quotation format and commercial terms before website quotations are sent to clients (tracker item M4-06). |
| Allura Management | Reviews the monthly report ([SOP-04](/admin/guides/sop-04)). |

## 4\. Before you start

* An admin account ([SOP-01](/admin/guides/sop-01)).

* For quotations: approved prices and terms, and the client's details.

## 5\. Procedure

![Admin Site: Handling Inquiries and Quotations: flowchart](/guides-img/sops/sop-03-inquiries.svg)

*Figure 4\. SOP-03 flow: from the client's form to an archived inquiry*

### A. Daily check (every working day)

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Open **Inquiries** › Inbox (the dashboard also shows Unread and Urgent counts). Quote the reference number ALR-YYMM-NNNNN in every contact with the client. | [4.1 Inbox ↗](/admin/guides/manual-4#s-4-1) |
| 2 | Use folders, filters and search to find inquiries by channel, status or assignee. | [4.1 Inbox ↗](/admin/guides/manual-4#s-4-1) |

### B. Triage a new inquiry

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Read the details: customer, contact, product or service, message, “Came from”. | [4.2 Triage ↗](/admin/guides/manual-4#s-4-2) |
| 2 | Set **Status** (Urgent for a breakdown or deadline), **Priority**, **Assigned to** and optional **Labels**. Changes save automatically. | [4.2 Triage ↗](/admin/guides/manual-4#s-4-2) |
| 3 | Acknowledge the client (C), then set Status to **In Progress**. | [4.3 Replies ↗](/admin/guides/manual-4#s-4-3) |

### C. Reply to the client

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | **Reply by email**, pick a template if useful, edit it to fit the client. Never promise a reply time or a price in an email reply. | [4.3 Replies ↗](/admin/guides/manual-4#s-4-3) |
| 2 | Check the subject (with the reference number) and **Send reply**. | [4.3 Replies ↗](/admin/guides/manual-4#s-4-3) |

| \[To confirm\]  Until the email service is on (C-03), replies are saved but not emailed. Send the same reply from info@alluraenterpriseph.com with the reference number in the subject. |
| :---- |

### D. Log calls, visits and decisions

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | **Internal note** › type what happened › **Add note**. Notes are never shown to the client. | [4.3 Replies ↗](/admin/guides/manual-4#s-4-3) |

### E. Print an inquiry record or a quotation

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | **Print / PDF** › Inquiry record (filing) or Quotation (client). | [4.4 Print / PDF ↗](/admin/guides/manual-4#s-4-4) |
| 2 | For a quotation, check the addressee and wording, add each line with quantity and unit price, choose VAT, fill in validity, delivery, warranty and payment terms. | [4.4 Print / PDF ↗](/admin/guides/manual-4#s-4-4) |
| 3 | **Print / Save as PDF** › Save as PDF. | [4.4 Print / PDF ↗](/admin/guides/manual-4#s-4-4) |

| Important  Quotations printed from the website are for internal review until the Operations Team validates the format and terms (M4-06). Until then, send clients Allura's current approved quotation format. |
| :---- |

### F. Close, archive and export

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | When the request is completed or the client declines, set Status to **Resolved** (optionally send “Close the inquiry”). | [4.2 Triage ↗](/admin/guides/manual-4#s-4-2) |
| 2 | Archive resolved inquiries; work on several at once with the selection bar. | [4.5 Bulk & export ↗](/admin/guides/manual-4#s-4-5) |
| 3 | Monthly: **Export CSV** and save it in a restricted folder (it holds client contact details). | [4.5 Bulk & export ↗](/admin/guides/manual-4#s-4-5) |

## 6\. Checks

* Every new inquiry is acknowledged and assigned. Internal target: within one business day. This is a team target only; never promise a reply time to clients.

* No inquiry stays New for more than one business day; no Urgent inquiry is unassigned.

* Every call or visit is logged as an internal note.

* External quotations follow the validated format (M4-06).

* Client data is used only to answer the inquiry, never added to marketing lists without consent.

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| “This inquiry has no email address to reply to.” | Call the client and log the call as a note. |
| “Reply was saved to the thread but NOT emailed.” | Send from the info@ mailbox; report it ([SOP-13](/admin/guides/sop-13)) if the email service was already on. |
| “Every item needs a unit price…” | Fill in every price, or 0 for items included free. |
| The print window doesn't open | Allow pop-ups for the website in the browser. |

## 8\. Records

Everything is kept in the inquiry thread (replies, notes, status changes). Monthly: CSV export and the monthly report ([SOP-04](/admin/guides/sop-04)).

## 9\. Open points for the final version

* Who receives and assigns new inquiries day to day.

* Whether service requests go straight to the field engineers.

* The Operations Team contact for quotation validation (M4-06).
