# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Allura Enterprise website: a public catalog/inquiry site for medical imaging equipment plus an admin back office (inquiries inbox, items, accounts, website content editor, analytics). Built with Plotly Dash + dash-bootstrap-components on Flask, backed by PostgreSQL, deployed on Render. There is no test suite, linter config, or build step.

- Live at https://alluraenterpriseph.com. Code is in GitHub `alluraservice/allura-site`; Render (free web service for now) redeploys after a push to `main`.
- Developer: Lorenz Gerolaga (Lead Systems Developer). Client point person: Sir John Philip C. Cellona (Allura Enterprise). Decisions below were made with them outside this repo.

## Commands

```bash
pip install -r requirements_v02.txt

# Run locally (opens http://127.0.0.1:8050). Must run from public_site/ — modules import each other by bare name.
cd public_site && python index.py

# Production-style (WSGI callable is index:server; gunicorn.conf.py is picked up from the cwd)
cd public_site && gunicorn index:server

# Backup + restore test of the Render DB
DATABASE_URL="<external url>" ./scripts/backup_db.sh

# Bring a brand-new guide in from a Google Drive export (the unzipped "allura-guides-source" folder). Writes
# public_site/guides/; guides already in the database (admin_docs) are never overwritten. Existing guides are edited
# in Admin › Guides › Edit, not by rebuilding.
python scripts/build_guides.py <path to allura-guides-source>
```

Local DB fallback (when `DATABASE_URL` is unset): `postgres:admin@localhost:5432/allura_db`.

Note: `app.py` only creates the Dash instance — the layout, routes and callbacks are registered by importing `index.py`, so `index:server` is the real entry point (as the `Procfile` says; Render itself uses the start command in its dashboard).

## Architecture

**Import paths.** `public_site/index.py` appends the project root to `sys.path`, so code in `public_site/` imports siblings by bare name (`import admin_ui`, `from app import app`, `from pages.admin import ...`) and imports `database.*` / `utils.*` from the root. Keep this in mind when adding modules or running scripts.

**Routing is manual.** `index.py` owns `app.layout` (a `dcc.Location`, session stores, navbar/page/footer containers, the Allura Bot widget) and a single `displaypage` callback that maps `pathname` to a page module's `layout` (callable or static). Pages call `dash.register_page(...)` but `use_pages` is not enabled — a new page must be imported in `index.py` and added to the `if/elif` chain. `update_navbar` swaps public vs admin navbar/footer by path prefix.

**Callbacks register on import.** Each page module defines its callbacks with `@callback`/`@app.callback` at module level. `suppress_callback_exceptions = True` because components appear dynamically. Component IDs must be globally unique; admin pages prefix IDs (e.g. `adm-items-`) to avoid clashing with similar public pages.

**Admin auth (`utils/auth.py`).** Sign-in writes a signed Flask session cookie plus a `session-admin-email` `dcc.Store`. `displaypage` only renders `/admin*` pages when `session_matches()`. Additionally, `configure_auth(app)` (called at the end of `index.py`, after all pages are imported) collects every callback defined in modules starting with `pages.admin` or `admin_commonmodules` and blocks them via a `before_request` hook unless the session is valid. So: admin callbacks must live in those modules to be protected, and `configure_auth` must stay after all page imports. Also handles login lockout and flags accounts still using the legacy default password.

**Database layer.**
- `database/dbconnect.py`: `getdblocation()` returns a pooled psycopg2 connection (per-process `ThreadedConnectionPool`, health-checked after idle); `.close()` returns it to the pool.
- `database/db_handler.py`: all app queries; most go through `_run(sql, params, fetch=..., commit=...)`.
- `database/admin_schema.py`: `ensure_admin_schema()` runs on every app start — idempotent `CREATE TABLE IF NOT EXISTS` / `ALTER ... ADD COLUMN IF NOT EXISTS` steps (each committed separately) plus `ONE_TIME_UPDATES` applied once per DB. Schema changes go here, written to be safely re-runnable.

**Uploaded images** are stored in the `uploaded_images` table (Render's disk is wiped on deploy) and served at `/media/<id>` (`utils/media.py`); an item's `image_url` points at that route, and pages render it as `src=f"/{image_url}"`. Unused images are cleaned up via `delete_image_if_unused`.

**Editable content (`utils/site_content.py`).** Text for settings/admin_links/home/about/services/allubot lives in the `site_content` table, with `DEFAULTS` in code as fallback and history in `site_content_history`. Read with `get_content(section)` / `settings()`; cached for `CACHE_SECONDS`, so edits aren't instantly visible across workers. Hard-coding copy in page files bypasses the Admin › Website Content editor. The editor is read-only until **Edit** (Dec 8 feedback): the form sits in a disabled `<fieldset class="wc-locked">`; while editing, the other tabs are locked and the toolbar shows Undo / Restore / Cancel / Save (`editor()` in `website_content.py`, state in the `wc-editing` store).

**Quotations (Part E, Dec 17; `utils/quotations.py`, `utils/quotation_pdf.py`, `pages/admin/quote_editor.py`).** Allura's own format (Sales Quotation template v2.5): a server-made A4 PDF (reportlab, imported lazily) with the logo / "SALES QUOTATION" / "Quotation No.: <no.>" / "Inquiry ref.: <ALR no.>" header, the footer with both offices and contacts, and "Page X of Y" on every page; an item never breaks across pages unless it is taller than a page (`NOSPLIT`). No DRAFT label or watermark (Developer decision Dec 17; `QUOTATION_VALIDATED` is no longer read). Fonts are fixed-weight Public Sans TTFs in `assets/fonts/pdf` (OFL), headings and body (Developer decision Dec 17). Template parts (number label, footer office addresses, greeting, opening, nine terms, bank details, closing, Checked by signatory; "Reviewed and recommended by" is always printed blank for the client to sign, D19-01) are the `quotation` section of `site_content`, edited in Website Content › Quotation settings by accounts with "Can grant access" only (`quotations.may_edit_settings`). Never put bank details or staff names in code or seeds (public repo). Per-client parts are typed in Inquiries › Print / PDF › Quotation: staff-typed Quotation No. (not the ALR ref), recipient, lines (Item with title lines, details "- part | price" and an optional photo, or Cost line), VAT, terms, signatories. Each save is a row of `inquiry_quotations` (same number = update, new number = new revision, R4-12); the PDF is made from it when opened (`/quotation-pdf/<id>/<name>`, signed-in only) and can be attached to the reply (`inquiry_attachments.source='quotation'`). A saved quotation keeps its number label, ALR ref and bank details. Signing (D19-02, Dec 19): Prepared by and Checked by are chosen from accounts by Admin role (`PREPARER_ROLES` / `CHECKER_ROLES` in db_handler); each can be switched off, and "House account" drops Checked by. The order is enforced on the server: the preparer signs, then the checker, then the preparer (the checker if there is no Prepared by) presses Send to customer, which attaches the signed PDF to the reply; the reply going out sets `inquiry_quotations.sent_at` (`inquiry_attachments.quotation_id`). Signing copies the person's saved signature (My Account) into the quotation; saving again under the same number clears the signatures; a sent quotation can't be changed under its number. Rules in `utils/quotations.py` (`needed`, `stage`, `sign`, `mark_sent`, `waiting_for`). Signature images (D18-06, `utils/signatures.py`): PNG/JPG ≤ 1 MB, in the `signature_images` table, served only to signed-in admins at `/signature-img/<id>`; a person's saved one (My Account) has `account_id`, quotations use copies whose ids sit in `doc.signatories.<who>.image_id`. Test only with made-up squiggles. Equipment quotation (D19-10, Dec 19; Allura's second sample, which is never put in the repository): optional Principal and Name of the offer (`doc.principal`, `doc.product`; the default opening names them, `Q.default_opening`), Main photo (`doc.main_photo`, centred under the opening), Summary layout `doc.summary_layout` ('detailed' = today's Offer Summary, 'price' = Price Summary: Description | Unit Price, the first item's description being the Name of the offer), a ninth term Machine Origin, terms printed in `doc.term_order` with the labels in `doc.term_labels` (a quotation saved before has neither and keeps the old labels "Delivery Leadtime" / "Validity", `Q.OLD_TERM_LABELS`), line breaks and **bold** in terms, and Offer details `doc.offer.items` [{qty, name (Offer overview), desc (Offer description), free, included}] edited in `pages/admin/offer_editor.py` (one card per component, overview and description side by side; Paste rows; Copy from another quotation) and printed after the signatories on new pages: OFFER OVERVIEW and OFFER DESCRIPTIONS (Pos. numbers: paid first, then free items under "Free Items:"; `Q.offer_items`, `Q.description_cell`). Two or more machines (Dec 19): `doc.offer.machines` [{name}] with each item's `machine` index; each machine gets its own Overview and Descriptions pages (Overview 1, 2, …, then Descriptions 1, 2, …; heading = its name, else the title of the matching non-cost line), Pos. numbers run on through all machines and the free items of every machine come last under a red bold-italic "Free Items:" (`Q.offer_groups`). A line of kind 'bundle' ("Part of the item above (one price)") needs no price and shares one Price Summary row with the item above. A quotation without these fields prints exactly as before (checked pixel by pixel; `tests/test_quotations.py`). Quotations are PDF only (D19-11, Dec 19): the Word download of D18-07 (`utils/quotation_docx.py`, `/quotation-docx/...`) was removed at Allura's request; don't add it back. (The guides' "Download as Word" is separate and stays.) Seeds hold placeholders only ("[Bank name]"); Allura types the real details after deploy.

**Other shared modules (public_site/).** `commonmodules.py` (public navbar, login/forgot-password modal, footer), `admin_commonmodules.py` (admin navbar), `site_ui.py` / `admin_ui.py` (page headers and shared UI pieces), `inquiry_forms.py` (saves inquiries from the three public forms with a source channel and reference number, sends acknowledgement email in a thread), `print_docs.py` (printable inquiry record HTML; its older quotation HTML is no longer used), `allubot.py` (menu-driven chat; question tree in `TREE`, wording editable via site_content).

**Email (`utils/mailer.py`).** SMTP via `SMTP_*` env vars (or a root `.env`). If unconfigured, messages are written as `.eml` files to `/outbox` instead of sent. Every email uses `_branded_html` (D19-08: logo header, both offices and contacts in the footer; Arial). Staff notices about an inquiry (D19-04) are in `utils/notify.py` (sent in a thread to the involved admins' account emails, never to the person who acted). Customer replies (D19-05, `utils/inbound_mail.py`): when `IMAP_HOST` is set, customer emails get the website mailbox (`INBOUND_ADDRESS`) added to Reply-To and a thread started from `index.py` reads that mailbox read-only every `INBOUND_MINUTES`; a reply matched by its ALR number (or the sender's inquiry email) becomes an `inquiry_messages` row of kind `customer`, with its files; `inbound_emails` keeps each Message-ID so it is added once.

**Admin navigation and pages.** The admin sidebar is built from `ADMIN_NAV` in `admin_commonmodules.py` (groups of `(label, href, icon, soon)`); a new admin page needs only an `ADMIN_NAV` entry plus a route in `index.py` (the Dashboard's Quick access cards were removed on Dec 19, D19-07; the Dashboard shows Latest inquiries on the left and Notifications on the right). Pages: Dashboard, Reports & Analytics, Inquiries, Items, Categories & Modalities (`/admin/categories`), Icons bank (`/admin/icons`), Website Content, Social Media & Drive (`/admin/social-media`), Guides (`/admin/guides`, one page per guide at `/admin/guides/<slug>`), Accounts, My Account. Tabbed pages (Website Content, Guides, Social Media & Drive) use `dbc.Tabs(className="wc-tabs")`; Guides and Social Media & Drive also open a tab from `?tab=<id>`.

**Icons bank (`utils/icons.py`, `pages/admin/icons_bank.py`).** Every icon the site can use: the SVGs in `assets/icons/` plus SVGs uploaded in Admin › Icons bank. Uploads are cleaned by `clean_svg` (whitelist of drawing tags/attributes, no scripts/links/DOCTYPE, 200 KB max), stored in the `uploaded_icons` table and served publicly at `/icons/<id>.svg`. Icon keys are `"file:<name>"` or `"upload:<id>"`; categories and modalities store one in their `icon` column (C-09), and `site_ui.entity_icon(key, name)` resolves it, falling back to `catalog_icon(name)`. `icon_tiles(..., picker=...)` is the shared grid, reused as the icon picker. An uploaded icon can't be deleted while a category or modality uses it.

**Guides (`pages/admin/guides.py`, `utils/admin_docs.py`).** Since Dec 8 item 09 the SOPs, User Manual, Start Here and Social Media Plan live in the `admin_docs` table (Markdown body plus title, number, owner, how often, summary, position, hidden), with every save copied to `admin_docs_history` (History › Restore; the first change also stores the original). The database is the master copy. `public_site/guides/` (`pages.json`, `content/<slug>.md`, the output of `scripts/build_guides.py`) only seeds guides missing from the table on app start (`_admin_docs_seed` in `admin_schema.py`) and is the read-only fallback if the database is down. "On this page" and heading ids come from `admin_docs.outline()` (same rule as the build, so `#s-4-3` links keep working); a plain "SOP-xx" in the text is linked at display time (`link_sops`). Routes: `/admin/guides/<slug>`, `/admin/guides/<slug>/edit`, `/admin/guides/new/<sop|manual>`; "Download as Word" is `/guides-docx/<slug>.docx` (`utils/guide_docx.py`, python-docx; SVG flowcharts use the PNG copy next to them). Screenshots are served only to signed-in admins at `/guides-img/...`; pictures added in the editor go into `uploaded_images`. The editor is a word processor (`#gd-visual`, contentEditable; labelled buttons and its own Undo/Redo in `assets/js/guide_editor.js`); `utils/guide_html.py` converts Markdown → HTML on load and HTML → Markdown on save (round-trips all current guides unchanged; drops pasted styles and `data:` pictures). A guide that wasn't touched is saved exactly as it was. "Edit as plain text (advanced)" shows the Markdown with a preview.

**Editing power for guides and admin links (item 09).** `accounts.can_edit_admin_content` ("Can edit SOPs and manuals"): toggled on the Accounts page (Add and Manage) only by someone with `can_grant_access`. `admin_docs.may_edit()` reads it fresh from the signed session on every call; every guide save callback (save / hide / restore / picture upload) checks it on the server. Since Dec 17 the links have their own power, `accounts.can_edit_drive_links` ("Can edit Drive and Brand Library links", `admin_docs.may_edit_links()` / `ask_links_text()`), checked by Website Content › Admin links (save / undo; `RESTRICTED` in `website_content.py` maps a tab to its check) and by Social Media & Drive › Brand Library › **Edit links** (a window that saves the folder link and the Brand Library links to the same `admin_links` section, with history). Pages show an on-page note: "You can edit…" with an Edit button, or "To change this…, ask <names>".

**Social Media & Drive (`pages/admin/social_media.py`).** Post templates live in the `social_templates` table (seeded once from `database/seed/social_templates.json`); "Create post" opens a template's Google Slides file in a new tab (no Google API) and shows its ready captions. Brand Library links, Social media files and Google Drive folder links (`brand_library`, `social_files`, `drive_*_url`) are the `admin_links` section of `site_content`, edited in Website Content › Admin links (`/admin/website?tab=admin_links`) by accounts with `can_edit_admin_content` only; `settings()` still returns them merged into the site settings. The live thumbnail fetch (`/social-thumb`) was removed on Dec 8: template cards show a format tile instead. `public_site/guides/social_posts.json` is still written by the guides build but no page reads it any more.

**Seed files.** `database/seed/*.json` are read by `admin_schema.py` one-time updates. A seed only fills empty settings or inserts with `ON CONFLICT DO NOTHING`, so staff edits are never overwritten and deleted rows don't come back.

**Reports & Analytics (`pages/admin/analytics.py`).** The report is built from two registries: `FIGURES` (headline tiles) and `SECTIONS` (findings, charts, tables), each entry with a `page` function and a `slide` function. "Customize report" switches them on or off (saved per account in `accounts.report_prefs`); the choice applies to the page, Print report and "Download slides" (.pptx via python-pptx with native charts, `utils/report_slides.py`; no kaleido/browser needed). To add a metric later, add one registry entry (with a short `desc` shown under its switch). Print report (`assets/js/admin_print.js`) prints a scaled copy of the sheet (`#report-print-copy`) sized to fit one page on Letter, A4 or Legal; the on-screen report is never resized. The deck ends with a Summary slide.

**Shared admin UI (`admin_ui.py`, `site_ui.py`).** Use these instead of new one-offs:
- buttons: `ic(label, icon)` for a labelled button, `icon(name)` + `named(label)` for an icon-only button (tooltip and accessible name). Icons are CSS masks (`.btn-i`) in `currentColor`.
- forms and lists: `labeled(label, component, for_id)` for filter labels; `search_box(target, placeholder, id)` with `ITEM` / `filter_item(text)` / `filter_group(text)` / `filter_empty()` for live search (`assets/js/list_filter.js`, no callback needed).
- windows: `delete_modal` / `deleting_state` for delete confirmations; `message_window` + `problem_body` + `register_message_close` for result and validation pop-ups.
- page header: `page_header(..., crumbs=[ADMIN_HOME, (label, href), ...], guide='manual-4')`, where `guide` adds the "User guide" button.

**Dash gotchas found in this codebase.** `dcc.Link` accepts no `aria-label` and `html.Img` no `loading`. An unknown keyword raises a TypeError, which empties whatever the callback was drawing (an empty Items list once came from this). For a link's accessible name, use hidden text (`className="visually-hidden"`) plus `title`. Test a changed callback by calling it directly or by loading the page.

**Font.** Public Sans everywhere: website, admin, quotation PDF, guide Word and slide downloads (Developer decision Dec 17: Public Sans is the only brand font). On the website, Public Sans (variable font) is self-hosted in `assets/fonts/` and set through the `--font-brand` token in `assets/css/00_base.css`; weights 700 headings, 600 buttons/labels/nav, 400 body. Use the tokens in `00_base.css` for colours and fonts; don't hard-code them.

**Assets.** `app.py` sets `assets_folder='../assets'`; Dash auto-loads `assets/css/*.css` in filename order (`00_base` → `10_motion`) and `assets/js/*.js`. Several module docstrings reference older CSS filenames (`20_layout.css`, `50_admin.css`, `allubot.css`, `assets/allubot.js`) — map them to the current numbered files.

## Memory (Code Optimization, Dec 9; see docs/code_optimization_report.md)

The site must fit Render's 512 MB Starter plan with 1 gunicorn worker (8 threads). Keep it that way:
- Import heavy libraries inside the function that needs them (python-pptx, python-docx, Pillow); never at the top
  of a page module. pandas is no longer used (it cost ~40 MB); the inquiries CSV is written with the csv module.
- Item photos: WEBP at method=2 (half the encoding memory of method=4, same file size).
- Don't keep big data in `dcc.Store` or send it back and forth (e.g. the item editor keeps the processed photo, not
  the original upload).
- Call `utils.media.release_memory()` after big jobs (photo processing, generated downloads).
- `gunicorn.conf.py` replaces the worker after ~2000 requests and warms each new worker up (`post_worker_init`);
  keep both copies of the file identical.
- `requirements_v02.txt` lists only what the code uses plus their dependencies, all pinned (35 packages; reportlab and chardet added Dec 17 for the quotation PDF).
  Python is pinned to 3.12 in `.python-version` (a `PYTHON_VERSION` set on Render would override it).
  Measure with the method in docs/memory_baseline.md before and after a big change.

## Environment variables

`DATABASE_URL`, `DB_POOL_MAX`, `IMAP_HOST/PORT/USER/PASSWORD/FOLDER`, `INBOUND_ADDRESS`, `INBOUND_MINUTES` (D19-05; off when `IMAP_HOST` is empty), `SECRET_KEY` (else derived from `DATABASE_URL`), `SESSION_COOKIE_SECURE`, `RENDER`, `SITE_URL`, `SMTP_HOST/PORT/USER/PASSWORD/FROM/FROM_NAME`, `INQUIRY_NOTIFY_TO` (extra addresses for the new-inquiry notice; the notice also goes to every active account with "Gets new-inquiry emails" switched on in Accounts, `accounts.gets_inquiry_alerts`, and falls back to the site email when there are none), `LEGACY_DEFAULT_PASSWORD`, `WEB_CONCURRENCY`, `GUNICORN_THREADS`, `GUNICORN_MAX_REQUESTS`, `GUNICORN_MAX_REQUESTS_JITTER`.

## Conventions

Comments and docstrings are written for non-developer maintainers and often cite tracker/UAT IDs (e.g. C-01, D-01, M4-06); keep that style when editing. `gunicorn.conf.py` exists both at the root and in `public_site/` and should be kept in sync.

## Working rules

- Follow docs/BRAND_RULES.md for all design and UI work, especially buttons.
- Fonts: **Public Sans** only, for headings and text, on the website, admin and quotation PDF. Arial only in emails (Developer decision Dec 17).
- Every button gets a left icon from the Allura icon set (`assets/icons`; 18 px, 8 px gap). Icon-only buttons need an accessible name.
- One defect per change. Keep changes small and test locally before committing.
- Never commit secrets, passwords or database URLs; settings come from environment variables on Render.
- Commit message format: `Fix D-12: <short description>` for UAT defects; `Change C-12: <short description>` for the Nov 27 change requests (C-01 to C-20).
- Do not push or deploy unless the developer asks.
- Name the chat helper "Allura Bot" (never "AlluBot") in all user-facing text.
- Offices: Head office = BGC, Taguig; Main office = Legazpi City. No satellite office (the `satellite_office*` settings exist but are kept empty).
- The quotation PDF has no DRAFT label or watermark (Developer decision Dec 17, replacing the earlier DR-06 / M4-06 rule); `QUOTATION_VALIDATED` is no longer used.
- Website email is OFF: Render's free plan blocks outgoing email ports. Replies are saved with a "NOT emailed" notice. Do not try to work around this; it waits on the paid-hosting decision.
- Prefer pop-up windows (same style as the public inquiry forms, see `inquiry_forms.py`) for confirmations and validation errors.

## Round 2 UAT results (beta testing, Nov 2026)

Source: "Round 2 · UAT and Usability Evaluation Sheet" (Google Sheets, Defect Log tab).
- Public website: accepted. Admin website: not yet (tasks needing help in inquiries, sign-in, dashboard).
- Google Drive (SOPs, manuals, brand files): weakest area; tester not used to Drive.

### Defects
Status (Nov 28, 2026): D-08, D-12 to D-16 and D-18 to D-21 are fixed (see `git log`); D-09, D-10 and D-11 were closed by D-16 and D-19. D-17 stays blocked until website email is on.


| ID | Area | Problem | Fix wanted |
|---|---|---|---|
| D-08 | Dashboard | "New today" counter is correct but hard to find | Make it more visible on the Dashboard |
| D-09 | Inquiries | Assigning, replying and following SOP-03 still needed help | Covered by D-16 and D-19 |
| D-10 | Drive | Tester looked for "Save"; Google Drive calls it "Download" | Replaced by D-19 – close with D-19 |
| D-11 | Drive | Tester not familiar with Google Drive | Replaced by D-19 – close with D-19 |
| D-12 | Items | Duplicate item name: nothing saved, but no message shown; invalid fields not shown in a window | Pop-up naming the existing item; list invalid fields in a window |
| D-13 | Items | Delete confirmation window shows on the item list but not on the Edit Item page | Same confirmation and result window on Edit Item |
| D-14 | Sign-in | Signing in from /admin/login opens "My account" instead of the Dashboard | Go to the Dashboard after sign-in (keep redirect to a requested admin page, e.g. /admin/inquiries) |
| D-15 | Inquiries | Received time is not Philippine time | Show all dates/times in Asia/Manila (UTC+8) in admin, quotations and exports |
| D-16 | Inquiries | Status and internal-note controls hard to find | Group status, assignee and internal note together with clear labels |
| D-17 | Inquiries | Email replies not sent | Blocked until website email is on (paid Render plan) – do not change yet |
| D-18 | Public site | "Head office" / "Main office" label text too light | Darken the label text |
| D-19 | Drive → admin | Drive files hard to use | Move SOPs and User Manual into the admin site as web pages (not A4 pages), with a Print / PDF option per document (A4 or chosen size); a user-guide button on almost every admin page; social media files stay in Google Drive but open directly from buttons in the admin site; Drive remains the back-up for editable master files |
| D-20 | Items | Request | Create / read / update / delete for categories and modalities |
| D-21 | Admin | Request | Sidebar navigation for the admin site (more pages than the public top bar) |

Suggested order: D-15, D-18, D-13, D-14, D-12, D-08, D-16, then D-20, D-21, D-19.

### Notes from the tester

- Pop-ups after sending forms were "the best addition" – keep that pattern.
- Page animations help (hover/highlight); keep them.
- Staff workflow for inquiries (as described by the tester): sales and service concern → machine concern → register concern → approve → ask for quotation → make quotation → send. Useful when designing inquiry statuses.
