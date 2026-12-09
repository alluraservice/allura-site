# Code Optimization Report: Allura website (Dec 7–11, 2026)

**Goal:** make the site fit comfortably in Render's 512 MB Starter plan (1 gunicorn worker, 8 threads), without
changing how anything looks or works for users.
**Branch:** `optimize-memory` (one commit per step, then one for the recommendations).
**Measurements:** `docs/memory_baseline.md`.

## 1. Result

Memory of the gunicorn worker (MB), measured the way Render runs the site, before and after. Each figure is the
average of two full runs, using the same browser script, the same data and the same actions.

| | Before | After |
|---|---|---|
| Right after startup | 125 | **62–80** |
| After opening every public and admin page (peak) | 156 | **94–98** |
| Uploading a 5 MB phone photo (peak) | 327 | **236–237** |
| Exporting inquiries to CSV (extra memory) | +0 to +9 (pandas already loaded) | **+0** (pandas no longer used) |
| **Highest point in a full session** | **329** | **238** |

- **Headroom:** with 512 MB available, the worker starts at about an eighth of the plan and stays under half of it in
  heavy use.
- **No long-term creep:** the worker is replaced by a fresh one after about 2,000 requests, so memory can't build up
  over days.
- **Installed software:** went from **82 packages (240 MB) to 33 packages (132 MB)**, so deploys are lighter and
  faster.
- **Variation:** single actions such as Download slides vary by about ±20 MB between runs. The startup, every-page and
  highest-point figures are the reliable comparison.

## 2. What was removed

**Software packages**
- **No longer installed (49 packages):**
  - 43 that nothing in the site imports or needs, mostly notebook and Jupyter tools: `ipython`, `jupyter_client`,
    `jupyter_core`, `nbconvert`, `nbformat`, `nbclient`, `pyzmq`, `tornado`, `traitlets`, `jedi`, `parso`,
    `prompt_toolkit`, `pexpect`, `appnope`, `matplotlib-inline`, `pandocfilters`, `yarg`, `docopt`, plus
    `SQLAlchemy`, `beautifulsoup4`, `bleach` and their dependencies;
  - `pandas` and what only it needed (`numpy`, `pytz`, `python-dateutil`, `six`), after the CSV export was rewritten
    (section 3).
- **Kept `mistune`:** the guide editor and "Download as Word" use it.
- **Kept `tzdata`:** a small safety net for the Philippine-time conversion on a server without time-zone data.
- **Pinned 7 packages that were installed but not listed,** so every deploy installs the same versions.
- **Checked:** every remaining package is either imported by the code or needed by one that is. A clean install in a
  fresh environment works, and the whole site runs from it.

**Code and files**
- **Files:**
  - `public_site/callbacks.py`: nothing imported it, and it imported functions that no longer exist.
  - `database/apply_data_update.py`: its SQL file was missing.
  - `generate_hash.py`: it held the old default password in plain text.
- **16 functions nothing called:**
  - 12 old database helpers, such as `get_all_inquiries`, `get_analytics_summary` and `insert_item`;
  - `modifyDB` and `getDataFromDB`, which used pandas;
  - `coming_soon` and `_get_path`;
  - plus 3 imports only they used.
- **17 CSS classes (about 35 rules) no page uses:** the old dashboard cards, the old inquiry panel, and a few others.
- **10 pictures in `assets/pictures` (about 1.5 MB) nothing shows:** including the 4 old dashboard-card backgrounds.
- **Kept on purpose:**
  - the 18 medical icons, which are choices in the Icons bank for future categories;
  - the Public Sans font licence;
  - `scripts/build_guides.py`, the tool for importing a new guide.

## 3. What was changed, and why

| Change | Why | What users notice |
|---|---|---|
| The inquiries CSV export is written with Python's built-in `csv` module; pandas is gone | pandas cost about 40 MB just to write one CSV | Nothing: the CSV is byte-for-byte the same (checked on all 28 inquiries and on an empty export) |
| The item editor shrinks a chosen photo straight away (max 1600 px WEBP) and keeps only that small version for the preview and Save | The original photo (up to 8 MB, about 11 MB as text) was kept in the page, shown in three previews, and sent back and forth on every keystroke in the item form, then processed again on Save. In the same test, the original code hadn't finished saving after 4 seconds | The preview shows exactly the photo that will be saved; typing in the form and saving are lighter |
| Large JPEGs are decoded at half, quarter or eighth size before shrinking, never below 1600 px | Decoding a 4000×3000 photo at full size needs about 36 MB; at half size about 9 MB | Nothing: the saved photo is still 1600 px |
| WEBP photos are encoded at effort 2 instead of 4 | Half the memory while encoding (17 vs 34 MB), practically the same file (986 vs 985 KB), and a little faster | Nothing |
| After processing a photo, and after building slides or a Word file, freed memory is handed back to the system (`malloc_trim`, Linux only) | On Linux, Python otherwise keeps freed memory reserved, so one big upload kept the worker high | Nothing |
| The inbox list query carries only the first 300 characters of each message, and no remarks | The list and Dashboard show only the first line; the full text is read when an inquiry is opened | Nothing: search still looks through the full text |
| Reports & Analytics reuses a period's figures for 60 seconds | Every Customize switch, Print and Download slides re-ran all report queries | A new inquiry appears in the report within a minute instead of instantly |
| `gunicorn.conf.py`: `max_requests = 2000`, `max_requests_jitter = 200` (still 1 worker) | A fresh worker every ~2,000 requests (about 50–150 page views) gives back any memory built up, so it can't creep for days | Very rarely, a request waits a few seconds while the new worker starts; nothing is lost |
| `gunicorn.conf.py`: each new worker is warmed up before it takes visitors | Dash finishes its set-up on the first request; with 8 threads, a burst of first requests could reach a half-ready app (seen once in testing: an Allura Bot update failed). This could also happen after any deploy or Render restart | Nothing, except that this error can no longer happen |
| `.python-version` pins Python 3.12 | The pinned packages need Python 3.10–3.12, while Render's default for new services is now 3.14, so a Render default change could have broken a deploy | Nothing |
| `Procfile` now shows the real start command (`cd public_site && gunicorn index:server`) | It said `gunicorn app:app`, which wouldn't start the site. Render uses its dashboard setting, so this only fixes misleading information | Nothing |

**Checked and found already fine (no change):**
- **Photos stored in the database** are served one at a time, with a one-year browser cache. They return "304 Not
  Modified" before touching the database when the browser already has them, and nothing loads all photos at once.
- **Queries already name their columns;** the only `SELECT i.*` reads a single inquiry for the reading pane.
- **Page stores (`dcc.Store`)** are all small. The largest is the guide editor's text, about 70 KB.
- **Slides, Word and CSV files** are built in memory once, sent, and not kept.

## 4. Testing

- **Memory:** two full runs before the work, two after step 4, and two on the final code (`docs/memory_baseline.md`).
- **Every page:** all 26 public and admin pages opened at desktop (1440 px) and phone (500 px) width, with no page
  errors, no failed requests and no sideways scrolling. The server logged no exceptions.
  - The only console message, "Callback failed: the server did not respond" on the Dashboard, appears when the test
    script leaves the page a split second after signing in.
  - The original code shows the identical message, and it doesn't appear when a user signs in and uses the page
    normally.
- **Heavy actions all work:** Download slides, Download as Word, Print report, photo upload, photo lists and CSV
  export.
- **Behaviour checks:**
  - **Photo:** the preview shows the processed WEBP photo, and saving an item with it works; test items were deleted
    afterwards.
  - **CSV:** identical to the pandas version.
  - **Report:** Customize and Download slides work.
  - **Worker restarts:** forced every ~300 requests, giving 5 restarts in one test, with 0 errors.
- **Environment:** Python 3.12, a fresh environment built from the final `requirements_v02.txt`, and a local copy of
  the database.
  - Measured on macOS; Render runs Linux, which counts memory a little differently.
  - Linux also hands freed memory back after uploads and downloads (`malloc_trim`), so Render's figures should be
    the same or lower.

## 5. Security and housekeeping found along the way

- **The old default password** (formerly in `generate_hash.py`) is still used by **one account in the local copy of
  the database** ("Lorenz Gerolaga", admin@…).
  - The site already has a safety net: at every start it checks all accounts, and anyone still on that password must
    choose a new one at their next sign-in. That account is flagged.
  - The same check runs on the live site.
  - **Action:** sign in to the live admin site with each admin account; if asked to set a new password, do so.
- **Git history:** the old password is still in the repository's Git history (the repository is public). The site
  itself also still contains it, as the value the safety net checks for. With every account forced to change it,
  the old password no longer opens anything.
- **Weekly database backup:** the workflow (`.github/workflows/database-backup.yml`) is ready, but it only runs once
  two secrets are added in GitHub (Settings › Secrets and variables › Actions):
  - `ALLURA_DATABASE_URL`: the External Database URL from Render;
  - `BACKUP_PASSPHRASE`: a long passphrase kept in Allura's password manager.
  - These must be entered by the account holder; nobody else should see them.
- **Check on Render after deploying:** the service's Metrics tab shows its memory. Expect roughly 60–150 MB in normal
  use.
- **Python version:** if `PYTHON_VERSION` is set in Render's environment settings, it overrides `.python-version`.
  Leave it unset, or set it to a 3.12 version.
