# D18-06 · Optional signature image per signatory (test copy, Dec 18, 2026)

All on the **test copy**, Chromium. Images used: made-up squiggles drawn by a script (`squiggle_a.png`, `squiggle_b.png`,
about 2.7 KB each), never a real signature. Also a 3.5 MB PNG and a GIF to test the checks.

| Check | Result |
|---|---|
| My Account › Upload signature: GIF | Refused: "“wrong.gif” isn't a PNG or JPG picture." |
| My Account › Upload signature: 3.5 MB PNG | Refused: "… is 3.5 MB. The limit is 1 MB." (`test_copy_D18-06_my_account_too_big.png`) |
| My Account › Upload signature: squiggle | Saved, preview shown (`test_copy_D18-06_my_account_saved.png`) |
| Quotation › Prepared by › Use my saved signature | Preview shown; a copy is made for the quotation |
| Quotation › Checked by › Upload image | Preview shown; Reviewed left without an image (`test_copy_D18-06_quotation_form.png`) |
| Save as a new revision, open the PDF | Both squiggles printed above their lines (max 18 mm high); Reviewed keeps the blank line (`test_copy_D18-06_pdf_signatures.png`, `test_copy_D18-06_quotation.pdf`) |
| Revision remembers its images | Saved doc: prepared image_id 5, checked 6, reviewed none |
| My Account › Remove (with confirmation window), then open the same PDF | Saved signature gone ("No signature saved."); the quotation still prints both images (its own copies) |
| Signed out: `/signature-img/<id>` for an existing image (5, 6) and for a removed one | 404, 404, 404 |
| Signed out: the quotation PDF | 404 |
| Signed in: `/signature-img/<id>` | 200, image/png, `Cache-Control: private, no-store` |
| Account deleted | Its saved signature is deleted with it (foreign key ON DELETE CASCADE; tested in a rolled-back transaction) |
| Clean-up on app start | An image older than a day that no saved quotation uses is deleted; 5 and 6 (used by the revision) kept (rolled-back test) |

Stored in the `signature_images` table (PNG, at most 900 px wide); nothing in the repository.
The test revision "2026-901 rev.SIG" and its two images were removed from the test copy after the tests.
