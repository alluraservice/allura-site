# Allura website: work summary, Dec 15–17, 2026 (handoff)

Prepared Dec 17, 2026 by Claude Code for Lorenz Gerolaga (Lead Systems Developer), to hand over to Claude Cowork.
Live site: https://alluraenterpriseph.com · Code: GitHub `alluraservice/allura-site` (public repository) ·
Hosting: Render (redeploys after a push to `main`) · Stack: Python Dash / Flask, PostgreSQL.

**State right now (updated Dec 17, after the news changes):** `main` = `ec7a640` = `optimize-memory`, deployed and
live (Render deploys about 60–80 s after a push). Nothing is waiting to be pushed except any later edit of this file.

---

## 1. Ground rules in force (from the developer's briefs and CLAUDE.md)

- No secrets in files or commits; settings come only from environment variables on Render.
- No test data left on the live database. Data-changing tests run on a **local test copy** of the database.
- Every test and every evidence file is labelled **"live production"** or **"test copy"**.
- Show a summary and wait for the developer's go-ahead before **each** push to `main`; afterwards confirm the push
  and the Render deploy succeeded.
- One defect per change; commit messages `Fix <ID>: …` / `Change <ID>: …`.
- The repository is public: **no bank details, account numbers or staff names** in code, seed files or commits
  (the developer types them in the admin page after deploy).
- Website email: CLAUDE.md says it is OFF (Render free plan). The developer has since said the site is **on a paid
  plan** and that all 5 test emails **arrived**: recorded as the developer's report; screenshots still needed.
- Don't change wording about principals/manufacturers or anything pending a Management decision; list it instead.
- Name the chat helper "Allura Bot"; Head office = BGC, Taguig; Main office = Legazpi City.
- Keep memory low (512 MB Render plan): heavy libraries imported only inside the function that needs them.

---

## 2. What was done

### Dec 15 – Part A: site features (pushed, live)
Site search (`/search`), Products menu from the database, News (Admin › News editor, public `/news`, Latest news on
Home, new power "Can manage news"), heartbeat favicon + link previews + branded 404 page, product datasheet download
and related products, User Manual Chapter 13 and SOP-16. Defects D15-01 (contact bar on one line), D15-02 ("Sending
email…" window, result window with Try again, `email_log` history), D15-03 (Allura Bot robot no longer cut off).
Details: `docs/CHANGELOG_DEC16.md`.

### Dec 16 – Part B: evidence and the fixes it found (pushed `56be9dc`, live)
- **UAT Round 3:** 73 cases; 65 automated: all passed (Critical 4/4); 8 manual cases still to run with an Allura tester.
- **Security checks:** 12/12 pass (after fixing D16-04: accounts on the old default password can open only My Account
  until they change it; the old default is refused).
- **Fixes:** D16-01 (backup restore stops on errors, compares all 23 tables), D16-02 (weekly backup uses the
  PostgreSQL 18 client), D16-03 (ignore dump files), D16-05 (deleting an item removes its datasheet), D16-06 (User
  guide button on Icons bank), D16-07 (email to Allura when a new inquiry arrives), D16-08 (email window shows time
  and reference), D16-09 (browser security headers), D16-13 (product photos 20.5 MB → 5.3 MB), D15-05 (sign-in form
  console warning), B4 (tighter uptime check that opens a "Website down" issue).
- **Evidence:** `docs/evidence/dec16/` (README with the acceptance table, `uat_round3_results.csv`,
  `security_checks.csv`, `idle_wake_test.csv`, `uptime_history.csv`, `incident_log.md`, `performance.csv`,
  `backup_restore_test.md`, `email_tests.csv`) and `docs/defect_register.md`.

### Dec 17 – Part D: Round 4 UAT fixes (pushed `f9fd808`…`705a375`, live)

| ID | Fix |
|---|---|
| R4-01, R4-17 | **SOP-03 v2.0:** seven parts, A–G, from New to closed, with every button named as on screen. **User Manual chapters 2, 4, 6, 12:** rewritten, 8 screenshots retaken, new section 4.6 "New inquiry". A one-time database update loads the new texts on live, but only for guides staff haven't edited; the old text is kept in each guide's History. |
| R4-02 | Update Password tested on live by the developer: works. |
| R4-03 | Open product pages re-read items when the tab is shown again, on Back, or on a same-page link; Products menu refreshed after category saves. (No caching was found; open pages simply never re-read the database.) |
| R4-04 | Optional "Job title" (Invite, Manage, My Account; shown with the name; gives no access). |
| R4-05 | Sign-in pause after 5 wrong passwords is 1 minute (was 15), clearer message; SOP-01, Manual 12, security check S-02 updated. |
| R4-06 | Reply box larger and grows as you type. |
| R4-07 | Status colour changes at once in the browser (not reproduced before the fix; likely a slow server answer). |
| R4-08 | "New inquiry" for Phone / Email / Walk-in, with ALR number, assignee and own channel folders. |
| R4-09 | "Attach files" on replies (PDF, pictures, DOCX, XLSX; 10 MB total; contents checked); files stored with the reply (`inquiry_attachments` table), staff-only download. |
| R4-13–R4-15 | **Quotation lines are plain boxes:** Enter goes to the next box, and Enter in the last box adds a line. Backspace deletes one character. Qty and Unit price take numbers only, with a message under the box, and printing is blocked until fixed (nothing dropped). Qty has a unit (lot / unit / pc…). Code: `public_site/pages/admin/quote_editor.py`, `assets/js/quote_editor.js`. |
| R4-16 | All products grouped by category with counts, in the Products menu order. |

- All of the above was tested on the **test copy** (evidence: `docs/evidence/dec16/r4_retest.csv`,
  `docs/evidence/dec16/r4/test_copy_*.png`); all 13 admin pages and the main public pages load with no errors.
- **Live production retest so far (signed out, read-only):** R4-16 Pass (Diagnostic Imaging 23, Clinical Equipment 7,
  Supplies 6 = 36); R4-09 signed-out file link refused (404) Pass; R4-03 and R4-13 code confirmed deployed (full
  test needs a sign-in). Rows are in `r4_retest.csv` (local commit `7624868`, not pushed).
- Register: R4-01 to R4-18 added to `docs/defect_register.md`.

---

### Dec 17 – News additions (developer's requests; pushed `2ffa469`, `ec7a640`, live)
- **First News post:** "Follow Allura Enterprise on Facebook and LinkedIn" (Announcement). It covers the purpose of
  each official page, taken from the Social Media Plan guide: Facebook as the regional hub for installations, news,
  events and job openings; LinkedIn as the company profile for milestones, partnerships, technical updates and
  careers. It also says these are the only official pages and that quotations go through Contact Us.
  - Added by a one-time database update (`2026_12_17_news_social_media`) as a **Draft**, following SOP-16. A deleted
    post doesn't come back.
  - The developer has since **published** it on live: it's at `/news/allura-on-facebook-and-linkedin`, and the News
    link is in the top bar.
- **"Show on Home page" switch** per post (Admin › News › Edit, under Status; column `news_articles.show_on_home`,
  off by default; an "On Home page" tag in the Admin › News list).
  - Home "Latest news" shows only published posts with the switch on (up to 3), still within the "news_recent_months"
    setting. The News page lists every published post, whatever the switch says.
  - Home cards share the whole row: one post is one wide card (picture left, text right; stacked on phones); two or
    three posts split the row.
  - Live check (signed out): the Home strip is gone, since the post's switch is off; the post is still on `/news`
    and its page opens.
  - Not yet in the guides: User Manual Chapter 13 doesn't mention the switch (add a line in the next guide update;
    guides are changed through a one-time update, see section 4).

## 3. What is still open

### Part D – finish
- **Signed-in live retests** of R4-01/17, R4-03, R4-04, R4-05, R4-06, R4-07, R4-08, R4-13–R4-15. **Waiting on the developer's
  answer**, proposed as: the developer invites a temporary account, Claude runs the checks, and the developer deletes
  the account. Keep live clean while testing:
  - **R4-08:** test the "missing fields" window only; never save (inquiries can't be deleted).
  - **R4-09:** attach a file, then remove it with ×, without sending.
  - **R4-13–15:** never complete a print (a print writes a line in the inquiry's history).
  - **R4-07:** don't change a real inquiry's status.
  - **R4-03:** one-character item edit, then undo it.
- **R4-18:** the temporary password from an invite was refused on live during the B3 test. Cause not confirmed: most
  likely the password from an earlier invite whose account was deleted, followed by the 5-attempt pause. Retest
  with one fresh invite.

### Part E – Allura quotation format (R4-10, R4-11, R4-12): not started
Brief: rebuild Admin › Inquiries › Print / PDF on Allura's own format (sample RFQ 2026-070), Brand Bible v2.4.
- **Layout:** logo; League Spartan headings, Public Sans body; Allura Green #006400.
- **Header on every page:** "Sales Quotation" and "Quotation No.".
- **Body:** Date; recipient; "Dear …," and an editable opening paragraph; OFFER SUMMARY table (Item | Description |
  Qty | Unit Price | Total Price, with title, model/serial line, optional bullet lists, an optional photo per line,
  cost lines without an item number, and a grand total in Php); Terms and Conditions (8 editable defaults); Bank
  Details; closing paragraph; three signatories (name and designation, no signature images).
- **Footer on every page:** offices, contacts, "Page X of Y".
- **Settings:** defaults stored in the database and edited in Admin › Website › Quotation settings.
- **Quotation No.:** typed by staff (e.g. "2026-026 rev.01"), separate from the ALR ref.; every revision saved with
  its date.
- **DRAFT:** label and watermark kept until DR-06, removed by one setting.
- **Printing:** clean on A4, no cut-off rows.
- **Also:** "Attach this quotation" on replies (rest of R4-09).

Decisions already made:
- Generate the PDF on the server with **reportlab** (new pinned dependency, imported lazily) to get a real header
  and footer on every page and "Page X of Y".
- Reuse the new line editor and extend it.
- League Spartan is used **only on the quotation**, because CLAUDE.md says it was retired in Brand Bible v2.3 and
  the brief says v2.4 brings it back for headings. Flag this conflict to Management.

To do with it: redraw the SOP-03 flowchart picture. It still shows the old flow, with no phone/email/walk-in step.

### Part B – finish (evidence, live production)

| Part | What is left |
|---|---|
| B1 | `uat_consolidated.csv` for rounds 1–4 (columns: round, environment, case, severity, result, help needed, evidence), with percentages and the open Critical/High count. **Needs the developer's export of `docs/evidence/dec16/uat_round4.csv`.** |
| B2 | Register complete: no "maintenance" or "no deadline" entries. R4-10–12 and R4-18 have proposed Dec 19 deadlines to confirm. |
| B3 | D16-04 live retest with screenshots. Skipped on Dec 17 when the temporary password failed (R4-18); redo with the temporary account. Earlier B3 screenshots in the scratchpad show a temporary password and a personal email: **never commit those**. |
| B4 | GitHub Actions export, update `incident_log.md`, tighten the uptime check for the paid plan, 3 idle-wake tests of 15+ min each. |
| B5 | Write `email_tests.md` for the 5 emails (the developer reports all 5 arrived). **Ask the developer for screenshots.** |
| B6 | Exact steps to add the two GitHub secrets (`ALLURA_DATABASE_URL`, `BACKUP_PASSPHRASE`); after the developer adds them, run the backup workflow once and record the run. |
| B7 | Performance in Chromium, WebKit and **Firefox**, desktop and phone: Home, Products, a product page, Contact Us, admin dashboard. |
| B8 | Design reconciliation of the Nov 13 recommendations 1–9: "before" screenshots from the Nov 13 commit run locally, "after" from live; save to `docs/evidence/dec16/design/` and write `design_reconciliation.md`. |
| B9 | README readiness table. |

**Order the developer asked for:** B3 first, then Part D, then Part E, then the rest of Part B. Stop after each part
for review.

### Actions for the developer / Allura
1. Answer the temporary-account question for the signed-in live retests (and B3).
2. Delete the "Sample" account on live; then check the live site is back to 4 accounts.
3. Export `uat_round4.csv`; send screenshots of the 5 test emails.
4. Add the two GitHub backup secrets (D16-12).
5. Rotate the Render database password (it was shared in a chat during Dec 16 testing).
6. Decide on an outside uptime monitor (D16-11).
7. After Part E deploys: type the bank details, signatories and quotation defaults in Admin › Website › Quotation settings.

---

## 4. Notes for whoever continues

- **Local test setup (developer's Mac):**
  - The test copy is the database `allura_test` on local PostgreSQL 18. It has a local-only test admin account.
  - The app runs on port 8060 with Dash 4.1.0 / dbc 2.0.4, matching live, in a separate venv.
  - Never touch the developer's own `allura_db` or their server on port 8050.
- **Dash gotchas met this round:**
  - `dcc.Input` and `dbc.Textarea` reject unknown keywords such as `aria-label` or `data-*`; the error empties the
    page. Use a hidden `<label htmlFor=…>` instead.
  - In Dash 4, a `dcc.Input`'s `className` goes on a wrapper, not on the `<input>`.
  - A key listener inside a modal needs the capture phase.
- **Guides:** the database (`admin_docs`) is the master copy. Changing `public_site/guides/content/*.md` does nothing
  on live by itself. Use a one-time update like `2026_12_17_guides_round4` in `database/admin_schema.py`: it
  replaces a guide only if its text still matches a shipped version, and saves the old text to History first.
- **Adding content on live:** Claude has no live sign-in. Content such as the news post goes in through a one-time
  update in `database/admin_schema.py` (applied once on the next start; insert with `ON CONFLICT DO NOTHING`, as a
  Draft where an SOP asks for approval). Test it on the test copy first; the developer may want to run it locally.
- **Small issue found, not fixed:** the "Quotation to follow" reply template puts the customer's message into the
  sentence ("interest in Our CT scanner UPS is beeping…"). It was already there before Round 4; suggest logging it as
  a Low defect.
