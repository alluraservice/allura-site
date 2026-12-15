# Changelog: Dec 16 close-out, Part A (site features)

Source: the Dec 15 close-out brief (Parts A, B, C) and defects D15-01 to D15-03.
Everything was checked locally against a copy of the database (`allura_test`, local only) with a temporary local
test account. Test posts, inquiries and files were removed after testing; nothing was added to the live database.

**Page check (Dec 15):** every public page (14) and admin page (20) loaded at **1440 px** and **390 px**:
no sideways scrolling, no server errors, no script errors (one older console message on /admin/login is listed
under "Found, not changed").

## A1 · Site search

| Change | Status |
|---|---|
| Magnifying glass in the top bar (desktop: a small search box that drops down; phones: a search box at the top of the menu). Empty searches are not sent. | Done |
| `/search?q=…` results grouped into **Products**, **Services**, **Site pages** and **News**, with the words found highlighted. Every word must match. Hidden products and hidden / draft news never show. (`utils/site_search.py`, `pages/search.py`) | Done |
| No results: suggestions to browse all products or use Contact Us. | Done |
| Allura Bot "Find a product" answer now points to the search. Note: if this answer was edited in Admin › Website Content › Allura Bot, the edited wording is kept (it overrides the default). | Done |

## A2 · Products menu from the database

| Change | Status |
|---|---|
| **Products** in the top bar opens a menu of categories and their modalities, read from the database (refreshed every minute). Opens on hover and on click, closes with Esc or by clicking away, works with the keyboard (Tab / Enter). | Done |
| Phones: the menu button opens a panel where Products expands (tap) to the same list. | Done |

## A3 · News

| Change | Status |
|---|---|
| New table `news_articles` (title, category, cover photo, summary, text, publish date, status Draft / Published / Hidden, who saved it and when). | Done |
| **Admin › News** (sidebar, under Website): list with state (On the website, Scheduled, Draft, Hidden) and search; Add, Edit, Hide / Show, Delete (confirmation window); the text is written in the same word-processor editor as the Guides; cover photo upload. Missing fields are listed in a window. | Done |
| New account power **Can manage news** (Accounts › Add / Manage; only people who can grant access can change it; given once to everyone who can grant access). Checked on the server in every save. | Done |
| Public **/news** (filters by category) and **/news/&lt;slug&gt;** (one page per post). A post that doesn't exist or isn't published shows the 404 page. | Done |
| The **News** link in the top bar and footer appears only while at least one post is on the website. | Done |
| Home **Latest news** row, shown only when the newest post is within N months; N is set in Website Content › Settings ("Show Latest news on Home for (months)", 1–36, default 6). | Done |
| "Follow us for daily updates" band (Facebook / LinkedIn) on the News pages. | Done |

## A4 · Favicon, link previews, 404

| Change | Status |
|---|---|
| Favicon from the Allura heartbeat mark: `favicon.ico` (16/32/48) and PNGs 48 / 96 / 144 / 180 (Apple touch icon). | Done |
| Link previews: page description, Open Graph and Twitter tags with a 1200×630 preview image (`app.py` index_string). | Done |
| Branded 404 page (robot, search box, Home / Products / Contact buttons); admin addresses that don't exist get an admin-styled page with a link to the Dashboard. | Done |
| The old `/services/...` sub-page routes (empty pages) were removed; those addresses now show the 404 page. | Done |

## A5 · Product pages

| Change | Status |
|---|---|
| **Download datasheet** button on a product page when the item has a PDF. Admin › Items › Edit has a **Datasheet** card (PDF only, up to 10 MB; wrong files get a window). The item details page shows which file is attached. PDFs are stored in the database (`uploaded_files`) and served at `/files/<id>/<name>`, only while the item is on the website (signed-in admins can always open them). Unsaved uploads are cleared after a day. | Done |
| **Related products** (up to 4: same modality first, then same category; hidden items left out). | Done |
| League Spartan headlines | **Not done**: kept Public Sans as decided on Dec 15 (Brand Bible v2.3). Listed for Management. |
| Home redesign | Not changed, as asked. |

## A6 · Guides

| Change | Status |
|---|---|
| New User Manual **Chapter 13 · News, site search and product datasheets** (posting, hiding and deleting news; who can post; how search works; uploading a datasheet; related products). | Done |
| New **SOP-16 · Posting News on the Website** (approval before publishing, photo consent, taking a post down). | Done |
| Both are added to the Guides automatically on the next start (existing guides are never overwritten). Admin › News opens Chapter 13 from its "User guide" button. | Done |

## A7 · Defects D15-01 to D15-03

| ID | Change | Status |
|---|---|---|
| D15-01 | Contact bar stays on **one line at every width**: full address ≥ 1280 px, short address ≥ 1024 px, phone and email ≥ 768 px, phone only below. Height 27–28 px at all six widths. Evidence: `docs/evidence/dec16/D15-01_contact_bar_*px.png` and `D15-01_contact_bar_check.csv` (1440, 1280, 1024, 768, 390, 320). | Fixed |
| D15-02 | Every email action shows a **"Sending email…" window** with a spinner (the Send button is disabled meanwhile, so nothing is sent twice), then a **result window**: "Email sent", or "Saved, but NOT emailed" with the reason and **Try again**. Covers inquiry replies, account invites, password resets by an admin, and Forgot password (there the Send button itself shows the spinner, because the form is already in a pop-up). Every email the site tries to send (including the automatic inquiry acknowledgement and password-changed notices) is recorded in a new `email_log` table and listed under **Emails** in the inquiry and in Manage account. Try again on a reply sends the saved reply (no duplicate in the conversation); on an account it sends a new temporary password. Website email itself stays OFF (paid-hosting decision); nothing works around it. Evidence: `docs/evidence/dec16/D15-02_*.png`. | Fixed |
| D15-03 | Allura Bot robot redrawn whole (head, body with heartbeat screen, wheels); `allubot1.svg` / `allubot2.svg` replaced (approved Dec 15). The Home "Meet Allura Bot" picture is no longer cut off on phones. Evidence: `D15-03_robot_home_390px.png`, `_320px.png`. | Fixed |

## Database (automatic on the next start, `database/admin_schema.py`)

- New column `accounts.can_manage_news`; one-time update gives it to everyone who can grant access.
- New tables `news_articles`, `uploaded_files`, `email_log`; new column `items.datasheet_file_id`.
- Unlinked datasheet uploads older than a day are deleted on each start.
- An older, unused table `news_posts` (different columns) exists in the database; it is not used and was left alone.

No new Python packages. Heavy libraries are still imported only where needed (512 MB limit).

## Found, not changed (for later)

- `/admin/login`: the browser console reports "Dangerous link detected: javascript:void(0)" from the sign-in form's
  `action`. It is older than this work and sign-in works; left for a separate fix (one defect per change).
- The 404 page is shown with HTTP status 200 (Dash serves every address from one page), so search engines may still
  list wrong addresses. A real 404 status needs a server-side route check.
- Forgot password: when email fails, the message differs from the "Check your inbox" one, which hints that the address
  has an account. Older behaviour; worth deciding with the developer.
