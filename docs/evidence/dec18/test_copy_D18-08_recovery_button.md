# D18-08 · Recovery email button wording (test copy, Dec 18, 2026)

On the **test copy**, Chromium. Website email is off on this machine (as on live), so for this test only the local
runner counted an email saved to the outbox as "sent" (a test harness outside the repository; the site code is
unchanged in that respect). The outbox files made by the test were deleted afterwards.

| Where | Before (a2e203b) | After |
|---|---|---|
| Website › Login › Forgot password (window) | Button stays "Send recovery email" | "Send another recovery email", with "Recovery email sent at 8:02 PM" under it |
| … window closed (Esc) and opened again | – | Back to "Send recovery email", no time line |
| /admin/login › Forgot password | "Send recovery email" | "Send another recovery email", "Recovery email sent at 8:03 PM" |
| Accounts › Manage › Reset password (confirmed) | "Reset password" | "Send another recovery email", "Recovery email sent at 8:03 PM" |
| … Manage window closed and opened again | – | Back to "Reset password", no time line |

Times are Philippine time. While sending, the button still shows the spinner and "Sending email…". If the email fails,
the wording does not change (the existing "Email not sent" message and Try again stay). The Forgot password answer is
the same whether or not the address has an account, so the new wording gives nothing away.
Screenshots: `test_copy_D18-08_{before,after}_{forgot_popup,signin_page,manage_reset}.png` (Manage: only the Password row).
