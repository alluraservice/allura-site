# Memory baseline and results: Allura site on gunicorn (Code Optimization, Dec 7–11)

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

## After the optimization (Dec 9, branch `optimize-memory`)

Same method, same machine, same data, same actions: two full runs on the final code (commit after step 4), in a
fresh environment built from the cleaned `requirements_v02.txt`. "Before" columns are the baseline above.
All numbers in MB of the gunicorn worker (RSS).

| Action | Before: after | Before: peak | **After: after** | **After: peak** | Peak change |
|---|---|---|---|---|---|
| Right after startup | 125 | 126 | **62** | **62** | -64 |
| Every public and admin page opened once | 153 | 156 | **72** | **94** | -62 |
| Download slides (Reports) | 174 | 174 | **106** | **110** | -64 |
| Print report | 174 | 174 | **97** | **110** | -64 |
| Download as Word (Guides, User Manual ch. 4) | 186 | 186 | **108** | **110** | -76 |
| Upload a product photo (5 MB, 4000×3000 JPEG) | 322 | 327 | **220** | **236** | -91 |
| Product list with photos (public + admin) | 323 | 328 | **210** | **237** | -91 |
| Export inquiries to CSV | 320 | 329 | **251** | **276** | -53 |
| Idle after everything | 268 | 329 | **251** | **276** | -53 |

What changed the numbers:
- **Startup halved (about 125 → 62 MB):** pandas (about 40 MB) is no longer loaded at startup, only when someone
  exports a CSV.
- **Every page opened:** peak about 156 → 94 MB.
- **Photo upload:** the photo is shrunk once when chosen, and only the small version is kept and previewed. In the
  same test the item form now sends about 1.3 MB per keystroke instead of 6.7 MB (with a real photo it's a few
  hundred KB), and large JPEGs are decoded at reduced size.
- **Highest point in the whole session:** about 329 → 276 MB. The CSV export now loads pandas when it's used (the
  +40 MB in that row). The worker restart added in step 3 (about every 2,000 requests) gives all of this back.
- On Linux (Render), memory freed after a photo or a download is also handed back straight away (malloc_trim); macOS
  doesn't do that, so the "after" figures above are, if anything, on the high side for Render.

## Final, after the recommendations (Dec 9)

pandas removed completely (CSV written with Python's csv module), lighter WEBP encoding, Python pinned to 3.12.
Fresh environment from the final `requirements_v02.txt` (33 packages). Same method, two runs.

| Action | Before: after | Before: peak | Step 5: peak | **Final: after** | **Final: peak** |
|---|---|---|---|---|---|
| Right after startup | 125 | 126 | 62 | **71** | **80** |
| Every public and admin page opened once | 153 | 156 | 94 | **94** | **98** |
| Download slides (Reports) | 174 | 174 | 110 | **122** | **143** |
| Print report | 174 | 174 | 110 | **122** | **143** |
| Download as Word (Guides, User Manual ch. 4) | 186 | 186 | 110 | **131** | **151** |
| Upload a product photo (5 MB, 4000×3000 JPEG) | 322 | 327 | 236 | **218** | **237** |
| Product list with photos (public + admin) | 323 | 328 | 237 | **180** | **238** |
| Export inquiries to CSV | 320 | 329 | 276 | **180** | **236** |
| Idle after everything | 268 | 329 | 276 | **180** | **238** |

- The CSV export no longer adds memory (it needed pandas before: +40 MB).
- Highest point in a full session: 329 MB at the start of the work, 238 MB now.
- Startup varies by about ±10 MB between runs (62–80 MB in the runs after step 3); nothing loaded at startup changed
  in this last round.
