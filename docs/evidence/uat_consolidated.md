# B1 · UAT rounds 1–4, consolidated

Data: `uat_consolidated.csv` (one row per test case per round: round, date, environment, case, title,
test-case severity, result, help needed, defect, evidence). Environments are labelled **live production** or
**test copy** (Round 3 automated cases ran on a test copy of the live database or read-only on live).

## Sources
| Round | Date | Source |
|---|---|---|
| 1 | Nov 17, 2026 | No per-case Round 1 export is in the repository. Included: what the Round 2 sheet records about Round 1: the 2 failed cases (F-03, A-04), the 13 cases "Not run in Round 1" and the 6 deferred cases. Cases that passed in Round 1 were not carried into Round 2 and are not listed. |
| 2 | Nov 23 – Dec 4, 2026 | Developer's export of the "Round 2 · UAT and Usability Evaluation Sheet", Test Cases tab (32 cases). Help needed is recorded per task, not per case, except O-06 (T5.6). |
| 3 | Dec 15–16, 2026 | `dec16/uat_round3_results.csv` (73 cases; 65 automated, 8 manual not yet run). |
| 4 | Dec 16, 2026 | `dec16/uat_round4.csv` (Developer's export of the Round 4 sheet, 37 rows). |
| 4 (retest) | Dec 17, 2026 | Google Sheet "Round 4 UAT", tab "Dec 17 Retest" (Developer): 4 tasks done alone by the Allura tester on live production. |

## Results
Pass rates leave out cases that were not run.

| Round | Run | Passed | Pass rate | Critical | High | Notes |
|---|---|---|---|---|---|---|
| 1 | 2 listed | 0 | – | 0 of 1 | 0 of 1 | Only the failures are known per case (F-03 → D-01, A-04 → D-03); 19 not run. |
| 2 | 32 | 30 | 93.8% | 4 of 4 (100%) | 9 of 10 | Fails: O-06 (SOP-03 needed help → D-19) and N-11 (no duplicate-name message → D-12). |
| 3 | 65 | 65 | 100% | 4 of 4 (100%) | 25 of 25 | 8 manual cases not run (they were run as Round 4). |
| 4 | 31 | 30 | **96.8%** | **4 of 4 (100%)** | 9 of 10 | Fail: T5.6 / O-06 (SOP-03 needed help → R4-17, fixed Dec 17). |
| 4 (retest) | 4 | 4 | **100%** | – | 1 of 1 | T5.6 / O-06 passed **without help** (2:36), quotation T5.4 (10:44), R4-08 (1:57), R4-04 (0:51); ease 7 of 7 each. |
| 4 after retest | 31 | 31 | **100%** | **4 of 4 (100%)** | 10 of 10 | Same basis as the Round 4 row, with T5.6 / O-06 counted at its Dec 17 retest result (31 of 31 on the Findings-tab basis; 32 of 32 on the other basis below). |

**Round 4 basis (as on the "Round 4 Findings" tab):** Critical 4 of 4 (100%) and overall 30 of 31 (96.8%).
The Developer gave the basis as "exclude the setup rows (P-01, P-02) and the Not run rows". **Check needed:**
counted from `uat_round4.csv`, those figures come out only when **P-01 is kept** (it is the Critical
website-email check) and **P-02 and the facilitator wrap-up rows W-02 and W-03 are left out**, besides the
three Not run rows (W-01, W-04, W-05). Leaving out P-01 and P-02 and keeping W-02 and W-03 gives 31 of 32
(96.9%) and Critical 3 of 3. The table above uses the Findings tab figures; to be confirmed by the Developer.

## Test-case severity and defect severity are separate scales
The severity in this file is the **test case's** severity: how much it matters that the case passes
(set before testing). A **defect's** severity, in the Defect Register, is how bad the problem found is. They can
differ. Example: T5.6 / O-06 ("Follow SOP-03 using only the guides") is a **High** test case; the defect it found,
**R4-17** (SOP-03 not step by step, buttons not named as on screen), is **Medium**.

## Open Critical / High (Dec 17, 2026)
- Test cases: no Critical case failed in Rounds 2–4. The one High failure in Round 4 (O-06) is fixed by R4-17
  (SOP-03 v2.0) and **passed without help in the Dec 17 retest on live production**.
- Defects: Open Critical 0 · Open High 0 (Defect Register, Dec 17).

## Dec 17 retest: not recorded in the sheet yet
The "Dec 17 Retest" tab lists the usability survey (SUS) and the tester's sign-off in its purpose, but neither is
filled in on the tab (read Dec 17, 2026). Add them to the tab, or to this file, when they are done.
