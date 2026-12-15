# Defect register

One row per defect found in testing or reported by Allura. Round 2 UAT defects (D-08 to D-21) are in
`CLAUDE.md` and `git log`; this register starts with the Dec 15 defects and is completed in Part B (Dec 16).

Status: Open · Fixed (waiting for retest) · Closed (retested) · Blocked · Deferred

| ID | Date found | Area | Problem | Severity | Fix | Status | Evidence |
|---|---|---|---|---|---|---|---|
| D15-01 | Dec 15, 2026 | Public site, contact bar | The green contact bar wrapped to two or three lines at some widths. | Low (looks) | Bar shows fewer items as the screen narrows, always on one line (27–28 px high). | Fixed | `evidence/dec16/D15-01_contact_bar_*px.png`, `D15-01_contact_bar_check.csv` |
| D15-02 | Dec 15, 2026 | Admin + sign-in, email | No feedback while an email was being sent; possible double sends; sends not recorded. | Medium | "Sending email…" window, result window with Try again, Send disabled while sending, every send recorded in `email_log` and shown in the inquiry and account. | Fixed | `evidence/dec16/D15-02_*.png` |
| D15-03 | Dec 15, 2026 | Public site, Allura Bot | Robot picture cut off on phones; robot drawn without a full body. | Low (looks) | Robot redrawn with body and wheels; picture positioned to show whole. | Fixed | `evidence/dec16/D15-03_robot_home_*px.png` |
| D15-04 | Dec 15, 2026 | Public site, Services | `/services/...` sub-page addresses opened empty pages. | Low | Routes removed; those addresses show the 404 page. | Fixed | Page check, CHANGELOG_DEC16.md |
| D15-05 | Dec 15, 2026 | Sign-in page | Console message "Dangerous link detected: javascript:void(0)" from the sign-in form. Sign-in works. | Low | Not changed yet (older code). | Open | Page check log |
| D-17 | Nov 2026 | Inquiries, email | Email replies are not sent. | — | Waits for website email (paid Render plan). | Blocked | CLAUDE.md |
