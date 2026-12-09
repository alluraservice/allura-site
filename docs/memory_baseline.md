# Memory baseline: Allura site on gunicorn (Code Optimization, Dec 7–11)

Memory (RSS, in MB) of the gunicorn **worker** process, measured before any optimization, on branch
`optimize-memory` at commit 301e9c9 (the code that is live).

## How it was measured

- Started the way Render runs it: `cd public_site && gunicorn index:server`, which reads `gunicorn.conf.py`
  (1 worker, 8 threads, timeout 120 s), in a fresh virtual environment built from `requirements_v02.txt`.
- Python 3.12 (the pinned packages need Python 3.10–3.12; Python 3.9 can't install them), on macOS, against the
  local PostgreSQL copy (34 items, 28 inquiries, 31 guides).
- A browser script opened every public and admin page once, then did each heavy action. The worker's memory was
  sampled 5 times a second. **Before** = just before the action, **After** = when it finished, **Peak** = highest
  sample during it. Each number is the average of two full runs (they agreed within about 5 MB); Peak is the higher
  of the two.
- macOS and Linux (Render) count memory a little differently, so the absolute numbers on Render will differ
  somewhat. The comparison before/after the optimization uses the same method, so it is fair.

## Results (MB)

| Action | Before | After | Peak |
|---|---|---|---|
| Right after startup | — | 125 | 126 |
| Every public and admin page opened once | 125 | 153 | 156 |
| Download slides (Reports) | 156 | 174 | 174 |
| Print report | 174 | 174 | 174 |
| Download as Word (Guides, User Manual ch. 4) | 174 | 186 | 186 |
| Upload a product photo (5 MB, 4000×3000 JPEG) | 186 | 322 | 327 |
| Product list with photos (public + admin) | 322 | 323 | 328 |
| Export inquiries to CSV | 323 | 320 | 329 |
| Idle after everything | — | 268 | 329 |

## What stands out

1. **Uploading a product photo adds about 140 MB**, and that memory is not given back afterwards. The photo
   travels as about 7 MB of text and is kept in a page store. It is copied into three preview images and sent back
   and forth on every keystroke in the item form, then decoded at full size (4000×3000) on save. Two uploads at
   the same time could take the 512 MB plan close to its limit.
2. Startup is about 125 MB; opening every page adds about 30 MB.
3. Download slides, Download as Word, Print report and the CSV export each add 0–20 MB.
4. Memory only grows over a session: nothing restarts the worker, so it can creep up over days.
