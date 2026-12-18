# D18-07 · "Save as Word (.docx)" for quotations (test copy, Dec 18, 2026)

All on the **test copy**. Word files made by `utils/quotation_docx.py` (python-docx 1.2.0, already pinned; imported only
when a file is made). Renders: LibreOffice 26.8.3 (headless, run from its disk image in a temporary folder), File › PDF.
Public Sans is **not** installed on the test Mac, so the renders show the fonts embedded in the .docx.

| Quotation | Pages (PDF from the site) | Pages (Word, LibreOffice) | Fonts in the render | Files |
|---|---|---|---|---|
| 1 line (2026-901) | 2 | 2 | Public Sans Regular, Bold only | `quotation_docx/test_copy_D18-07_1line.docx`, `_1line_LibreOffice.pdf` |
| 12 lines (2026-902) | 4 | 4 | same | `…_12lines.docx`, `…_12lines_LibreOffice.pdf`, `test_copy_D18-07_12lines_LibreOffice_pages.png` |
| Photo (2026-903) | 2 | 2 | same | `…_photo.docx`, `…_photo_LibreOffice.pdf`, `test_copy_D18-07_photo_LibreOffice_pages.png` |
| Photo + two made-up squiggle signatures (D18-06) | – | 2 | same | `…_photo_with_signatures.docx`, `test_copy_D18-07_signatures_LibreOffice.png` |

Checked in the renders: A4; header on every page (logo, SALES QUOTATION, Quotation No., Inquiry ref.); Offer Summary
column titles repeat on each page and no item is split across pages; totals row shaded; terms with bank details
(placeholders only); three signatory blocks with drawn lines of equal length (D18-05), images above the line when set;
footer on every page with both offices, contact details and "Page X of Y" (Word PAGE / NUMPAGES fields: 1 of 4 … 4 of 4).

| Check in the admin site | Result |
|---|---|
| Print / PDF › Quotation: "Save as Word (.docx)" next to "Save and make PDF" | Shown (`test_copy_D18-07_buttons.png`) |
| Quotation No. empty, then Save as Word | Same window as Save: "The quotation was not saved. Fix these…"; nothing saved, nothing downloaded |
| Number typed, Save as Word | Saved as a revision and "Quotation 2026-901 rev.W - R4 TEST Bicol Regional Hospital.docx" downloaded; window says "The Word file is downloading." and also has a Word (.docx) link (`test_copy_D18-07_saved_window.png`) |
| Inquiry history | "Local Tester downloaded quotation 2026-901 rev.W as Word (.docx)" under the "saved quotation" line |
| Inquiry › Quotations list | Each saved quotation has Open PDF and Word (.docx) |
| `/quotation-docx/<id>/<name>` signed out | 404 |
| Same, signed in | 200, Word content type, downloaded as an attachment, recorded in the history |

The test revision "2026-901 rev.W" was removed from the test copy afterwards.
