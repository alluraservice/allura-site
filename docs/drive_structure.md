# Google Drive: "Allura Website Files" folder structure (Dec 8, item 11)

The Drive folder is mainly **document storage for things the admin site links to**, and secondly a place for
**reference files that aren't on the admin site**. This proposal splits it into those two areas with clear,
numbered names, so staff can tell at a glance which folders the website depends on.

Since Dec 8 (item 09) the SOPs and the User Manual are edited **in the admin site** (Admin › Guides). The Drive copies
are back-ups only (Guides › any guide › **Download as Word**).

## Good news first: moving files doesn't break links

Every link the admin site uses points at a Drive **file or folder ID**
(`drive.google.com/drive/folders/<id>`, `docs.google.com/presentation/d/<id>/edit`, `drive.google.com/file/d/<id>/view`).
The ID stays the same when a file or folder is **moved or renamed** inside Drive. So the folders can be rearranged
freely. A link only breaks if a file is **deleted and replaced** (for example re-uploaded, or "Make a copy" used
in place of the original). For those, see "Which links to update" below.

Keep sharing in mind: a file moved into a folder keeps its own sharing, but files added later take the folder's
sharing. Staff need at least view access to everything in area A.

## Proposed structure

```
Allura Website Files/
│
├── 00 Start Here (read me)                        Google Doc: what is where (update it after the move)
│
├── A · USED BY THE ADMIN SITE   (linked from buttons in the admin site; don't delete or replace files)
│   ├── 01 Guides (Word copies)                     back-up copies of the SOPs and User Manual
│   │     └── Old Google Docs versions              the v0.2 drafts, kept for reference only
│   ├── 02 Social Media
│   │     ├── Post templates (Google Slides)        the 9 templates behind "Create post"
│   │     ├── Launch posts and captions             caption sheet, profile texts, Social Media Plan
│   │     └── Mockups
│   └── 03 Brand Library
│         ├── Brand Bible                           Brand Bible (Slides) + quick reference (Sheets)
│         ├── Logos
│         ├── Icons and fonts
│         ├── Document templates                    letterhead, quotation, datasheet, service report
│         ├── Presentations and print               presentation, business card, roll-up banner
│         └── Email                                 reply templates, signature
│
├── B · REFERENCE (not linked from the admin site)
│   ├── 04 Website Photos and Product Data          Master Database, photo folders by department
│   ├── 05 Website Team                             Org Structure, org chart, Access Register (Management only)
│   └── 06 Technical Reference (for IT)             Code Directory; the code itself is in GitHub
│
└── 99 Archive                                      superseded files, old drafts; nothing here is linked
```

Why this shape:
- **Two areas, A and B**, say whether the website depends on a file. Area A has a simple rule: don't delete or
  replace files there, only edit them or add new ones.
- Brand Library sub-folders use **the same names as the sections** on Admin › Social Media & Drive › Brand Library,
  so the Drive folder and the admin page match.
- **05 Website Team** takes in the access register that SOP-14 and User Manual ch. 10 call "08 Org Structure".
- **99 Archive** keeps old versions out of the way without deleting them.

## Every Drive link the site uses, and where it is kept

Nothing is hard-coded in the page code. The links live in the database and are edited in the admin site. The
`database/seed/*.json` files only fill an empty database once, on first setup.

| What | How many | Where it is shown | Where it is edited | Kept in |
|---|---|---|---|---|
| Folder links: 01 SOPs and User Manuals, 02 Social Media, 03 Brand Library, Allura Website Files (main) | 4 (main folder link still empty) | Guides ("Open Drive folder"), Social Media & Drive › Drive folders, Brand Library button | Website Content › **Admin links** › Google Drive folders | `site_content` row `admin_links` (`drive_*_url`) |
| Social media files (folder, caption sheet, plan, profile texts, covers, launch posts, mockups PDF) | 11 | Social Media & Drive › Drive folders › Other files | Website Content › **Admin links** › Social media files | `admin_links.social_files`; first filled by `admin_schema.py` (2026_11_27_guides_drive_links) |
| Brand Library links (Brand Bible, quick reference, logos, icon set, fonts, templates, email, README) | 21 in 7 sections | Social Media & Drive › Brand Library | Website Content › **Admin links** › Brand Library links | `admin_links.brand_library`; first filled from `database/seed/brand_library.json` |
| Post templates (Google Slides) | 9 | Social Media & Drive › Create post / template cards | Social Media & Drive › template card (delete and add again with the new link) | `social_templates.open_url`; first filled from `database/seed/social_templates.json` |
| Folder names mentioned in the guides | text only | Start Here, SOP-14, User Manual ch. 10 | Admin › **Guides** › Edit guide | `admin_docs` |

The individual IDs are in `database/seed/brand_library.json`, `database/seed/social_templates.json` and
`database/admin_schema.py` (2026_11_27_guides_drive_links), and can be seen and copied in Website Content › Admin links.

## Which links to update if files move

- **Moving or renaming** a file or folder: **nothing to update**; the links keep working.
- **Replacing** a file (deleting it and uploading a new one, or using a copy in place of the original):
  - a folder, social media file or Brand Library item: paste the new link in **Website Content › Admin links**
    (needs "Can edit Drive and Brand Library links"; the Brand Library links can also be edited on Social Media & Drive › Brand Library › Edit links);
  - a post template: on **Social Media & Drive**, delete its card and add the template again with the new Slides link.
- **Renaming the numbered folders**: update the folder names written in the guides with **Admin › Guides › Edit**:
  *Start Here* (the folder table), *SOP-14* ("08 Org Structure › Access Register") and
  *User Manual chapter 10* (the "08 Org Structure" row). The labels on Website Content › Admin links
  ("02 Social Media folder"…) are only descriptions and can stay.
- **The main "Allura Website Files" link** is still empty in Admin links. Paste it there after the move, so the
  "Allura Website Files" card on Social Media & Drive opens it.

## Suggested order for the move

1. Create `A · USED BY THE ADMIN SITE`, `B · REFERENCE` and `99 Archive` inside Allura Website Files.
2. Drag 01, 02 and 03 into area A, and 04, 05 (rename "Org Structure" → "05 Website Team") and 06 into area B.
3. Inside 02 and 03, make the sub-folders above and drag the files in (moving keeps every link).
4. Put the old v0.2 Google Docs of the SOPs and User Manual in `01 Guides › Old Google Docs versions`, and add the
   Word copies from Admin › Guides › Download as Word.
5. Update the Start Here doc and the three guides listed above, and paste the main folder link into Admin links.
6. Open Social Media & Drive and click a few Brand Library and template links to confirm they still open.
