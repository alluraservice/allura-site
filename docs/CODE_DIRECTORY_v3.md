# Allura Website Code Directory (v3.0)

What each file in the code does · Version 3.0 · December 17, 2026 · replaces v2.0 (November 20, 2026)

| | |
|---|---|
| Repository | github.com/alluraservice/allura-site (branch main) |
| Language / framework | Python 3.12 · Dash 4.1 (Flask) · PostgreSQL |
| Prepared by | Lead Systems Developer |
| See also | `docs/TECHNICAL_REFERENCE.md` (architecture, schema, deploy, backup); User Manual ch. 11; SOP-10 (publishing a code change); SOP-11 (hosting and backups) |
| Owner | Technical Maintainer. Update when a file is added, renamed or removed, or a Render setting changes. Never write setting values (passwords, database URLs) here. |

**Since v2.0 (Nov 20):** sidebar admin navigation (D-21); Categories & Modalities and the Icons bank (D-20, C-09);
Guides in the admin site with editor, history and Word download (D-19, Dec 8 item 09); Social Media & Drive; News;
website Search; Page not found; Philippine time everywhere (D-15); email sending windows (D15-02); Reports
"Download slides"; quotations in Allura's own PDF format (Part E, Dec 17) with no DRAFT label; new-inquiry emails to
chosen admins (E-05); lockout 5 minutes (R4-05). Removed: `callbacks.py`, `database/apply_data_update.py`, the old
HTML quotation in `print_docs.py`, and the `QUOTATION_VALIDATED` setting.

## 1. Folder layout

| Folder | Contents |
|---|---|
| `public_site/` | The application: start-up, routing, shared page parts and every page |
| `public_site/pages/` | Public pages (Home, About Us, Contact Us, Products, Services, News, Search, Page not found, sign-in, reset password) |
| `public_site/pages/admin/` | Admin pages (Dashboard, Reports & Analytics, Inquiries, Items, Categories & Modalities, Icons bank, Website Content, Social Media & Drive, News, Guides, Accounts, My Account) |
| `public_site/guides/` | Seed copy of the SOPs and User Manual (`pages.json`, `content/*.md`, `images/`); the database (`admin_docs`) is the master copy |
| `database/` | Connection pool, all queries, automatic schema and one-time updates |
| `database/seed/` | One-time seed data (Brand Library links, social post templates); fills only empty settings |
| `utils/` | Sign-in security, email, uploaded files and photos, editable content, guides, icons, news, search, Philippine time, quotations, report slides |
| `assets/` | Stylesheets, scripts, fonts (with licences), icons, logos and pictures (served automatically) |
| `scripts/` | Database backup and restore test; guide build from a Drive export; flowchart drawing |
| `.github/workflows/` | Uptime check and weekly encrypted database backup |
| `docs/` | Brand rules, defect register, change logs, handoffs, evidence, this directory |

## 2. Application files (`public_site/`)

| File | What it does |
|---|---|
| `app.py` | Creates the Dash app and Flask server; assets folder `../assets` |
| `index.py` | Entry point (`index:server`): layout, page routing (`displaypage`), public vs admin navbar/footer, sign-in check for admin pages; calls `configure_auth` after all pages are imported |
| `commonmodules.py` | Public top bar, navbar (with Products menu, News, Search), footer, Login / Forgot password pop-up |
| `admin_commonmodules.py` | Admin sidebar from `ADMIN_NAV` (also feeds the Dashboard's Quick access cards), logout |
| `site_ui.py` / `admin_ui.py` | Shared page parts: page headers with breadcrumbs and "User guide" button, labelled buttons with icons, search boxes, delete and message windows, entity icons |
| `inquiry_forms.py` | Checks and saves inquiries from the three public forms (reference number, source channel), sends the confirmation and new-inquiry emails in a thread |
| `email_window.py` | "Sending email…" and result windows used wherever the site sends an email (D15-02) |
| `allubot.py` | Allura Bot chat: question tree, answers and links (wording editable in Website Content) |
| `print_docs.py` | Printable inquiry record (A4 letterhead). Quotations moved to `utils/quotation_pdf.py` (Dec 17) |
| `gunicorn.conf.py` | Web server settings (1 worker, 8 threads, worker replaced after ~2000 requests, warm-up); keep identical to the root copy |

## 3. Pages

| File | Page |
|---|---|
| `pages/home.py` | Home |
| `pages/about_us.py` | About Us |
| `pages/contact_us.py` | Contact Us (form, Head office and Main office, maps) |
| `pages/products/products.py` · `product_list.py` · `product_details.py` | Product categories; item lists (`/products/all?type=…&id=…`); item page (`/product-details?id=…`) with Contact Sales and Related products |
| `pages/services/services.py` | Services with Service Inquiry (`service_list.py`, `service_details.py` are empty; their addresses show Page not found) |
| `pages/news.py` | News list and one post (`/news`, `/news/<slug>`) |
| `pages/search.py` | Search results (`/search?q=…`) |
| `pages/not_found.py` | Page not found (public and admin versions) |
| `pages/sign_in.py` | Admin sign-in (`/admin/login`) |
| `pages/reset_password.py` | Set a new password from the emailed link |
| `pages/admin/dashboard.py` | Dashboard ("New today", counters, Quick access) |
| `pages/admin/analytics.py` | Reports & Analytics (registries `FIGURES` and `SECTIONS`, Customize report, Print report, Download slides) |
| `pages/admin/inquiries.py` | Inquiries: inbox, reader, status / assignee / internal note, replies with templates and attachments, Print / PDF (inquiry record; quotation form and saved quotations), CSV export, New inquiry |
| `pages/admin/quote_editor.py` | The quotation's Offer summary editor (item and cost lines, details, photos) used by Inquiries |
| `pages/admin/offer_editor.py` | The quotation's Offer details (D19-10): one card per component (Qty, Free item, Included, Offer overview beside Offer description), Paste rows, Copy from another quotation |
| `pages/admin/items/items.py` · `add_item.py` · `item_details.py` | Item list, add/edit item (photo, datasheet, duplicate-name check), delete with confirmation |
| `pages/admin/categories.py` | Categories & Modalities (create, edit, delete, icon picker) |
| `pages/admin/icons_bank.py` | Icons bank (built-in and uploaded SVG icons) |
| `pages/admin/website_content.py` | Website Content editor (read-only until Edit; tabs incl. Admin links and Quotation settings, each with its own permission) |
| `pages/admin/social_media.py` | Social Media & Drive (post templates, Brand Library with Edit links, Drive folders) |
| `pages/admin/news.py` | Admin › News (write, schedule, hide, delete posts) |
| `pages/admin/guides.py` | Guides: list, one page per guide, editor, history and restore, new SOP / manual chapter, Download as Word |
| `pages/admin/accounts.py` | Accounts: invite, manage, permissions (grant access, edit SOPs and manuals, edit Drive links, news, new-inquiry emails) |
| `pages/admin/my_account.py` | Own account and password change |

## 4. Database and utilities

| File | What it does |
|---|---|
| `database/dbconnect.py` | Pooled connections (`DATABASE_URL` on Render, local database otherwise), sessions in UTC |
| `database/db_handler.py` | Every query: items, categories, inquiries, messages, attachments, accounts, sign-in, content |
| `database/admin_schema.py` | Creates or updates tables at start-up; `ONE_TIME_UPDATES` (incl. guide refreshes that only replace untouched guides) |
| `utils/auth.py` | Signed sessions, admin access check on every admin callback, lockout (5 wrong passwords → 5 minutes), default-password check |
| `utils/security.py` | Password hashing (bcrypt) and reset tokens |
| `utils/mailer.py` | Inquiry confirmations, new-inquiry notices, replies, invitations and password emails (SMTP; `.eml` files when not set) |
| `utils/media.py` | Uploaded photos and files in the database; routes `/media/<id>`, `/files/…`, `/inquiry-files/…`, `/quotation-pdf/…` (signed-in only) |
| `utils/site_content.py` | Default wording, contact details and quotation template; reads edits saved in Website Content (cached 20 s) |
| `utils/admin_docs.py` | Guides in the database: read, save with history, outline, SOP links, editing permissions |
| `utils/guide_html.py` · `utils/guide_docx.py` | Guide editor conversion (Markdown ↔ HTML) and "Download as Word" |
| `utils/icons.py` | Icons bank: built-in and uploaded SVGs, SVG cleaning, `/icons/<id>.svg` |
| `utils/news.py` | News posts (published, scheduled, drafts) |
| `utils/site_search.py` | What the website search finds |
| `utils/ph_time.py` | Philippine time for everything people read (database stores UTC) |
| `utils/quotations.py` | Quotation numbers, lines, totals and VAT, template text, saving revisions, settings permission, signing; D19-10 rules: terms order and labels, **bold**, Offer details (Pos. numbers, description cells), default opening |
| `utils/quotation_pdf.py` | The quotation PDF (Sales Quotation template v2.5; reportlab, loaded only when needed): Detailed or Price summary, main photo, terms, signatories, then the Offer Overview and Offer Descriptions pages. Quotations are PDF only (the Word copy was removed, D19-11) |
| `utils/report_slides.py` | Reports "Download slides" (.pptx with native charts) |

## 5. Stylesheets, scripts and fonts (`assets/`)

| File | Covers |
|---|---|
| `css/00_base.css` | Fonts (Public Sans), colour and font tokens, global typography |
| `css/01_components.css` | Buttons with icons, forms, pop-ups, alerts, icon masks |
| `css/02_layouts.css` | Top bar, navbar, footer, page headers, admin sidebar |
| `css/03_cards.css` | Category, product, service and admin cards |
| `css/04_site.css` | Public page sections, inquiry confirmation and error windows |
| `css/05_admin.css` | Admin pages, sign-in page, guides, quotation editor, Brand Library |
| `css/06_report.css` · `08_print.css` | Reports and printed documents |
| `css/07_allubot.css` | Allura Bot chat window |
| `css/09_mobile.css` | Phone and tablet layouts |
| `css/10_motion.css` | Page-open and scroll animations |
| `js/site_helpers.js` | Menu, carousels, Allura Bot open/close, scroll animations, opening the Login pop-up |
| `js/admin_print.js` | Print windows: Reports "Print report" (one-page scaled copy) and printed documents |
| `js/list_filter.js` | Live search in admin lists |
| `js/auto_grow.js` | Reply box grows as you type |
| `js/guide_editor.js` | Guide word-processor editor (buttons, Undo/Redo) |
| `js/quote_editor.js` | Quotation lines: Enter moves to the next box and adds a line |
| `fonts/` | Public Sans web fonts (`OFL-PublicSans.txt`); `fonts/pdf/` fixed-weight Public Sans TTFs for the quotation PDF, Regular, SemiBold, Bold and Italic (Italic added for "Free Items:", D19-10; OFL licence file beside them) |

## 6. Scripts and workflows

| File | What it does |
|---|---|
| `scripts/backup_db.sh` | Backup of the Render database and a restore test into a local database (row counts compared) |
| `scripts/build_guides.py` | Brings a new guide in from a Google Drive export into `public_site/guides/` (never overwrites guides already in the database) |
| `scripts/flowchart_svg.py` | Draws SOP flowcharts from draw.io files as SVG |
| `tests/test_inquiry_counts.py` | Inquiries sidebar counts equal the lists they open (local test copy only) |
| `tests/test_quotations.py` | Quotation rules and PDF (D19-10): Pos. numbers with free items, description and bold rules, terms order and old labels, old quotations unchanged; no database needed |
| `.github/workflows/uptime-check.yml` | Checks Home, Contact Us and admin sign-in; opens a "Website down" issue on failure |
| `.github/workflows/database-backup.yml` | Weekly (Monday 02:00 Manila) encrypted database backup, kept 90 days |

## 7. Settings on Render (names and purpose only, never values)

| Setting | Purpose |
|---|---|
| `DATABASE_URL` | Connection to the Render PostgreSQL database |
| `DB_POOL_MAX` | Most database connections per worker |
| `SECRET_KEY` | Signs admin sessions (otherwise derived from `DATABASE_URL`) |
| `SESSION_COOKIE_SECURE` | Session cookie sent over HTTPS only |
| `RENDER` | Set by Render; tells the code it runs in production |
| `SITE_URL` | Address used in email links |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_FROM_NAME` | Website email |
| `INQUIRY_NOTIFY_TO` | Extra addresses for the new-inquiry notice (besides admins with "Gets new-inquiry emails") |
| `LEGACY_DEFAULT_PASSWORD` | The retired default password, so accounts still using it must change it |
| `WEB_CONCURRENCY`, `GUNICORN_THREADS`, `GUNICORN_MAX_REQUESTS`, `GUNICORN_MAX_REQUESTS_JITTER` | Web server workers, threads and worker replacement |
| ~~`QUOTATION_VALIDATED`~~ | **Removed Dec 17.** Quotations have no DRAFT label; the setting is no longer read and can be deleted on Render |

GitHub repository secrets (for the backup workflow): `ALLURA_DATABASE_URL`, `BACKUP_PASSPHRASE`.
