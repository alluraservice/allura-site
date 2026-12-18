# D18-01 · Form fields easier to see (test copy, Dec 18, 2026)

Before = commit a2e203b, after = this change, both run on the **test copy**; Chromium, 1280 px.

| Form | Before | After |
|---|---|---|
| Quotation (Print / PDF › Quotation), incl. a field being typed in | `test_copy_D18-01_before_quotation_top.png`, `_quotation_focus.png` | `test_copy_D18-01_after_quotation_top.png`, `_quotation_focus.png` |
| Quotation line boxes (dcc.Input wrappers) | `test_copy_D18-01_before_quotation_line.png` | `test_copy_D18-01_after_quotation_line.png` |
| Handle this inquiry (assign, status, priority, labels, note) | `…_before_handle.png` | `…_after_handle.png` |
| Reply to the client | `…_before_reply.png` | `…_after_reply.png` |
| New inquiry window | `…_before_new_inquiry.png` | `…_after_new_inquiry.png` |
| Items › Add item | `…_before_item_add.png` | `…_after_item_add.png` |
| News › New post | `…_before_news_new.png` | `…_after_news_new.png` |
| Accounts › Invite admin window | `…_before_account_invite.png` | `…_after_account_invite.png` |
| Website Content › Site settings, read-only and editing | `…_before_website_readonly.png`, `_editing.png` | `…_after_website_readonly.png`, `_editing.png` |
| Public quote form (must not change) | – | `…_after_public_form_unchanged.png` (field stays white) |

Measured in the browser (quotation line box): before, wrapper white with a 1 px dark border and inner box white;
after, wrapper plain and inner box `#EEF5EA`, border `#B9CDB2`, radius 8 px.

## Contrast (WCAG 2.1 AA)

| Pair | Ratio | Needs | Result |
|---|---|---|---|
| Typed text #1F2E1F on field #EEF5EA | 12.86:1 | 4.5 | Pass |
| Typed text on focused field #FFFFFF | 14.30:1 | 4.5 | Pass |
| Placeholder #5F6F5F on field #EEF5EA | 4.81:1 | 4.5 | Pass |
| Read-only text #4A5A4D on #F2F2F2 | 6.56:1 | 4.5 | Pass (the grey #66766A first tried was 4.30:1, so the darker label ink is used) |
| Focus border #006400 on white | 7.44:1 | 3 | Pass |
| **Field border #B9CDB2 on white** | **1.69:1** | 3 (non-text, 1.4.11) | **Below 3:1** |
| Field border #B9CDB2 on the admin page #F5F7F1 | 1.56:1 | 3 | Below 3:1 |

The border colour is as requested. WCAG 1.4.11 asks 3:1 for the edge of a control; the boxes are still easy to
find (light-green fill, label above each), but to meet 1.4.11 the `--field-border` token can be set to **#7A9572**
(3.30:1 on white, 3.05:1 on the admin page): one line in `assets/css/05_admin.css`. Decision for the Allura administrator.
