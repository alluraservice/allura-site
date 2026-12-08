# Changelog: Dec 8 change requests (branch `changes-dec8`)

Source: `CHANGES_DEC8.md` (items 01–11) plus the feedback given while reviewing.
Everything was checked locally on desktop (1440 px) and phone width (500 px); no page shows an error.

## Public and admin

| Item | Change | Status |
|---|---|---|
| 01–02 | Product photos sit in a square slot on white, scaled to fit (nothing cropped). Without a photo, the Products icon on the light green tile. Used on the catalog, product details, admin item list, item details and the item editor (`site_ui.photo_slot`). | Done |
| 03 | Category cards are the same height and their "View products" buttons line up. Typed arrows replaced by the Allura chevron icon (`ic_after`). | Done |
| 04 | Check-mark bullets replaced by plain dots (`.point-list`). | Done |
| 05 | "Read our story" is a standard solid green button. | Done |
| 06 | Allura Bot window: icons centred, with left icons on the option buttons and an arrow after links. | Done |
| 07 | Every dropdown is an Allura-styled `dcc.Dropdown` (`ui.select`): brand font, colours, chevron, check mark on the chosen item, larger touch targets on phones. Open lists stay above the report and page header. | Done |
| — | Social media template cards: no preview pictures (they went out of date); each card shows a format tile with the size and channels. | Done (feedback) |
| — | SOP, manual and Drive guide wording finalised (version 1.0, no draft or project notes). | Done (feedback) |

## Admin

| Item | Change | Status |
|---|---|---|
| 08 | Inquiries works like an email inbox: folders on the left; the right column shows the list or the open inquiry, with Back, Previous and Next (in list order). Smaller text, no blank band at the bottom, gentle animations (none when reduced motion is set). Feedback: the folders now stay on the left at every width except phones, and no longer stretch when one is chosen. | Done |
| 09 | New account power **Can edit SOPs, manuals and links** (Add / Manage account; only people who can grant access can change it; given once to everyone who can grant access). SOPs, User Manual, Start Here and Social Media Plan are stored in the database with full history (restore any version), and edited in a **word-processor editor** with labelled buttons (feedback: easier for non-technical staff). New guide, Hide guide, **Download as Word**. Google Drive / Social media files / Brand Library links moved to Website Content › **Admin links**. The power is checked on the server in every save; on-page notes show who can edit or whom to ask. | Done |
| — | Website Content opens **read-only**; **Edit** unlocks the tab, Cancel discards, Save puts it live (feedback). | Done |
| — | Brand Library: "Brand Bible v2.2 (Slides)" renamed **Brand Bible** (feedback). | Done |
| 10 | Reports & Analytics: **Customize report** switches each of the 6 headline figures and 7 sections on or off (remembered per account). It applies to the page, Print report and **Download slides**, a PowerPoint with a title slide and one slide per chosen section, with native charts in the Allura colours. New sections are one entry in `SECTIONS`. No new metrics were added (waiting for the Reports Questionnaire). | Done |
| — | Reports feedback: each Customize switch has a one-line description; Print report prints a copy of the report scaled to **one page on Letter, A4 or Legal** (the report on the screen no longer changes size when printing); the slides end with a **Summary** slide. | Done |
| 11 | `docs/drive_structure.md`: every Drive link the site uses, where each is edited, a two-area folder structure (A · used by the admin site, B · reference) and the steps to move. Moving files in Drive keeps all links. | Done (the move itself is done in Drive) |

## Database (all automatic on the next start, `database/admin_schema.py`)

- New columns: `accounts.can_edit_admin_content`, `accounts.report_prefs`.
- New tables: `admin_docs`, `admin_docs_history` (filled from `public_site/guides/` for any guide not yet in the table).
- One-time updates: give the edit power to everyone who can grant access; move the Drive links into `admin_links`;
  rename the Brand Bible link.
- Sort order of inquiries has a tie-breaker (newest id first), so Previous/Next always walk the list in order.

## New dependencies (`requirements_v02.txt`)

`python-docx`, `python-pptx`, `XlsxWriter`, `lxml` (Word download and slides). Render installs them on deploy.

## Left open

- Phase 6 note: slides use native PowerPoint charts, checked in macOS Quick Look. Open one in PowerPoint or
  Google Slides once to confirm the look; the status chart's per-status colours couldn't be checked in Quick Look.
- Drive: rearrange the folder as in `docs/drive_structure.md`. The "01 SOPs and User Manuals" folder still holds the
  older draft documents; replace them with Word downloads if wanted.
- SOP-10 and SOP-11 use the same flowchart picture (from the original documents).
- The sign-in page logs a "javascript:void(0)" console warning (`pages/sign_in.py`, form action); it was there before this branch.
- Outside the guides (removed from the client-facing text, still to do): `generate_hash.py` holds a plain-text
  password, the repository is public, `database/migrations/` is missing, and the weekly backup workflow is not active.
