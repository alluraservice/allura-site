# SOP-06  Website Content Updates (Site Settings, Home, About Us, Services)

| SOP no. | SOP-06 |
| :---- | :---- |
| **Version** | 0.2 · Tentative draft (November 13, 2026\) |
| **Owner** | Brand Custodian (Allura) |
| **Used by** | Brand Custodian; Website Administrator; Technical Maintainer for code changes |
| **How often** | As needed; all pages reviewed every quarter |
| **User test** | Yes (new feature), refined with the website person-in-charge |
| **Related** | [SOP-09](/admin/guides/sop-09) (photos and wording), [SOP-12](/admin/guides/sop-12) (Allura Bot), [SOP-15](/admin/guides/sop-15) (announce changes) |

## 1\. Purpose

Keep company information on the website (contact details, offices, About Us, Home and Services text and photos) correct and consistent everywhere it appears, using the new Admin › Website Content page.

## 2\. Scope

Everything editable in Admin › Website Content: Site settings, Home, About Us and Services. Products are in [SOP-02](/admin/guides/sop-02), Allura Bot wording in [SOP-12](/admin/guides/sop-12). Layout changes, new sections or new pages are code changes ([SOP-10](/admin/guides/sop-10)).

| New  Before this version, every text change on these pages needed a code change. Now the Brand Custodian (or an admin they delegate) makes it in the admin site, and one change to the phone, email or offices updates the top bar, footer, Contact Us, Allura Bot, printed letterhead, reply signatures and email footers together. |
| :---- |

## 3\. Roles and responsibilities

| Role | Responsibility |
| :---- | :---- |
| Requester (any staff) | Sends the change request with the exact new wording or photo and the reason. |
| Brand Custodian | Approves the change against the Brand Bible; makes it in Website Content (or delegates to the Website Administrator); checks the result. |
| Allura Management | Approves company facts: offices, leaders, credentials, figures. |
| Technical Maintainer | Makes changes that need code (layout, new sections). |

## 4\. Before you start

* The exact new text, or the new photo (real Allura photo with consent; about 1,600 px wide; under 8 MB).

* Approval from the Brand Custodian, and from Management for company facts.

## 5\. Procedure

![Website Content Updates (Site Settings, Home, About Us, Services): flowchart](/guides-img/sops/sop-06-website-content.svg)

*Figure 6\. SOP-06 flow: from a change request to a checked page*

### A. Request and approve the change

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Write the request: page, what to change, exact new text or photo, reason. \[To confirm\] Proposed: a “Website change requests” sheet in 01 SOPs and User Manuals. |  |
| 2 | The Brand Custodian approves or returns it within 2 working days; Management approves company facts. |  |

### B. Make the change in Website Content

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Admin menu › **Website** and open the right tab (Site settings, Home, About Us or Services). | [7.1 Website Content ↗](/admin/guides/manual-7#s-7-1) |
| 2 | Contact details, offices, maps, social links or footer text: edit them in **Site settings**. | [7.2 Site settings ↗](/admin/guides/manual-7#s-7-2) |
| 3 | Page text: edit the field; for lists use \+ Add, ↑ and Remove; for photos use Upload a new photo. | [7.3 Lists and photos ↗](/admin/guides/manual-7#s-7-3) |
| 4 | Click **Save changes**. Fix anything a “Not saved” message names. | [7.5 Save and undo ↗](/admin/guides/manual-7#s-7-5) |

### C. Check the result

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Click **View page ↗**; wait up to a minute and hard-refresh (Ctrl+F5). Check every page that shows the change, on a computer and a phone. | [7.5 Save and undo ↗](/admin/guides/manual-7#s-7-5) |
| 2 | For contact details also check the top bar, footer, Contact Us and Allura Bot's contact answers. | [7.2 Site settings ↗](/admin/guides/manual-7#s-7-2) |
| 3 | If something is wrong, **Undo last save**, or fix it and save again. | [7.5 Save and undo ↗](/admin/guides/manual-7#s-7-5) |

### D. Changes that need code

| Step | Action | How (User Manual) |
| :---- | :---- | :---- |
| 1 | Layout, new sections, menu items or new pages: send the approved request to the Technical Maintainer ([SOP-10](/admin/guides/sop-10)). | [11.2 Where content lives ↗](/admin/guides/manual-11#s-11-2) |

## 6\. Checks

* The same phone, email and office addresses appear everywhere (top bar, footer, Contact Us, letterhead, emails, Allura Bot).

* No reply-time promises and no privacy-policy references until Allura publishes one.

* Text follows the Brand Bible voice (Professional & Relational); facts are current and provable.

* Photos are real and consented; stock photos only as blurred green backgrounds ([SOP-09](/admin/guides/sop-09)).

| \[To confirm\]  The top bar and footer show “BGC, Taguig City” while Contact Us and the letterhead show Legazpi City and Bacoor. Decision D4 (official office list) settles it; then update Site settings once. |
| :---- |

## 7\. Troubleshooting

| Problem | What to do |
| :---- | :---- |
| The website still shows the old text | Wait a minute, then hard-refresh (Ctrl+F5 or Cmd+Shift+R). |
| “Not saved: …” | Fix what the message names (empty title, email without @, a link not starting with https://). |
| A photo looks stretched or loads slowly | Upload a better photo, about 1,600 px wide. |
| A saved change is wrong | Undo last save on that tab. |

## 8\. Records

The admin site keeps every save with date and name (status line, and the site\_content\_history table). Keep the approved request with the change.

## 9\. Open points for the final version

* Who besides the Brand Custodian may save in Website Content.

* Who approves company facts.

* Where change requests are logged.
