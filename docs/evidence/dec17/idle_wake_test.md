# Idle-wake test (live production, Dec 17, 2026)

Three checks of the live home page (https://alluraenterpriseph.com/), each after 21 minutes with no request from this machine.
Data: [idle_wake_test.csv](idle_wake_test.csv). Script: `curl` reading time to first byte and total time.

| Check | Time (Manila) | Idle before | HTTP | First byte | Result |
|---|---|---|---|---|---|
| 1 | 20:32:19 | 21 min | 200 | 0.14 s | Pass |
| 2 | 20:53:19 | 21 min | 200 | 0.09 s | Pass |
| 3 | 21:14:19 | 21 min | 200 | 0.16 s | Pass |

**Result:** the site answered in under 0.2 s every time; no slow "wake-up" was seen after 21 minutes idle (criterion: 15+ minutes idle, page loads without a cold start).

**Limits of this test:**
- "Idle" means no request from this machine and no GitHub uptime-check run in the window (the last run, #65, was at 16:55 Manila). Visits by the public or by search engines cannot be seen from here, so the server may not have been fully idle.
- An earlier attempt (20:11 start) was spoiled by this machine's own browser tests on live and is not counted.
- The Dec 15 run is kept at [../dec16/idle_wake_test.csv](../dec16/idle_wake_test.csv) (20-minute gaps, first byte 0.20–0.33 s).
