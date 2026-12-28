# Independent implementation audit: public-API VW analysis

DevPulse NFR-062, item A3. 2026-12-28. Audited: `../public-api-vw-analysis/`. A3 stays OPEN and rev5.5 stays PROPOSED / NOT APPROVED.

**What this is.** A second implementation, written from the frozen rules and source data. **It is not a third-party review or external validation.** It has the same author as the audited analysis, who had read the original script first, so it is not blind.

## 1. Result

**The main results are reproduced. No verdict differs.** Several details and statements in the original need correction or a narrower reading.

| | Checks | Pass | Fail |
|---|---|---|---|
| A. Inputs | 8 | 8 | 0 |
| B. Evaluator against the frozen rules | 7 | 7 | 0 |
| C. Band and baseline | 4 | 4 | 0 |
| D. Events and host records | 3 | 3 | 0 |
| E. Scenarios | 5 | 5 | 0 |
| F. Restart 5 and free variation | 9 | 9 | 0 |
| G. Restart 11, ranges, mutation tests | 7 | 7 | 0 |
| H. Numbers compared with the original | 43 | 39 | 4 |
| I. Statements of the original report | 6 | 0 | 6 |
| **Total** | **92** | **82** | **10** |

Section I holds only statements that reading had already made doubtful, so 0 of 6 is not a rate for the whole report. All ten failures are explained in §5.

## 2. The independent evaluator

**Sources.** `ac14_eval.py` lines 15–25, `ac14_eval2.py` lines 23–41, rev5.5 §7 and §7.6. Inputs, checked against `MANIFEST.tsv`: `raw_samples_pub.json`, `trials_pub.log`, `collector.log`. The preserved timesync file is used for one net change only.

**Separation.** Nothing is imported, called or run from `public_api_vw.py`, `a3_impact.py` or M1. The original JSON is opened only after every independent result is computed.

| | Original | This audit |
|---|---|---|
| Step rule | Taken from the committed A3 code | Re-coded from the rule text |
| Offsets | Every whole ms | One offset per interval on which nothing can change |
| Step sizes in restarts 2 and 8 | Three per event | Every whole ms within ±10 |
| Free variation | One offset per restart | Also every sample separately (§4.3) |

**Tests of the evaluator**
- 6,486 step results equal the frozen `ev()`, including 1 ms either side of window edges.
- The frozen `ac14_eval2.py`, run unchanged, agrees for all 12 restarts at offset 0.
- The interval method equals a check of every whole ms on three restarts.
- Two deliberate errors, a wrong sign and a wrong window edge, are both detected.

**Assumptions**
- Stamps are used as recorded. Windows include their start and exclude their end.
- θ = V − H at the restart request, so a sample's host reading is x − θ.
- Causal order and log timestamp semantics are as in rev5.5.
- "Real frame" places windows in elapsed time from the request. "Wall frame" places them on host wall readings.

**Still shared with the original:** the data, the frozen rules, rev5.5's band formula, the three event positions, the 2 ms rounding allowance, and the 10-scrape median and 9 ms jitter of P6. A mistake in any of these would not be found here.

## 3. Verified results

### 3.1 Baseline
- **Band:** [−1009, +102] ms, exact. The lower limit comes from the first Collector start and the upper from stop 9.
- **Verdicts:** 11 of 12 pass, each with 15 of 15 alignments. Restart 11 fails at every offset, with worst 2 and 12–13 of 15.
- The archive's README figures at offset 0 are also reproduced, including 768 outage steps and none healthy.

### 3.2 The nine scenarios

| Scenario | Restart 11 | Other restarts | Outcomes equal | Offset ranges equal |
|---|---|---|---|---|
| P0, P1, P2, P3, P4 | FAIL, 12–13 | No change | Yes | Yes |
| P5 | FAIL, 12–13 | No change | Yes | **Differs at the tested box** (§5, N1) |
| P6 | FAIL, 12–13 | No change | Yes | **Differs** (§5, N2) |
| P7a | FAIL, 12–13 | No change | Yes | Yes |
| P7b | FAIL, 12–13 | Restart 5: PASS or FAIL, 14–15 | Yes | Yes |

Restart 11's worst value is 2 throughout. The ranges for P2–P5 at the observed step sizes, which the report's table shows, are all equal.

### 3.3 Restart 5 and "about 159 ms"
- **First failing offset below the band: −1170 ms.** At −1169 ms it passes. The boundary holds for real offsets too: it fails at or below −1170 exactly.
- **It fails at every offset from −1170 down to −90.173 s,** its causal limit. It passes at every offset from −1169 up to +266 ms.
- **Cause:** at alignment +0 s, the second step has no accepted-points sample in one of its windows (R3).

**What 159 ms is.** It is the smallest variation at which the lowest possible offset reaches −1170 ms.
- The exact distance from the band limit is **161 ms** (−1009 to −1170). It is 159 ms after the 2 ms rounding allowance (−1011 to −1170).
- **It is necessary, not sufficient.** V − H at the start must also be near its lowest possible value.
- **Only a fall of V − H can cause the failure.** The report does not say this. The recorded shifts E1–E3 are forward; if they were VM clock steps with a steady host, V − H rose.
- It does not depend on the original's choice of frame. If every sample may have its own offset, the pass is still guaranteed up to 158 ms.

### 3.4 Restart 11: tested and unexcluded offsets

| Offsets | Result | What excludes them |
|---|---|---|
| −160 to −158.826 s | **PASS** | Only the assumption that the VM clock did not run backward between shutdown and restart |
| −158.825 to −90.173 s | FAIL | Same |
| **−90.172 to +0.266 s** | **FAIL everywhere** | This is the allowed range |
| +0.267 to +1.174 s | FAIL | Only the assumption that the VM clock did not run backward between the request and the Collector start |
| +1.175 to +11.178 s | **PASS** | Same |
| Below −160 s | Not tested | Same as the first row |

The upper side is not mentioned in the original report.

### 3.5 Other confirmed values
- **Restart 3** can fail from 1877 ms. No other pass changes up to 2000 ms.
- **The 11 passes** each have a failing offset in their own causal range, the highest from −1.170 s (restart 5) to −11.928 s (restart 6).
- **With the sleep assumption,** all 11 pass and restart 11 fails with 13–14, for variation up to 2000 ms.
- **Host clock:** no reading during the run. The net change over the bracket is −2.2 ms; the scrape phase rose 49 ms.

## 4. Kinds of evidence

### 4.1 Classification

| Kind | Items |
|---|---|
| **Directly observed** | Sample stamps; the three gap shifts (+16, +10, +13 ms); recorded stops, requests and Collector log lines; host readings before and after the run |
| **Reproducible calculation** | Results at a given offset; the −1170 and −158.826 s boundaries |
| **Calculation needing assumptions** | The band [−1009, +102] ms, which needs B0 and the causal order of events |
| **Scenario-dependent** | All split ranges and counts for P1–P7b |
| **Hypothetical** | P1–P4; and P7a and P7b, whose host changes have no evidence at all. P5 and P6 fit the evidence but are not established |
| **Unproven clock behaviour** | B0, H-C, H-X, the sleep assumption, a VM clock that never runs backward, equal monotonic rates |

### 4.2 Three quantities that must not be mixed
- **Total V − H variation (D):** the largest difference between any two moments of the run. Never measured.
- **A clock step:** one sudden change. Several steps, drift, or both can add up to D.
- **An observed shift:** +16, +10 or +13 ms between scrape stamps. This shows the VM clock against its scrape timer, not V − H.

159 ms belongs to the first kind only.

### 4.3 D58
- The VW failure of restart 11 is confirmed in every tested scenario, and one failing restart is enough for the README's conclusion that D58 is not satisfied.
- That failure does not need B0. It does need the VM-clock assumptions of rev5.5 §7.3 (V1–V7), none of which is proven.
- **D58 therefore stays conditional and unproven,** as rev5.5 §7 says. This audit adds no evidence about how the clocks behaved.
- These are VW results. Nothing here applies to VM-3 or AC.

## 5. Discrepancies

### 5.1 Numbers (section H)

| # | Difference | Cause | Effect |
|---|---|---|---|
| N1 | P5 range for restarts 3–8 at the tested box: upper limit 99 ms here, 110 in the JSON | The original treats a step size shared by two instants as if it could differ between them. Imitating that gives 110 | None. Its range is too wide, which is safe. The report's table is not affected |
| N2 | P6 range for restarts 9–12: upper limit 127 ms here, 122.5 in the JSON **and report** | The original drops the jitter allowance when two measured phases happen to be equal. Imitating that gives 122.5 | None found: no result changes up to 127. But its range is 4.5 ms **too narrow** for its own allowance |
| N3 | Smallest D, no extra assumption: restart 5 158 here, 159 there; restart 11 count 69 here, 70 there | A phase ending in half a ms can be rounded up or down when scrapes are placed on an exact 10 s grid. The original uses one rounding, this audit both | 1 ms. With stamps as recorded the values are 159 and 71 |
| N4 | Same for restart 11 with the sleep assumption: 69 here, 70 there | Same | 1 ms |

### 5.2 Statements (section I)

| # | Statement in the original report | Finding | Weight |
|---|---|---|---|
| S1 | §6: D covers "steps, drift and any mix", and restart 11 has "no change up to 2000 ms" | **Too broad.** It holds when windows are placed in elapsed time and the VM clock follows the recorded scrape phase. If windows are placed on host wall readings, the FAIL is guaranteed only up to 1070 ms. A counterexample exists at 1071 ms: V − H rises by 1071 ms about 6 s after the request. It would also have to come back before the next stop, and nothing in the evidence suggests it. The report mentions A3's similar figure (1069 ms) but not this limit | Medium |
| S2 | §7: what restart 11's failure depends on | **Incomplete.** Missing from rev5.5's list: one VM clock for all stamps (V1), no backward step from the request to the Collector start's Docker stamp (V3), causal order (V5) and stamp semantics (V6). V3 matters: without it, offsets above +1.175 s give PASS | Medium |
| S3 | §6: stop and next stop may move "by up to D" | **Hidden assumption.** D limits V − H, not the host clock itself. In P1, D is 0 and the host still moves. With the VM clock taken from the scrape phase, the limit is D + 56 ms. Tested with 60 ms: no result changes | Low |
| S4 | §8: 159 ms "is the distance from the lower band limit" to a failing offset | That distance is 161 ms. 159 includes the 2 ms allowance, which §6 mentions but §8 does not | Low |
| S5 | §5: outside B0 the band "becomes three ranges" in every scenario | True for P5–P7b. P2, P3 and P4 give two different ranges | Low |
| S6 | §5: P6 allows "9 ms either way for scrape jitter" | Not at the start of the run. Allowing it there lowers the lower limits by 9 ms. No result changes | Low |

### 5.3 Error types checked
- **Off by one and window edges:** none found. The −1169/−1170 and −158.825/−158.826 boundaries are confirmed.
- **Sign:** correct. **Rounding outward:** correct, except N2.
- **Coverage:** testing only three step sizes per event missed nothing; every whole-ms size gives the same outcomes.

## 6. Limits of this audit
- Same author, not blind, and the inputs listed in §2 are shared.
- Per-sample variation was tested as a guarantee, not as a full search. The 1071 ms counterexample proves only that a change is possible there.
- For free variation, restart 2 used 25 combinations of step sizes, not all 441. The nine scenarios used all of them.
- Changes above 2000 ms, offsets below −160 s, AC, VM-3 and the base and bounded runs are not covered.
- P1 and P2 of the A3 report (how the timers work) remain unverified.

## 7. Effect on the documentation proposal
`A3_DOCUMENTATION_IMPACT_PROPOSAL.md` was **not changed**. Before the A3 report is edited, these points should be considered there:
1. §11.4, restart 5: state the 2 ms allowance (−1009 − 159 is −1168, not −1170), and that only a fall of V − H matters.
2. §11.4, restart 11 "has no verdict change" up to 2000 ms: add the condition in S1.
3. §11.5, restart 11's assumptions: add those in S2.
4. §11.4 table, S6 row: upper limit for restarts 9–12 is 127, not 122.5 (N2).
5. G10 and the "no separate review" wording: this audit now exists, but it is by the same author.

## 8. Files and repeat run
`independent_public_api_evaluator.py`, `independent_results.json`, `audit_execution.log.txt`, and `SHA256SUMS` with the hashes of the other four files. Two runs were byte-identical. Python 3.9.6, standard library, about 13 s.

    python3 -I -B independent_public_api_evaluator.py --repo ~/Desktop/devpulse --logs ~/Desktop/devpulse-a3-host-logs --out NEW.json
