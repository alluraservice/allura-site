# D18-02 · Missing fields highlighted (test copy, Dec 18, 2026)

All on the **test copy**, Chromium. Before = commit a2e203b (nothing highlighted; the window only lists the problems).

## Quotation (Print / PDF › Quotation › Save)
Quotation No. emptied, Line 1 Title emptied, "abc" typed in Line 1 Unit price, then Save.

| Check | Result |
|---|---|
| Window lists the 3 problems; its button reads "OK, I'll fix it" | Pass (`test_copy_D18-02_after_1_window.png`) |
| Each field light red #FDECEC with a 2 px #C62828 border, message under it | Pass: 3 fields; "Type the quotation number…" and "Title is empty." added under their boxes; Unit price keeps its own message "Numbers only…" (`_after_2_after_ok_top.png`, `_after_3_lines_marked.png`) |
| After "OK, I'll fix it": page scrolls to the first field and the cursor is in it | Pass: focus on Quotation No.; it stays red while focused |
| Highlight goes as soon as the field is right | Pass: 3 → 2 after typing the number; 0 after the title and a valid price (`_after_4_fixed.png`) |

## Other forms with a missing-fields window

| Form (empty or wrong save) | Marked | Messages | Focus after closing | Button |
|---|---|---|---|---|
| Inquiries › New inquiry | 4 (customer, contact no., email, what they need) | 4 | Customer / hospital name | OK, I'll fix it |
| … after typing the customer name | 3 | 3 | – | – |
| Items › Add item | 2 (name, category) | 2 | Item name | OK, I'll fix it |
| News › New post | 2 (title, text) | 2 | Title | OK, I'll fix it |
| Icons bank › Add to bank | 2 (name, file) | 2 | Name | OK, I'll fix it |
| Categories › Add category (name already used) | 1 (name) | 1 | Name | OK, I'll fix it |
| Same forms on the old code | 0 | 0 | – | Close |

Also wired the same way (not clicked through): Social Media › Add template (name, Slides link), Brand Library links
(folder link, each link's name and URL), Guides › Save (title, text), Item duplicate name (D-12 window).
Screenshots: `test_copy_D18-02_{before,after}_newinq_window.png`, `_newinq_marked.png`, `_item_marked.png`, `_news_marked.png`.
