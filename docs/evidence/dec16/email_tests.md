# B5 · Email tests E-01 to E-05

Environment: **live production**. Tested Dec 16–17, 2026 by the Developer with a test mailbox.
Detail per test: `email_tests.csv` (same folder).

| Test | Email | Result |
|---|---|---|
| E-01 | Inquiry confirmation to the customer | Received |
| E-02 | Reply to the customer from Admin › Inquiries | Received |
| E-03 | Account invite | Received |
| E-04 | Password reset link | Received |
| E-05 | New-inquiry notice to Allura (since Dec 17 also to admins with "Gets new-inquiry emails" on) | Received |

**5 of 5 received.** Evidence: the Developer's Google Sheets "Email Functionality Tests" and
"Evidences (Dec 17, 2026)" (screenshots). The links are given in the Dec 17 report and are not stored in this
public repository; screenshots show no personal email addresses in this repository.

Note: D-17 ("Email replies not sent") was blocked while website email was off. With E-02 received on live
production, D-17 can be retested and closed in the Defect Register.
