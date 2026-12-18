# D18-04 · Inquiries sidebar counts (test copy, Dec 18, 2026)

All checks on the **test copy** (`allura_test`, local), signed in as the local test admin.

## 1. Every count against the length of its list (database)
`TEST_DB=allura_test python tests/test_inquiry_counts.py`

- Every account, every sidebar folder (Inbox, Unread, Starred, Assigned to me, Archived, 4 statuses, 7 channels, 7 labels), with no filter and with each filter (period, priority, unassigned and each assignee, channel, search).
- **After the fix: 2,244 combinations checked, 0 mismatches.**
- Before the fix (old count query, same data): Inbox 0 against a list of 25 (it showed the unread number); Assigned to me 6 against 12 for one account (Resolved left out); every label folder blank.

## 2. Sidebar against the list on screen (browser, Chromium)
Each of the 22 folders clicked; the number in the sidebar compared with "N inquiries" above the list.

| Code | Folders | Mismatches |
|---|---|---|
| Before (commit a2e203b) | 22 | 8: Inbox (0 vs 25) and the 7 label folders (blank vs 7, 3, 4, 2, 1, 1, 3) |
| After | 22 | 0 |

## 3. Counts refresh after each action (browser)
After each step the sidebar was read and compared with the database count for the same filters.

| Step | Result |
|---|---|
| Open an inquiry (marks it read) | Pass |
| Mark unread | Pass (Unread +1) |
| Open it again | Pass (Unread −1) |
| Search for one inquiry: counts follow the search | Pass |
| Assign to me | Pass |
| Status → In Progress, then → New | Pass (In Progress +1 / −1, New −1 / +1) |
| New inquiry (Phone) saved | Pass (Phone +1, New +1, Assigned to me +1) |
| Change made outside the page (as when an inquiry arrives from the website) | Pass, shown within 1 minute without reloading |

Delete: inquiries cannot be deleted in the admin site (only archived), so there is no delete step to test.

Note: the list shows at most 500 inquiries; a count above 500 would be higher than the list.
