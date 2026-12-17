# Readiness evidence: Part B summary (B9), Dec 17, 2026

All times are Philippine time (UTC+8). Each evidence row is labelled **live production** (run on alluraenterpriseph.com) or **test copy** (run on a local copy of the database, never on live).
The Dec 16 details are in [dec16/README.md](dec16/README.md); this page gives the latest status of every Part B item and links its evidence.

| Part | What was checked | Acceptance criterion | Result (Dec 17) | Status | Evidence |
|---|---|---|---|---|---|
| B1 | UAT rounds 1–4 consolidated | 100% of Critical cases pass; no open Critical/High UAT defect | R2: 30/32 (93.8%), Critical 4/4. R3: 65/65, Critical 4/4. R4: 30/31 (96.8%), Critical 4/4 on the "Round 4 Findings" basis (see the **Check needed** note in the .md: the basis given, excluding P-01, P-02 and "Not run", gives 31/32 and Critical 3/3). R1 has no per-case export; only what the Round 2 sheet records. | Met · basis to confirm | [uat_consolidated.csv](uat_consolidated.csv), [uat_consolidated.md](uat_consolidated.md), [dec16/uat_round4.csv](dec16/uat_round4.csv), [dec16/uat_round3_results.csv](dec16/uat_round3_results.csv) |
| B1 (R4 retest) | Round 4 findings retested after the fixes | Each finding passes on live | Live production, Dec 17, Allura tester alone: T5.6 / O-06 (SOP-03, the Round 4 failure) passed without help; quotation T5.4, R4-08 and R4-04 passed; ease 7 of 7 each. Round 4 after retest: 31 of 31, Critical 4 of 4. Still to retest on live: R4-05 (5-minute pause) and R4-18 / D16-04 (fresh invite). SUS and sign-off not yet recorded on the sheet. | Met · R4-05, R4-18 pending | [dec16/r4_retest.csv](dec16/r4_retest.csv), [uat_consolidated.md](uat_consolidated.md), [dec16/r4/](dec16/r4/); Google Sheet "Round 4 UAT", tab "Dec 17 Retest" |
| B2 | Defect register | Every defect has root cause, owner and dated deadline; no open Critical/High | Open Critical 0 · Open High 0. Closed Dec 17: D-17 (email), D16-12 (backup), B7-01 (live retest passed). Round 4 closed on live: R4-02, R4-04, R4-08, R4-09, R4-11, R4-13, R4-15, R4-17. Fixed, live retest still open: R4-05, R4-18 and the rest; D17-01 on the test copy. | Met | [../defect_register.md](../defect_register.md) |
| B3 | Security checks S-01…S-12 | All pass; no secrets in the repository | 12/12 pass; S-02 updated for the 5-minute lockout (test copy). D16-04 live retest is part of the pending R4 live retest. | Met (test copy) · live retest pending | [dec16/security_checks.csv](dec16/security_checks.csv), [dec17/test_copy_R4-05_locked_5_minutes.png](dec17/test_copy_R4-05_locked_5_minutes.png) |
| B4a | Site answers after idle | Fast after 15+ idle minutes | Live production: 3 checks after 21 min idle, 0.14 s, 0.09 s, 0.16 s to first byte. | Met | [dec17/idle_wake_test.csv](dec17/idle_wake_test.csv), [dec17/idle_wake_test.md](dec17/idle_wake_test.md) |
| B4b | Uptime history | Exported and summarised | 65 runs Nov 20 – Dec 17; 64 passed, 1 failed (Nov 23, 09:21). GitHub ran the check only 1–4 times a day (median gap 8.6 h). | Met (export) · outside monitor pending (D16-11) | [dec17/uptime_export.csv](dec17/uptime_export.csv) |
| B4c | Incident log | Cause, fix and preventive measure per incident | Updated; I-02 closed. | Met | [dec16/incident_log.md](dec16/incident_log.md) |
| B4d | Monitoring and escalation | Written, role names only | Who watches, what alerts, who is called and when. | Met | [../MONITORING_AND_ESCALATION.md](../MONITORING_AND_ESCALATION.md) |
| B5 | 5 automatic emails E-01…E-05 | Each received, correct reference | All 5 received (live production, Dec 16–17), as recorded by the Developer. | Met | [dec16/email_tests.csv](dec16/email_tests.csv), [dec16/email_tests.md](dec16/email_tests.md); Developer's Google Sheet "Evidences (Dec 17, 2026)" |
| B6 | Weekly encrypted backup active | One successful scheduled-job run with an artifact | Run #8 passed (Dec 17, 39 s, artifact 338,976 bytes, kept to Mar 17, 2027). Next run Dec 21, 02:00. A restore of the artifact needs the passphrase holder. | Met (restore of the artifact pending) | [dec17/backup_activation.md](dec17/backup_activation.md), [dec16/backup_restore_test.md](dec16/backup_restore_test.md) |
| B7 | Browser matrix | Chromium, Firefox, WebKit at 1440 and 390 px; no High issue open | 48 checks across 8 pages. One defect found: B7-01 (Medium, WebKit top-bar icons drawn as white blocks), fixed and retested on live production after the Dec 17 deploy (icons show correctly at 1440 and 390 px). Load medians 1.1–1.6 s. Edge not tested (not installed). | Met | [dec17/browser_matrix.csv](dec17/browser_matrix.csv), [dec17/browsers/](dec17/browsers/) |
| B8 | Design reconciliation | Nov 13 design vs live, differences explained | 28 screenshots; differences listed with reasons. League Spartan not adopted anywhere; Public Sans on the website and in the quotation PDF (Developer decision Dec 17, 2026: Public Sans everywhere, no League Spartan). | Met | [dec17/design_reconciliation.md](dec17/design_reconciliation.md), [dec17/design/](dec17/design/) |
| B9 | Readiness summary and documents | Every evidence file linked; code directory and technical reference current | This page; Code Directory v3.0; Technical Reference. | Met | [../CODE_DIRECTORY_v3.md](../CODE_DIRECTORY_v3.md), [../TECHNICAL_REFERENCE.md](../TECHNICAL_REFERENCE.md) |

## Other evidence from Dec 17 changes (test copy)

- Quotation template v2.5 (R4-10 to R4-12): [dec17/quotation/](dec17/quotation/) — PDFs with 1 line, 12 lines and a photo, plus form and settings screenshots.
- Brand Library links power: [dec17/brand_links/](dec17/brand_links/).
- New-inquiry email switch (E-05): [dec17/inquiry_alerts/](dec17/inquiry_alerts/).

## Still open

- **R4-05 and R4-18 / D16-04 on live**: need a fresh temporary admin invite.
- **Test records on live**: listed, not deleted, in [dec17/live_test_records_to_remove.md](dec17/live_test_records_to_remove.md).
- **SUS and tester sign-off**: not yet on the Dec 17 Retest tab.
- **Backup restore from the artifact**: needs the passphrase holder.
- **Outside uptime monitor (D16-11)**: Management decision.
