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

# One-off data migration (from project root) — note database/migrations/ is not in the repo
python -m database.apply_data_update

# Backup + restore test of the Render DB
DATABASE_URL="<external url>" ./scripts/backup_db.sh
```

Local DB fallback (when `DATABASE_URL` is unset): `postgres:admin@localhost:5432/allura_db`.

Note: `Procfile` says `gunicorn app:app`, but `app.py` only creates the Dash instance — the layout, routes and callbacks are registered by importing `index.py`, so `index:server` is the real entry point.

## Architecture

**Import paths.** `public_site/index.py` appends the project root to `sys.path`, so code in `public_site/` imports siblings by bare name (`import admin_ui`, `from app import app`, `from pages.admin import ...`) and imports `database.*` / `utils.*` from the root. Keep this in mind when adding modules or running scripts.

**Routing is manual.** `index.py` owns `app.layout` (a `dcc.Location`, session stores, navbar/page/footer containers, the Allura Bot widget) and a single `displaypage` callback that maps `pathname` to a page module's `layout` (callable or static). Pages call `dash.register_page(...)` but `use_pages` is not enabled — a new page must be imported in `index.py` and added to the `if/elif` chain. `update_navbar` swaps public vs admin navbar/footer by path prefix.

**Callbacks register on import.** Each page module defines its callbacks with `@callback`/`@app.callback` at module level. `suppress_callback_exceptions = True` because components appear dynamically. Component IDs must be globally unique; admin pages prefix IDs (e.g. `adm-items-`) to avoid clashing with similar public pages.

**Admin auth (`utils/auth.py`).** Sign-in writes a signed Flask session cookie plus a `session-admin-email` `dcc.Store`. `displaypage` only renders `/admin*` pages when `session_matches()`. Additionally, `configure_auth(app)` (called at the end of `index.py`, after all pages are imported) collects every callback defined in modules starting with `pages.admin` or `admin_commonmodules` and blocks them via a `before_request` hook unless the session is valid. So: admin callbacks must live in those modules to be protected, and `configure_auth` must stay after all page imports. Also handles login lockout and flags accounts still using the legacy default password.

**Database layer.**
- `database/dbconnect.py`: `getdblocation()` returns a pooled psycopg2 connection (per-process `ThreadedConnectionPool`, health-checked after idle); `.close()` returns it to the pool. Also `modifyDB` / `getDataFromDB` (pandas) helpers.
- `database/db_handler.py`: all app queries; most go through `_run(sql, params, fetch=..., commit=...)`.
- `database/admin_schema.py`: `ensure_admin_schema()` runs on every app start — idempotent `CREATE TABLE IF NOT EXISTS` / `ALTER ... ADD COLUMN IF NOT EXISTS` steps (each committed separately) plus `ONE_TIME_UPDATES` applied once per DB. Schema changes go here, written to be safely re-runnable.

**Uploaded images** are stored in the `uploaded_images` table (Render's disk is wiped on deploy) and served at `/media/<id>` (`utils/media.py`); an item's `image_url` points at that route, and pages render it as `src=f"/{image_url}"`. Unused images are cleaned up via `delete_image_if_unused`.

**Editable content (`utils/site_content.py`).** Text for settings/home/about/services/allubot lives in the `site_content` table, with `DEFAULTS` in code as fallback and history in `site_content_history`. Read with `get_content(section)` / `settings()`; cached for `CACHE_SECONDS`, so edits aren't instantly visible across workers. Hard-coding copy in page files bypasses the Admin › Website Content editor.

**Other shared modules (public_site/).** `commonmodules.py` (public navbar, login/forgot-password modal, footer), `admin_commonmodules.py` (admin navbar), `site_ui.py` / `admin_ui.py` (page headers and shared UI pieces), `inquiry_forms.py` (saves inquiries from the three public forms with a source channel and reference number, sends acknowledgement email in a thread), `print_docs.py` (printable inquiry record / quotation HTML), `allubot.py` (menu-driven chat; question tree in `TREE`, wording editable via site_content). `public_site/callbacks.py` is not imported anywhere and imports functions that don't exist in `dbconnect` — treat it as dead code.

**Email (`utils/mailer.py`).** SMTP via `SMTP_*` env vars (or a root `.env`). If unconfigured, messages are written as `.eml` files to `/outbox` instead of sent.

**Assets.** `app.py` sets `assets_folder='../assets'`; Dash auto-loads `assets/css/*.css` in filename order (`00_base` → `10_motion`) and `assets/js/*.js`. Several module docstrings reference older CSS filenames (`20_layout.css`, `50_admin.css`, `allubot.css`, `assets/allubot.js`) — map them to the current numbered files.

## Environment variables

`DATABASE_URL`, `DB_POOL_MAX`, `SECRET_KEY` (else derived from `DATABASE_URL`), `SESSION_COOKIE_SECURE`, `RENDER`, `SITE_URL`, `SMTP_HOST/PORT/USER/PASSWORD/FROM/FROM_NAME`, `QUOTATION_VALIDATED` (removes DRAFT label on quotations), `LEGACY_DEFAULT_PASSWORD`, `WEB_CONCURRENCY`, `GUNICORN_THREADS`.

## Conventions

Comments and docstrings are written for non-developer maintainers and often cite tracker/UAT IDs (e.g. C-01, D-01, M4-06); keep that style when editing. `gunicorn.conf.py` exists both at the root and in `public_site/` and should be kept in sync.

## Working rules

- Follow docs/BRAND_RULES.md for all design and UI work, especially buttons.
- The brand font is **Public Sans** (Brand Bible v2.3; League Spartan is retired). Arial only in emails.
- Every button gets a left icon from the Allura icon set (`assets/icons`; 18 px, 8 px gap). Icon-only buttons need an accessible name.
- One defect per change. Keep changes small and test locally before committing.
- Never commit secrets, passwords or database URLs; settings come from environment variables on Render.
- Commit message format: `Fix D-12: <short description>`.
- Do not push or deploy unless the developer asks.
- Name the chat helper "Allura Bot" (never "AlluBot") in all user-facing text.
- Offices: Head office = BGC, Taguig; Main office = Legazpi City. No satellite office (the `satellite_office*` settings exist but are kept empty).
- The quotation PDF keeps its DRAFT label until the Operations Team validates it (`QUOTATION_VALIDATED`).
- Website email is OFF: Render's free plan blocks outgoing email ports. Replies are saved with a "NOT emailed" notice. Do not try to work around this; it waits on the paid-hosting decision.
- Prefer pop-up windows (same style as the public inquiry forms, see `inquiry_forms.py`) for confirmations and validation errors.

## Round 2 UAT results (beta testing, Nov 2026)

Source: "Round 2 · UAT and Usability Evaluation Sheet" (Google Sheets, Defect Log tab).
- Public website: accepted. Admin website: not yet (tasks needing help in inquiries, sign-in, dashboard).
- Google Drive (SOPs, manuals, brand files): weakest area; tester not used to Drive.

### Open defects to fix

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
