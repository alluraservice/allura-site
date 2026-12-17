# Test records on the live site, to remove (live production)

**List only. Nothing here has been deleted.** Emails are masked (`[Developer Gmail]+tag` = the Developer's own Gmail address with a tag).
Listed Dec 17, 2026 from the Round 4 sheets and the retest log; not read from the live database.

## Dec 17 retest (Allura tester, "Dec 17 Retest" tab)

| # | Where (Admin) | Record | How to recognise it | Remove how |
|---|---|---|---|---|
| 1 | Inquiries | ALR-2612-00029, "UAT Test Hospital (test only)", contact "UAT R4 Retest – Juan Dela Cruz", [Developer Gmail]+r4retest | Status Closed; internal note "UAT R4 retest – call logged"; 2 replies | Delete the inquiry (its replies, notes and attachments go with it) |
| 2 | Inquiries › ALR-2612-00029 › quotations | Quotation No. 2026-UAT-01 rev.00 (Php 880,000.00) and its PDF attached to a reply | Saved quotation under that inquiry | Goes with the inquiry in #1 |
| 3 | Inquiries | Phone inquiry "UAT R4 Retest – Santos Clinic (test only)", contact "UAT R4 Retest – Maria Santos", [Developer Gmail]+r4phone | Channel Phone, product "Vital signs monitor" | Only if it was saved (the step was optional). Delete it |
| 4 | Accounts / My Account | Job title set by the tester (R4-04) | Real job title | **Keep**: not test data |

## Dec 16 Round 4 session (wrap-up step W-04 was not run)

W-04 in `dec16/uat_round4.csv` ("Delete all 'UAT R4' inquiries, items, news and test accounts") is marked Not run, so these may still be on live:

| # | Where (Admin) | Record | Case |
|---|---|---|---|
| 5 | Inquiries | Inquiries named "UAT R4 …" from the Round 4 forms | T5.x |
| 6 | Items | Hidden test item added in T6.1 (and nothing for T6.4, which saves nothing) | T6.1 |
| 7 | News | Test article created, published and hidden | N-15 |
| 8 | Accounts | View-only test account made for S-07 | S-07 |
| 9 | Accounts | The temporary admin accounts made for the B3 / R4-18 tests, if any are still active | B3 |

Also from W-04: deactivate the old `admin@` account once `service@` works (a decision for the Allura administrator).

Search tip: in Admin › Inquiries, Items and News, search for **UAT** or **test only**.
