# Allura website: change requests as of Dec 8, instructions for Claude Code

## How to use this file

1. Unzip the package into your project root (inside `allura-site-main-editting`). You get this file as `CHANGES_DEC8.md` plus the screenshots in `docs/change_refs/`, one or more per item, already named by item number.
2. In a terminal, run `cd` into the project folder, then start `claude`.
3. Paste the **kickoff prompt**, then paste the phase prompts one at a time. Check the site in your browser and commit after each phase before moving on.

---

## Kickoff prompt (paste first)

```
Read CHANGES_DEC8.md in the project root. It lists 11 change requests for the Allura public
and admin sites (Dash app in public_site/, styles in assets/css/, database in database/).

Before changing anything:
1. Create a new git branch called "changes-dec8".
2. Open every screenshot in docs/change_refs/ (each item below names its files). They show
   the current problem, and some show the reference to copy.
3. Explore the codebase and, for each item in CHANGES_DEC8.md, list the files you expect to
   touch and anything that is unclear.
4. Don't write code yet. Show me the plan and wait for my OK.

Rules for the whole job:
- Follow the existing structure: page code in public_site/pages/, shared UI in site_ui.py and
  admin_ui.py, CSS split by area in assets/css/ (00_base ... 10_motion). Reuse existing CSS
  variables (colors, fonts) instead of hard-coding new ones.
- Database changes go in database/admin_schema.py the same way existing ones do
  (idempotent SQL / ONE_TIME_UPDATES), so the live database updates on deploy.
- Permission checks must be enforced in callbacks, not only hidden in the layout
  (same pattern as can_manage_accounts in pages/admin/accounts.py).
- Check desktop and mobile (09_mobile.css) for every visual change.
- After each phase, run the app locally, tell me what to click to check it, and commit
  with a clear message. Don't push until I say so.
```

---

## Phase 1: Product photos (items 01 and 02)

```
Do items 01 and 02 from CHANGES_DEC8.md.
```

**01 · Admin & Public: empty photo slot is a rectangle**
- Screenshot: `docs/change_refs/01_no_photo_slot.png` shows the item details page ("Hand and Air Sanitizer"). Where the photo should be there's a wide, short, empty white rectangle with a faint tiny box in the middle.
- Problem: when an item has no picture, the photo slot is a rectangle with a blank white area.
- Fix: make every item photo slot a **square** (catalog cards, product details, admin item list, admin item editor). When there's no photo, show the generic product icon (`/assets/icons/product_icon.svg`, the same one the database uses as the no-photo placeholder), centered and smaller than the slot, on a light brand-tinted background.

**02 · Admin & Public: off-white space around photos without transparent backgrounds**
- Screenshot: `docs/change_refs/02_offwhite_photo_and_shop_reference.png`. On the left is our "Cotton" catalog card: the photo has its own off-white background, so a visible box with edges shows inside the lighter card. On the right is the reference, an online-shop catalog grid where every photo fills a square tile edge to edge and no mismatched background shows.
- Problem: photos that don't have a transparent background show a visible off-white area around them.
- Fix: remove it. Follow the usual online-shop approach: square slots, a consistent background, the photo scaled with `object-fit: contain` and some padding so nothing gets cropped, and a background that blends with typical white product shots (pure white, or the same off-white as the photo). Pick whichever looks cleaner for both transparent PNGs and JPGs with a white background, and tell me what you chose and why.

---

## Phase 2: Public-site buttons, arrows, bullets (items 03, 04, 05)

```
Do items 03, 04 and 05 from CHANGES_DEC8.md. Look at their screenshots in docs/change_refs/ first.
```

**03 · Public: Clinic Equipment "View products" button doesn't line up**
- Screenshot: `docs/change_refs/03_view_products_buttons.png` shows the three product category cards (Imaging & Radiology, Clinical Equipment, Supplies). Clinical Equipment has a longer description, so its "view products ›" button sits lower than the other two. The arrow is a plain "›" text character.
- Problem: on the product category cards, the Clinic Equipment "View products" button sits at a different height from the other two.
- Fix: keep the buttons aligned along the bottom however long the description is (make the cards flex columns and push the button down with `margin-top: auto`).
- Replace the right-arrow character/icon with **our own arrow icon**: create a new SVG in `assets/icons/` that matches the style of the existing icons (stroke width, rounded ends). Use it on **every** button and link that currently has this kind of arrow across the site.

**04 · Public: check icons look unprofessional**
- Screenshot: `docs/change_refs/04_check_icons.png` shows the dark-green service cards on the Services page (Medical Equipment, Electrical, Power Supply Services). Each bullet point starts with a "✓" check mark.
- Problem: the check-mark icons in lists don't look professional.
- Fix: replace them with a simple custom bullet (for example a small dot or short dash) in the **same color as the text**. Apply this everywhere the check style is used (home "points", services "Checklist points", and any other list that uses it). Remove the old check styling from the CSS.

**05 · Public: the "Read our story" button looks out of place**
- Screenshot: `docs/change_refs/05_read_our_story_button.png`. The "Read our story" button (book icon) is a large white pill with a thick green outline and green text, which doesn't match the other buttons on the site.
- Fix: change it to a **solid green button without a border** (white text and icon), using the site's existing green and primary-button classes, and sized like the other main buttons.

---

## Phase 3: Allura Bot and dropdowns (items 06 and 07)

```
Do items 06 and 07 from CHANGES_DEC8.md.
```

**06 · Admin & Public: icons in the Allura Bot window are misaligned**
- Screenshot: `docs/change_refs/06_allubot_back_main_menu.png` shows the bottom of the Allura Bot window. The "← Back" and "⌂ Main menu" controls have icons that sit higher than their text instead of centered beside it. "Main menu" has a pill background while "Back" has none, so the two don't look like a matching pair.
- Fix: correct the positioning (alignment, spacing, vertical centering) of the icons in the Allura Bot window (`public_site/allubot.py`, `assets/css/07_allubot.css`, icons `allubot1.svg` / `allubot2.svg`). Center each icon vertically with its label, and give Back and Main menu the same button style. Check the "›" arrows on the question rows too. Check it on both the public site and the admin site, and on mobile.

**07 · Admin & Public: unstyled dropdowns**
- Screenshot: `docs/change_refs/07_unstyled_dropdown.png` shows the Role dropdown in the admin Manage-account modal. When opened, it shows the operating system's grey popup menu with a "✓" (System Administrator / Operations Director / Systems Consultant / Project Manager) instead of an Allura-styled list. These are `dbc.Select` (native `<select>`) controls, and their open menu can't be styled with CSS, so they need to become a styled dropdown component (e.g. `dcc.Dropdown` with Allura CSS) or a custom menu.
- Problem: some dropdowns use the device's default styling instead of Allura branding.
- Fix: find **every** dropdown (`dbc.Select`, `dcc.Dropdown`, native `<select>`, and any others) on both sites and give them consistent styling that matches Allura's brand: brand fonts, colors, border radius, a custom chevron icon, and hover, focus and disabled states. Put the shared style in `01_components.css`. Give me a list of every dropdown you changed.

---

## Phase 4: Inquiries page layout (item 08)

```
Do item 08 from CHANGES_DEC8.md. Keep every existing inquiries feature working.
```

**08 · Admin: the inquiries page is too cramped**
- Screenshots:
  - `docs/change_refs/08_inquiries_current.png`: the current page. The Mailbox rail, the Inbox list and the Summary / "Handle this inquiry" pane are squeezed side by side, so names, previews and tags get cut off.
  - `docs/change_refs/08_gmail_reference.png`: the reference. Top: Gmail's list view (folder rail on the left, full-width message list on the right). Bottom: the same column after opening one message, which now shows the whole message, with a back arrow and "1 of N" previous/next arrows at the top.
- Problem: the current 3-column layout (folders | list | reading pane, see `.inbox` in `05_admin.css`) is cramped, especially the mailbox, inbox and summary columns.
- Fix: switch to a **Gmail-style 2-column layout**:
  - Left: the folder rail (mailbox).
  - Right: the **list of inquiries**. Clicking an inquiry replaces the list in that same column with the **full inquiry**.
  - The open inquiry has a **Back** button to return to the list (keeping the same folder, filters, search and scroll position) and **Previous / Next** arrows to move through the inquiries in the current list.
- Keep everything that already works: folders and counts, search, filters, sort, bulk actions, star/read/archive, status/priority/assignee/labels, reply and templates, internal notes, activity thread, CSV export, Print/PDF, and the `/admin/inquiries?open=<id>` link from the dashboard.

---

## Phase 5: Editable SOPs and manuals, plus a new access permission (item 09)

```
Do item 09 from CHANGES_DEC8.md. Start by showing me where the SOPs, user manuals and Google
Drive file links currently live in the admin site, and propose the data model before coding.
```

**09 · Admin: SOPs, user manuals, etc. can't be edited**
- Screenshot: `docs/change_refs/09_manage_account_modal.png` shows the current Manage-account modal. Under **ACCOUNT POWERS** there are two toggles, "Can manage accounts" and "Can grant access". The new permission goes here as a third toggle in the same style (and in the Add-account form).
- Goal: Allura's admins can update these themselves in the future, but **only accounts with a specific permission** can edit them.
- Add a new account permission, for example `can_edit_admin_content`:
  - Database: new column on `accounts` via `admin_schema.py`, defaulting to FALSE. Give it to accounts that already have `can_grant_access` so someone has it from day one.
  - **Accounts page:** add a toggle for it in both the **Add account** form and the **Manage account** modal, next to "Can manage accounts" and "Can grant access", with a short description (e.g. "Edit SOPs, manuals and document links on the admin site"). Only someone who can grant access can turn it on or off, the same rule as the other two.
- Make the following editable for accounts with that permission (store content in the database the same way `site_content` / `site_content_history` work, with history so edits can be undone):
  - SOPs
  - User manuals
  - Google Drive file links shown on the admin site
  - Any other admin help/reference text you find. List them for me first.
- Everyone else sees these as read-only.
- **On-page note:** on each editable page or section, show a small, clear note to users who have edit access saying that this content can be edited, with an Edit button. Read-only users can get a note saying who to ask if something needs changing.
- Enforce the permission in the save callbacks, not just by hiding buttons.

---

## Phase 6: Reports & Analytics (item 10)

```
Do item 10 from CHANGES_DEC8.md. Propose the approach for the slides export first.
```

**10 · Admin: Reports & Analytics is too limited**
- Screenshot: `docs/change_refs/10_reports_current.png` shows the current page. The header has a Period dropdown, "Print report" and "User guide". Below it is the one-page "Inquiry & Operations Report": six KPI tiles (Inquiries received, Open right now, Resolution rate, Median first reply, Avg. time to resolve, Unassigned & open), Key findings bullets, an Inquiry volume line chart and a Status breakdown donut. Each of these blocks should become a section the user can switch on or off.
- Today it can only print (`pages/admin/analytics.py`, `06_report.css`, `08_print.css`, `assets/js/admin_print.js`).
- Add:
  1. **Customize the report:** controls to add or remove sections, charts and figures before viewing, printing or exporting. Remember the last choice per user if that's simple.
  2. **Presentation slides export:** generate slides from the selected report sections. Preferred: download a **.pptx** (e.g. with `python-pptx`, added to `requirements_v02.txt`) using Allura's colors, fonts and logo: a title slide, then one slide per selected section or chart. Charts can be rendered as images (e.g. Plotly with `kaleido`). If that's too heavy for the Render deployment, suggest a lighter option and ask me.
- Note: there's a "Reports Questionnaire" going to Allura staff. Build this so new sections and metrics are easy to add later; don't add new metrics yet.

---

## Item 11: Google Drive folder (not a code change)

**11 · Drive: organize the "Allura Website Files" folder**
- The Drive folder is mainly document storage for things shown on the admin site, and secondarily for miscellaneous files that aren't on the admin site.
- Fix: make it simpler and easier to navigate.

Claude Code can't reach Google Drive from your project, so give it this prompt to plan it, then rearrange the folder yourself in Drive:

```
List every Google Drive link or folder ID used in the code. Then propose a simple, tidy folder
structure for the "Allura Website Files" Drive folder: one area for files the admin site uses
and one for other reference files, with clear numbered names. Tell me which links in the code
would need updating if files move. Write the proposal to docs/drive_structure.md.
```

---

## Wrap-up prompt (after all phases)

```
Review all changes on the changes-dec8 branch against CHANGES_DEC8.md. For each item, say
whether it's done, what to check in the browser, and anything left open. Run the app locally
once more and make sure no page errors. Then write a short changelog to docs/CHANGELOG_DEC8.md
and commit it.
```

When you're happy with the result: `git push -u origin changes-dec8`, then open a pull request (or ask Claude Code to do it).
