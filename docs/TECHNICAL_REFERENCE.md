# Allura Website – Technical reference

For the Technical Maintainer and IT staff. Version Dec 17, 2026. File-by-file map: `docs/CODE_DIRECTORY_v3.md`.
Developer notes for AI-assisted work: `CLAUDE.md`. Never write setting values (passwords, database URLs, bank
details) in this repository: it is public.

## 1. Architecture

```
Browser ──HTTPS──▶ Render web service (gunicorn, 1 worker × 8 threads, index:server)
                      │  Dash 4.1 app on Flask: public pages + admin pages (callbacks)
                      │  Flask routes: /media, /files, /inquiry-files, /quotation-pdf, /guides-img, /guides-docx, /icons
                      ├──▶ Render PostgreSQL (DATABASE_URL; pooled connections, UTC)
                      └──▶ SMTP server (website email; SMTP_* settings)
GitHub (alluraservice/allura-site, main) ──push──▶ Render redeploys (about 1–2 min)
GitHub Actions: uptime check (scheduled, best effort) · weekly encrypted database backup (Mon 02:00 Manila)
```

- **Routing** is manual: `public_site/index.py` maps each address to a page module (`displaypage`). A new page
  is imported in `index.py`, added to the routing chain, and (for admin pages) to `ADMIN_NAV`.
- **Security:** admin pages render only for a valid signed session; `utils/auth.configure_auth` also blocks every
  callback from `pages.admin*` / `admin_commonmodules` without a valid session. Lockout: 5 wrong passwords →
  5 minutes. Passwords are bcrypt-hashed; reset links expire.
- **Files and pictures** are stored in the database (Render's disk is wiped on every deploy) and served by the
  Flask routes above; inquiry attachments and quotation PDFs are signed-in only.
- **Editable content** (wording, contact details, admin links, quotation template) is the `site_content` table
  with defaults in `utils/site_content.py`; every save is kept in `site_content_history`. Cached 20 s.
- **Times:** stored in UTC, shown in Philippine time (`utils/ph_time.py`).

## 2. Database schema (25 tables)

| Area | Tables |
|---|---|
| Catalog | `types`, `categories`, `modalities`, `items`, `uploaded_images`, `uploaded_files` (datasheets), `uploaded_icons` |
| Inquiries | `inquiries`, `inquiry_messages`, `inquiry_attachments`, `inquiry_quotations` (one row per quotation number / revision), `email_log` |
| Accounts and sign-in | `accounts` (permissions as columns, e.g. `can_grant_access`, `can_edit_admin_content`, `can_edit_drive_links`, `gets_inquiry_alerts`, `report_prefs`), `password_resets`, `admin_users` (older login table: read only as a fallback at sign-in, then copied into `accounts`) |
| Website content | `site_content`, `site_content_history`, `site_settings`, `about_sections` (older tables, kept) |
| Guides | `admin_docs`, `admin_docs_history` |
| Social media and news | `social_templates`, `news_articles`, `news_posts` (older, kept) |
| Housekeeping | `schema_migrations` (which one-time updates have run) |

All tables are created or extended by `database/admin_schema.py` (`ensure_admin_schema()`) on every start:
`CREATE TABLE IF NOT EXISTS` / `ADD COLUMN IF NOT EXISTS`, each step committed separately, so it is safe to run
again. Schema changes go there and must be re-runnable.

## 3. One-time updates and guides

`ONE_TIME_UPDATES` in `admin_schema.py` run once per database (recorded in `schema_migrations`):

| Name | What it does |
|---|---|
| `2026_10_15_unfeature_all_items`, `2026_10_15_add_supplies_and_clinic_products` | Catalog data (Oct) |
| `2026_11_28_brand_library`, `2026_11_28_social_templates` | Seed Brand Library links and post templates (only empty settings; `ON CONFLICT DO NOTHING`) |
| `2026_12_08_admin_content_permission`, `2026_12_08_admin_links_section`, `2026_12_08_brand_bible_label` | Guides/links permission and Admin links section (Dec 8) |
| `2026_12_16_news_permission` | News permission |
| `2026_12_17_drive_links_permission` | "Can edit Drive and Brand Library links" |
| `2026_12_17_guides_round4`, `_guides_lockout_5min`, `_guides_quotations`, `_guides_backup_active` | Guide text updates (Round 4 fixes, 5-minute lockout, quotations and SOP-03 flowchart, automatic backup in SOP-11) |
| `2026_12_17_news_social_media` | Adds the News post "Follow Allura Enterprise on Facebook and LinkedIn" |

**Guides:** the database (`admin_docs`) is the master copy, edited in Admin › Guides. `public_site/guides/` only
seeds guides missing from the database and is the read-only fallback if the database is down. A guide update
(`_guide_refresh`) replaces a guide **only if its text is still one of the shipped versions** (md5 listed in the
update), and saves the old text in History first, so staff edits are never overwritten.

## 4. Run locally

```bash
pip install -r requirements_v02.txt          # Python 3.12 (.python-version)
cd public_site && python index.py            # http://127.0.0.1:8050
```
Without `DATABASE_URL` it uses a local PostgreSQL database (`allura_db` on localhost; see `database/dbconnect.py`).
For tests that change data, use a **test copy**: restore a backup into a separate local database (section 7).
Without SMTP settings, emails are written as `.eml` files to `/outbox` instead of sent.

## 5. Deploy

1. Make one change per commit (`Fix D-xx: …` / `Change C-xx: …`), test locally (SOP-10).
2. `git push origin HEAD:main`. Render builds (`pip install -r requirements_v02.txt`) and starts `gunicorn index:server`
   from `public_site/` (start command in the Render dashboard; `Procfile` says the same).
3. Check: the live home page loads; a new deploy shows a new `?m=` number on the stylesheet links; check the
   changed page. The first start runs any new one-time updates (see the Render log).

## 6. Roll back

- Render dashboard › the web service › Events/Deploys › choose the previous successful deploy › **Rollback**
  (fastest; the database is not changed), **or**
- `git revert <commit>` and push (keeps history; Render redeploys).
- One-time updates are not undone by a rollback; guide updates can be undone from Admin › Guides › History.
  Fix locally before publishing again (SOP-10 E).

## 7. Back up and restore

- **Automatic:** GitHub Actions "Database backup" every Monday 02:00 Manila: `pg_dump` (PostgreSQL 18 client),
  checked with `pg_restore --list`, encrypted with GPG AES-256 using `BACKUP_PASSPHRASE`, kept 90 days as a run
  artifact. Needs repository secrets `ALLURA_DATABASE_URL` and `BACKUP_PASSPHRASE`. First successful run: #8,
  Dec 17, 2026 (`docs/evidence/dec17/backup_activation.md`).
- **Manual / restore test:** `DATABASE_URL="<external url>" ./scripts/backup_db.sh` dumps the database, restores
  it into a local database (filtering Render's `pg_attver` lines, stopping on any error) and compares row counts.
- **Restore an artifact:** `gpg -d allura_db_YYYY-MM-DD.dump.gpg > allura_db.dump`, then
  `pg_restore --no-owner --no-acl -f - allura_db.dump | grep -v "SET (pg_attver=" | psql -v ON_ERROR_STOP=1 -d <database>`.
- Monthly copy to Drive › 06 Codes › Database Backups (restricted); restore test monthly at first (SOP-11).

## 8. Rotate the database password

1. Render dashboard › the PostgreSQL database › rotate / reset the credentials (or create a new user).
2. Copy the new **Internal** URL to the web service's `DATABASE_URL` (Environment) and save: Render redeploys.
3. Copy the new **External** URL to the GitHub secret `ALLURA_DATABASE_URL` (backup job).
4. Update any local `.env` used for backups. If `SECRET_KEY` is not set, sessions are signed with a key derived
   from `DATABASE_URL`, so every admin is signed out once: expected.
5. Check: site loads, admin sign-in works, run the backup workflow once by hand. Record it in the upkeep log.

## 9. Dependencies (pinned in `requirements_v02.txt`, 35 packages)

| Package | Version | Used for |
|---|---|---|
| dash | 4.1.0 | Website framework |
| dash-bootstrap-components | 2.0.4 | Layout components |
| Flask / Werkzeug | 3.1.3 / 3.1.8 | Web server under Dash, file routes |
| gunicorn | 23.0.0 | Production server on Render |
| psycopg2-binary | 2.9.12 | PostgreSQL |
| bcrypt | 5.0.0 | Password hashing |
| plotly | 6.7.0 | Reports charts |
| pillow | 12.3.0 | Photo resizing (WEBP) and quotation photos |
| mistune | 3.3.4 | Guides (Markdown) |
| python-docx | 1.2.0 | Guides: Download as Word |
| python-pptx | 1.0.2 | Reports: Download slides |
| reportlab | 4.2.5 | Quotation PDF |
| tzdata | 2026.3 | Philippine time if the server has no time-zone data |
| Others | pinned | blinker 1.9.0, certifi 2026.7.22, chardet 5.2.0, charset-normalizer 3.4.9, click 8.5.1, idna 3.18, importlib_metadata 8.7.1, itsdangerous 2.2.0, Jinja2 3.1.6, lxml 6.2.1, MarkupSafe 3.0.3, narwhals 2.31.0, nest-asyncio 1.6.0, packaging 26.3, requests 2.32.5, retrying 1.4.2, setuptools 84.2.1, typing_extensions 4.16.0, urllib3 2.6.3, XlsxWriter 3.3.5, zipp 3.23.1 |

Fonts: Public Sans only (web variable font and fixed-weight TTFs for the PDF), all SIL Open Font License (licence
files in `assets/fonts/`).

## 10. Seed data

| File | Used by | Rule |
|---|---|---|
| `database/seed/brand_library.json` | `2026_11_28_brand_library` | Fills the Brand Library links only if empty |
| `database/seed/social_templates.json` | `2026_11_28_social_templates` | Inserts post templates; existing or deleted rows are never brought back |
| `public_site/guides/pages.json`, `content/*.md`, `images/` | `_admin_docs_seed` on start | Inserts guides missing from `admin_docs` only |
| `utils/site_content.py` `DEFAULTS` | Every read of Website Content | Fallback wording; quotation bank details are placeholders ("[Bank name]") typed over by Allura |

## 11. Memory limits

The code is sized for a 512 MB Render instance with **1 gunicorn worker and 8 threads** (`WEB_CONCURRENCY=1`).
Heavy libraries (python-pptx, python-docx, reportlab, Pillow) are imported only inside the function that needs
them; pandas is not used. Photos are WEBP (method 2); `utils.media.release_memory()` runs after big jobs; the
worker is replaced after about 2000 requests (`gunicorn.conf.py`). Measure with `docs/memory_baseline.md` before and
after a big change (`docs/code_optimization_report.md`).

## 12. Known limitations (Dec 17, 2026)

| Limitation | Effect | Status |
|---|---|---|
| A wrong address shows "Page not found" but answers **HTTP 200** (D16-10) | Search engines may keep dead addresses | Open, Low (Dash serves every address through one page) |
| GitHub's scheduled uptime check runs 1–4 times a day, not every 10 min (I-04) | An outage can go unnoticed for hours | Outside monitor proposed, pending Management |
| Content cache of 20 s per worker | A Website Content or News edit can take up to 20 s to show | By design |
| Website email depends on the SMTP settings and the Render plan | Without them, replies are saved with "NOT emailed" | Email on since Dec 16 (E-01 to E-05 received) |
| Quotation bank details and signatory names are not in the code | Placeholders print until typed in Quotation settings | By design (public repository) |
| Brand Bible v2.5 lists League Spartan for headings | Website, admin and quotation PDF use Public Sans only | Not adopted anywhere (Developer decision Dec 17, 2026: Public Sans everywhere, no League Spartan) |
| Older tables (`site_settings`, `about_sections`, `news_posts`) remain; `admin_users` is only a sign-in fallback | None | Kept for safety |
