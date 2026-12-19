# D19-10 / D19-11 checks (test copy)

All checks ran on the **test copy** (local database `allura_test`), Dec 19, 2026, with made-up data only
("Sample Imaging System", "Sample Principal Co.", "Art.Nr: TEST001", "Sample Bank", "0000 000 000").
Nothing from Allura's sample quotation is in this folder or in the repository.

## 1. Service quotations saved before the change print exactly as before (test copy)

Four saved quotations (1 line, 12 lines, with photo, signed by both) were made into PDFs with the code before the
change and again after it, each page rendered to an image and compared pixel by pixel:

```
10 pages compared, 0 different, 0 extra pages in after
```

Examples: `test_copy_D19-10_old_*_before.png` / `_after.png`. (The Word file is no longer made, D19-11; before
it was removed, its pages were also identical once old quotations kept their old term labels.)

## 2. Made-up equipment quotation (test copy)

`test_copy_D19-10_equipment_22_plus_2_free.pdf` and `test_copy_D19-10_equipment_page1.png` … `page7.png`:
Price summary, VAT inclusive (Unit Price (VAT Inc), VATable amount, VAT, total), main photo, Principal and Name of the
offer in the opening, the five terms in the sample's order (Warranty, Payment Terms, Price Validity, Delivery Lead
Time, Machine Origin) with bold parts and line breaks, bank details (made-up), signatories, then 22 components and
2 free items (one free item typed in the middle of the list; it prints last). Component 4's description runs over
two pages. Every page checked: nothing cut off or overlapping, column titles repeat, a closing line at every page
break, Page X of Y counts all 7 pages, ● shown for included components (component 7 not included: blank).

## 3. The form (test copy)

- Principal + Name of the offer changed the default opening; an opening typed by hand is left alone.
- Paste rows: 5 tab-separated rows with a header row gave "5 rows added." and 5 components (Art. Nr put into the
  description). Copy offer details from another quotation: "5 components copied from quotation 2026-D1910 pairs test."
- Qty "x" shows "Numbers only, e.g. 1250000 or 1,250,000.50"; moving a component and moving a term work; the saved
  quotation reopens with every new field. No script errors in the browser.
- Screenshots: `test_copy_D19-10_form_top.png`, `_offer_details.png`, `_paste_copy.png`, `_terms_order.png`.

## 4. Tests and memory (test copy)

- `tests/test_quotations.py`: 13 passed. `tests/test_inquiry_counts.py`: 3344 combinations, 0 mismatches.
- 30 components, each with a description of about 2.5 pages: 57-page PDF, 304 KB; making it raised the process's
  peak memory by about 16 MB (a 12-line service quotation: about 3 MB). Released after the download.

## 5. Two or more machines, one shared price, Free Items in red (test copy, Dec 19 follow-up)

- `test_copy_D19-10_two_machines.pdf` (made-up): line 2 "Sample Workstation" is **Part of the item above (one
  price)**, so the Price Summary has one row "Sample Imaging System / Sample Workstation" with one price, then
  "Sample Printer". Machine 1 has 5 components (Pos. 1–5) and a free UPS; machine 2 has 3 (Pos. 6–8) and a free cable.
  Pages: Overview 1 (p3), Overview 2 with **Free Items:** (red, bold, italic) and its own table, Pos. 9–10 (p4),
  Descriptions 1 (p5–6), Descriptions 2 with Free Items (p7).
- Form (`test_copy_D19-10_two_machines_form.png`): Add another machine; moving a component past a machine heading
  moves it to that machine; saved and reopened with both machines and the "Part of the item above" choice kept.
- The 4 old quotations: still 10 pages, 0 different. `tests/test_quotations.py`: 17 passed.
