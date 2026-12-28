# VW results when the host and VM clock steps differ

DevPulse NFR-062, item A3. Offline analysis, 2026-12-27. A3 stays OPEN and rev5.5 stays PROPOSED / NOT APPROVED.
Nothing here proves B0, H-C or H-X.

## 1. Answer

1. **Restart 5, base and bounded: the VW result does not change.** Both stay PASS with 15 of 15 alignments within the limit, for every VM step from −68 to −46 ms combined with every host change from −1000 to +1000 ms. This is conditional on the model in §3.
2. **The single VW band does not survive if B0 fails at F1.** It has to be split into a range before F1 and a range after it (§5). The published endpoints are then no longer valid for the whole run.
3. **No VW verdict changes on the split ranges**, in any scenario tested: base still passes 4 of 12 (1, 2, 5, 7) and bounded 10 of 12 (all but 2 and 10).
4. **Two base counts can widen by one**: restart 4 from 4 to 4–5 alignments within the limit, and restart 6 from 11 to 10–11. Both still fail. The A3 package already reported both widenings for its wider ranges.
5. **The size of the host step is still not known.** The logs do not establish it. Only the restart 5 verdicts are independent of it, within the tested ±1000 ms and under the model in §3. The band after F1 and the base 4 and base 6 counts can depend on the host-step scenario (§6).

## 2. The existing calculation, reconstructed

The script loads the committed evaluator (`a3_impact.py`, which uses M1's `Run` class and the frozen rules) without changing it. It checks input hashes first.

| | Base | Bounded |
|---|---|---|
| VW band, θ = V − H, in ms | [−185, +64.360427] | [−186, +62.761679] |
| Lower endpoint comes from | first Collector start (before F1) | first Collector start (before F1) |
| Upper endpoint comes from | stop 6 (**after** F1) | stop 2 (before F1) |
| Restart 5 | PASS; worst 1; 15/15 within limit; 0 healthy outage steps; 0 relapses | same |
| Restart 5, slowest recovery | 37 s | 39–40 s |
| Restarts whose VW value set equals M1 | 12 of 12 | 12 of 12 |

Both bands match rev5.5 §7.6 R2 exactly, so the reconstruction condition in the request is met.

F1 is the −58 ms (base) / −56 ms (bounded) shift in scrape timing. In both runs it falls between the recorded stop S and restart request T of restart 5.

## 3. Where equal steps, or B0, are assumed

Let **a** be the VM clock's step at F1, **b** the total change of the host wall clock against its monotonic clock between S5 and T5, and **c = a − b** the resulting change of V − H. B0 means c = 0.

| Place | Assumption |
|---|---|
| The VW band: one θ for 12 restarts, taking the tightest bound from any restart | c = 0. This is the main dependence on B0. |
| Restart 5, windows anchored at T (the D60 steps) | None about b. T is after F1. Only a matters, for samples before F1. |
| Restart 5, windows anchored at S (the outage check) | S is before F1. These windows shift by b, the samples before F1 by a. |
| A3's "H+V" reading (`anchors()` in `a3_impact.py`) | Moves S by the same amount as the samples: b = a. |
| A3's "V-only" reading | Leaves S alone: b = 0. |

A3's step sweeps therefore used two values of b for each a. Separately, A3's tolerance result (A3 report §5.3) lets the samples, S and the loop end move independently, and is at least 2000 ms for restart 5 in both runs. It already covered unequal steps for the restart 5 **verdicts**, on A3's offset ranges. It does not cover counts. This analysis adds the sensitivity of the counts and the split band.

**Model used here.** Windows are placed at the real times they were meant to cover. Samples before F1 move by a and S moves by b. For restart 5, b covers a step and gradual drift together, because only the total between S5 and T5 matters. The next stop is more than 75 s after T5, so it does not enter.

## 4. Restart 5

**Sweep.** Every whole-millisecond combination of:

- a from −68 to −46 ms: the observed −58 and −56 ms, ±10 ms, as in A3;
- b from −1000 to +1000 ms: a wide search range, not a measurement;
- θ over the VW band and over the wider range restart 5 allows on its own ([−287, +167] base, [−288, +254] bounded).

That is 20,940,465 combinations for base and 24,990,489 for bounded. All give PASS, worst 1, 15/15, no healthy outage steps and no relapses. In the VW band the recovery times are also as published. On the wider range, base can also show 36 s.

**Why b does not matter here.** It only moves the outage windows, and no outage step becomes healthy anywhere in the sweep. As a check that the test can detect a change, the search was extended to ±30 s with a = −58 ms: the verdict first changes at b = −19.5 s (base) and −26.6 s (bounded). No positive value up to +30 s changes it.

## 5. The band after F1 without B0

Assuming V − H is constant before F1 and constant after it, but not equal:

| V − H, ms | Base | Bounded |
|---|---|---|
| Before F1 (restarts 1–4, stop 5) | [−185, +77.915] | [−186, +62.762] |
| After F1 (restart request 5 onward), upper bound | +64.360 | +102.653 |
| After F1, lower bound without the sleep assumption | −185 + c, so it depends on the unknown c | −186 + c |
| After F1, lower bound with the sleep assumption | −126 | −154 |

The *sleep assumption* is rev5.5's VM-2 condition: the VM clock runs at the host's monotonic rate and `/bin/sleep` lasts at least the requested outage. For restart 5 the bound also allows for a.

- **Base:** the published upper endpoint comes from after F1, so it no longer limits restarts 1–4.
- **Bounded:** the published upper endpoint comes from before F1, so it no longer limits restarts 5–12.
- **Both:** the published lower endpoint comes from before F1, so it carries over only after shifting by c.

**What the logs allow for the host change.** Both runs shared one host and one VM. Combining their bounds with the sleep assumption gives c between −189 and +206 ms, so b lies between **−274 and +143 ms**. That includes no host step, an equal step and the full −110 ms, so it cannot decide whether B0 holds.

## 6. Scenarios

The host values are from `HOST_CLOCK_ANALYSIS.md`. None is an established amplitude. In every row a runs from −68 to −46 ms, except S0. Ranges are V − H in ms, rounded outward with 2 ms added for rounding of S and T.

| Scenario | Status | c, ms | Base before / after F1 | Bounded before / after F1 |
|---|---|---|---|---|
| S0 published, no correction | Reference; B0 | 0 | [−187, 67] / same | [−188, 65] / same |
| S1 equal steps (A3 H+V) | Hypothetical; B0 | 0 | [−187, 67] / same | [−188, 65] / same |
| S2 VM step only, b = 0 (A3 V-only) | Hypothetical | −68…−46 | [−187, 80] / [−255, 34] | [−188, 65] / [−256, 19] |
| S3 b = −38 ± 30 | Hypothetical; weak estimate | −60…+22 | [−187, 80] / [−247, 67] | [−188, 65] / [−248, 87] |
| S4 b = −55 ± 22 | Hypothetical; weak estimate | −35…+31 | [−187, 80] / [−222, 67] | [−188, 65] / [−223, 96] |
| S5 b = −137…−84 | Hypothetical; assumes gradual drift ≤ 27.1 ppm | +16…+91 | [−187, 51] / [−171, 67] | [−188, 65] / [−172, 105] |
| S6 b = −110 | Hypothetical; the whole net change placed in this outage | +42…+65 | [−187, 25] / [−145, 67] | [−188, 63] / [−146, 105] |
| S7 every b the logs allow | Bounded; needs the sleep assumption | −205…+210 (base), −218…+246 (bounded) | [−146, 80] / [−128, 67] | [−144, 65] / [−156, 105] |

S3 and S4 use the one-standard-error ranges of those estimates; S7 covers values beyond them. S7 uses each run's own limits, which are wider than the combined ones in §5.

| Result | S0, S1, S5, S6 | S2, S3 | S4, S7 |
|---|---|---|---|
| Base 5 | PASS, 15/15, 37 s | same | same |
| Bounded 5 | PASS, 15/15, 39–40 s | same | same |
| Restarts passing, base / bounded | 4 / 10 | 4 / 10 | 4 / 10 |
| Verdicts that change | none | none | none |
| Counts outside the published VW set | none | base 4: 5; base 6: 10 | base 4: 5 |
| Band endpoints | S0, S1 unchanged; S5, S6 split | split | split |

**Affected observations.** Samples before F1 (moved by a), restart 5's outage windows (moved by b), and the offset range used for every restart (through c).

**Status.** Only S0 reproduces an existing result directly. Every other row is conditional on its host value and on the assumptions in §8.

**Outside these scenarios.** Without the sleep assumption, a lower bound after F1 follows only under an additional assumption: that the VM clock did not run backward between shutdown and restart. It is then about −60 s (−60.134 s base, −60.177 s bounded, both from restart 10). That is too wide to be practically useful: it reaches far below the offsets at which some verdicts change. As a guide, base 6–12 and bounded 6, 7, 9, 10 and 12 keep their verdict down to at least −2000 ms (the search limit), bounded 8 to −687 ms and bounded 11 to −802 ms. Upward, all of them keep it as far as their own causal limit allows.

## 7. The earlier "unchanged" statement

**It remains correct as worded.** The published A3 result has 6,365,940 VW and 1,902,810 VM-3 evaluations with 0 changes, for the observed shifts ±10 ms under the V-only and H+V readings.

- It does **not** by itself cover unequal steps, apart from the V-only case (b = 0).
- For VW, this analysis extends it to unequal steps for restart 5 and for the split band.
- VM-3 was not recalculated in general. VM-3 also assumes a constant host clock between S and the next stop, which a host step in restart 5 would break. The restart 5 sweep covers its VM-3 offset range and shows no change in verdict or counts there.
- A3 §8 already says the band is not guaranteed if B0 fails. This analysis agrees and gives the split.

## 8. Assumptions and open points

Assumptions behind the conditional results:

1. The VM step at F1 is a single step of −68 to −46 ms between two scrapes, and scrape timing followed the VM's monotonic clock. If F1 was not a step of the VM wall clock, a is wrong.
2. V − H is constant before F1 and constant after it. Slow drift within either part is not modelled.
3. Outside F1, the host and VM clocks run at equal rates over the evaluated windows, and no sample from elsewhere carries a stamp inside them.
4. The host clock did not step backward inside the short intervals that set the band endpoints (rev5.5 §7.2).
5. Where marked, the sleep assumption.

Open points:

- **Amplitude of the host step**, and so whether B0 held at F1. The preserved evidence cannot settle this.
- **F2** (about +19 ms) falls after restart request 11. Applying the VM step there leaves the restart 11 results as published in both runs, over the VW band widened by 100 ms. The host change at F2 is unknown and may shift V − H again for restart 12. Restart 12 keeps its published verdict and counts over the full range allowed by its own bounds, which needs the sleep assumption.
- **Dependencies on other results.** The D60 verdicts shown are the VW column's own. AC and the public-API run were not touched.

## 9. Checks and files

- Evaluator with unequal steps: 180 comparisons per run (60 against the archived evaluator, 120 against A3's two readings), 0 mismatches. The sweep's shortcut was compared with direct evaluation at 300 random points per run, with no mismatch.
- The final script was run twice; JSON and log were byte-identical.
- During development, an early version of the script failed on a worker-argument bug and was stopped. It produced no results.

| File | Content |
|---|---|
| `vw_unequal_steps.py` | Script; standard library only, about 20 s |
| `vw_unequal_steps.json` | All results, including per-restart values for each scenario |
| `vw_unequal_steps.log.txt` | Output of the run |
| `FINAL_AUDIT.md` | Audit of this analysis. It describes this report before the corrections below |
| `independent_audit.py` | Script used for that audit |
| `SHA256SUMS` | Hashes of the other six files |

To repeat: `python3 -I -B vw_unequal_steps.py --repo ~/Desktop/devpulse --out NEW.json`

**Corrected after the audit (2026-12-27):** the wording of §1 item 5, the A3 comparison in §3 and the lower bound in §6. No calculation, script or result was changed.
