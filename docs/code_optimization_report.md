# Code Optimization Report: Allura website (Dec 7–11, 2026)

**Goal:** make the site fit comfortably in Render's 512 MB Starter plan (1 gunicorn worker, 8 threads), without
changing how anything looks or works for users.
**Branch:** `optimize-memory` (5 commits, one per step). Measurements: `docs/memory_baseline.md`.

## 1. Result in one table

Memory of the gunicorn worker (MB), measured the way Render runs the site, before and after. Average of two full runs
each; peak is the highest sample.

| Moment | Before | After | Change |
|---|---|---|---|
| Right after startup | 125 | **62** | −50% |
| After opening every public and admin page (peak) | 156 | **94** | −40% |
| Downloading slides / Word / printing the report (peak) | 174–186 | **110** | −40% |
| Uploading a 5 MB phone photo (peak) | 327 | **236** | −28% |
| Highest point in a full session | 329 | **276** | −16% |

With 512 MB available, the worker now starts at about an eighth of the plan and stays well under half of it in
heavy use. On top of that, the worker is now replaced by a fresh one after about 2,000 requests, so memory can't
creep up over days.

The installed software went from **82 packages (240 MB) to 38 packages (196 MB)**, so deploys install less.

## 2. What was removed

**Software packages (step 2)**
- 43 packages that nothing in the site imports or needs, mostly notebook and Jupyter tools: `ipython`,
  `jupyter_client`, `jupyter_core`, `nbconvert`, `nbformat`, `nbclient`, `pyzmq`, `tornado`, `traitlets`, `jedi`,
  `parso`, `prompt_toolkit`, `pexpect`, `appnope`, `matplotlib-inline`, `pandocfilters`, `yarg`, `docopt`.
- Also removed: `SQLAlchemy`, `beautifulsoup4`, `bleach` and their own dependencies.
- **Kept `mistune`:** it was on the list of suspects, but since Dec 8 the guide editor and "Download as Word" use it.
- **Pinned 7 packages that were installed but not listed** (`blinker`, `click`, `itsdangerous`, `narwhals`,
  `nest-asyncio`, `retrying`, `setuptools`), so every deploy installs exactly the same versions.
- **Checked:** every remaining package is either imported by the code or needed by one that is. A clean install in a
  fresh environment works, and the site runs from it.

**Code and files (step 4, approved list)**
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

## 3. What was changed, and why (step 3)

| Change | Why | What users notice |
|---|---|---|
| pandas is loaded only when someone exports inquiries to CSV (and the inquiry print uses the standard clock instead of pandas) | pandas costs about 40 MB and was loaded at startup only because two files imported it at the top | Nothing; the CSV is the same |
| The item editor shrinks a chosen photo straight away (max 1600 px WEBP) and keeps only that small version for the preview and Save | The original photo (up to 8 MB, about 11 MB as text) was kept in the page, shown in three previews, and sent back and forth on every keystroke in the item form, then processed again on Save | The preview now shows exactly the photo that will be saved; typing in the form is lighter |
| Large JPEGs are decoded at half, quarter or eighth size before shrinking, never below 1600 px | Decoding a 4000×3000 photo at full size needs about 36 MB; at half size about 9 MB | Nothing; the saved photo is still 1600 px |
| After processing a photo, and after building slides or a Word file, freed memory is handed back to the system (`malloc_trim`, Linux only) | On Linux, Python otherwise keeps freed memory reserved, so one big upload kept the worker high | Nothing |
| The inbox list query carries only the first 300 characters of each message, and no remarks | The list and Dashboard show only the first line; the full text is read when an inquiry is opened | Nothing; search still looks through the full text |
| Reports & Analytics reuses a period's figures for 60 seconds | Every Customize switch, Print and Download slides re-ran all report queries | A new inquiry appears in the report within a minute instead of instantly |
| `gunicorn.conf.py`: `max_requests = 2000`, `max_requests_jitter = 200` (worker stays at 1) | A fresh worker every ~2,000 requests (about 50–150 page views) gives back any memory built up, so it can't creep for days | Very rarely, a request waits a few seconds while the new worker starts; nothing is lost |
| `gunicorn.conf.py`: each new worker is warmed up before it takes visitors | Dash finishes its set-up on the first request; with 8 threads, a burst of first requests could hit a half-ready app (seen once in testing: an Allura Bot update failed). This could also happen after any deploy or Render restart | Nothing, except that error can no longer happen |

**Checked and found already fine (no change):**
- **Photos stored in the database** are served one at a time, with a one-year browser cache. They return "304 Not
  Modified" before touching the database when the browser already has them, and nothing loads all photos at once.
- **Queries already name their columns;** the only `SELECT i.*` reads a single inquiry for the reading pane.
- **Page stores (`dcc.Store`)** are all small. The largest is the guide editor's text, about 70 KB.
- **Slides, Word and CSV files** are built in memory once, sent, and not kept.

## 4. Testing (step 5)

- **Memory:** two full runs before and two after, same method (`docs/memory_baseline.md`).
- **Every page:** all 26 public and admin pages opened at desktop (1440 px) and phone (500 px) width, with no page
  errors, no failed requests and no sideways scrolling. The server logged no exceptions.
  - The only console message, "Callback failed: the server did not respond" on the Dashboard, appears when a test
    script leaves the page a split second after signing in.
  - It shows up identically on the original code, and doesn't appear when a user signs in and uses the page normally.
- **Heavy actions all work:** Download slides, Download as Word, Print report, photo upload, photo lists and CSV
  export.
- **Behaviour checks:**
  - **Photo:** the preview shows the processed WEBP photo, and saving an item with it works; the test item was
    deleted afterwards.
  - **CSV:** the export has the same columns and rows.
  - **Report:** Customize and Download slides work.
  - **Worker restarts:** forced every ~300 requests, giving 5 restarts in one test, with 0 errors.
- **Environment:** Python 3.12 (see 5.1), a fresh environment built from the cleaned `requirements_v02.txt`, and a
  local copy of the database.

## 5. Recommended, not done

1. **Pin the Python version on Render.**
   - The pinned packages need Python 3.10–3.12 (`pillow` 12 needs 3.10+; `numpy` 2.0 has no build for 3.13).
   - Add `PYTHON_VERSION=3.12.x` in Render's environment settings (or a `.python-version` file), so a Render default
     change can't break a deploy.
   - I didn't add it because it changes how Render builds the site; please confirm the version Render currently uses.
2. **Confirm Render's build and start commands** in the dashboard.
   - Expected: build `pip install -r requirements_v02.txt`, start `cd public_site && gunicorn index:server`.
   - The `Procfile` in the repository says `gunicorn app:app`, which would not start the site. Render ignores
     Procfiles, so it does no harm, but it misleads anyone reading it. Fix or delete it once the dashboard
     setting is confirmed.
3. **Drop pandas completely.** Write the CSV with Python's built-in `csv` module instead.
   - That removes pandas, numpy, pytz, tzdata, python-dateutil and six: about 40 MB less when exporting, and a faster
     build.
   - Not done because some number columns would print differently in the CSV (`4` instead of `4.0` where a column
     has blanks). Needs your OK.
4. **Lighter photo encoding.** Encoding WEBP at "effort 0" instead of 4 would use about 20 MB less during an upload.
   - Not done because the saved files come out slightly different (about 2% larger).
5. **The old default password** is still in the Git history of `generate_hash.py` (and the repository is public).
   - Make sure that password isn't used by any account or service; that's the real fix.
   - Removing it from history means rewriting the repository history, which needs everyone to re-clone. That's a
     separate decision.
6. **Check on Render after deploying:** the service's Metrics tab shows its memory. Expect roughly 60–120 MB in
   normal use. Linux may report a little differently from this Mac measurement.
7. **Already on the earlier to-do list:** activate the weekly database backup, and restore the missing
   `database/migrations` folder or stop mentioning it.
