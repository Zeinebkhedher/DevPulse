# Public-API run: the VW band and D58 without B0

DevPulse NFR-062, item A3. Offline analysis, 2026-12-27. A3 stays OPEN and rev5.5 stays PROPOSED / NOT APPROVED.
B0, H-C, H-X and the sleep assumption are not proven here. Where a result needs one of them, it says so.

## 1. Answer

1. **The D58 restart (restart 11) stays FAIL in every scenario**, including every case tested without B0. So the VW result behind "D58 is not satisfied" does not depend on B0. It is still conditional on the VM-clock assumptions in §7.
2. **The single VW band does depend on B0.** Without it, the published [−1009, +102] ms is not valid for the whole run, and its limits shift by however much V − H changed.
3. **In the two scenarios that fit the evidence best, no verdict or count changes** (P5 and P6 in §5). The result stays 11 of 12, and restart 11 stays at 12–13 of 15 alignments.
4. **The 11 passes are less secure than the failure.** Restart 5 is the weak point: it can fail if V − H varied by about 159 ms or more during the run.
5. **The evidence gives no useful limit on how much V − H varied** unless something is assumed. The net host change of −2.2 ms is not such a limit (§6).

## 2. Baseline

| | Published | Reconstructed |
|---|---|---|
| VW band | [−1.009, +0.102] s | identical |
| Lower limit from | first Collector start | same |
| Upper limit from | stop 9 (Collector stamp + 1 ms) | same |
| Verdicts | 11 of 12; restart 11 fails | same |
| Restart 11 | worst 2, 12–13 within the limit | same |
| Restarts equal to M1 and to the published A3 baseline | – | 12 of 12 |

The committed evaluator was loaded unchanged, with its own input checks. A second method, written for this analysis, gave the same baseline. It takes the rule for a single step from the committed code, so it is not fully separate.

**D58:** the README of the archived evidence concludes that the configuration does not satisfy AC14 under D60, so D58 is not satisfied, because of restart 11. One failing restart is enough.

## 3. What the published calculation assumes

| Assumption | Where it enters |
|---|---|
| **B0**: V − H is the same all run | One offset for 12 restarts. The lower limit comes from the start of the run and the upper limit from stop 9, after all three events |
| **H-C**: the host wall clock runs at the monotonic rate | Outage windows (placed from S), the next stop, and window lengths |
| **H-X**: no outside sample carries a stamp in a window | All passes and counts |
| Host clock not running backward in short intervals | The limits themselves |

The published VW band does not use the sleep assumption.

## 4. The three events

Nothing here is taken from F1. F1 was one backward step during an outage, with a host adjustment logged beside it. E1–E3 are forward shifts, none falls in an outage, and no host adjustment is logged near them.

| | E1 | E2 | E3 |
|---|---|---|---|
| Shift between scrapes | +16 ms | +10 ms | +13 ms |
| Change in level (A3 §3.1) | +14 ms | +9 ms | +13 ms |
| Seen in | one Prometheus instance | same | same |
| Falls after | restart request 2 | restart request 2 | restart request 8 |
| Before the next stop | yes | yes | yes |
| Host clock record near it | none | none | none |
| Restarts whose offset it can change | 3–12 | 3–12 | 9–12 |

**Consequences of the timing:**
- Each event moves later samples in its own restart (2 or 8).
- A host step at an event cannot move that restart's outage windows, because both S and T came earlier.
- E1 and E2 have no stop or restart request between them, so the logs cannot separate their effect on the band.

**What the evidence says about the cause:**

| Reading | Status |
|---|---|
| VM clock moved, host clock did not | **Consistent** with a net host change of −2.2 ms while the scrape phase rose about 49 ms. Not established |
| Host and VM moved by the same amount (B0 holds) | **Weakened** by the same figures. Not excluded: the host could have moved and come back |
| The VM's monotonic clock moved (B0 can hold) | **Not excluded.** The wall stamps are then right and the published results need no correction |
| Host and VM moved by different, non-zero amounts | **Purely hypothetical.** No evidence for any amount |

## 5. Scenarios

Each step is tested at its observed size and at ±10 ms, as in A3. Offsets are V − H at the restart request, in ms. The evaluated ranges have 2 ms added for the rounding of S and T.

| Scenario | Support | Restarts 1–2 | Restarts 3–8 | Restarts 9–12 |
|---|---|---|---|---|
| **P0** published | Reference | [−1009, 102] | [−1009, 102] | [−1009, 102] |
| **P1** equal host and VM steps | Hypothetical, weakened | unchanged | unchanged | unchanged |
| **P2** VM step at E1 only | Hypothetical | [−1009, 86] | [−993, 102] | [−993, 102] |
| **P3** VM step at E2 only | Hypothetical | [−1009, 92] | [−999, 102] | [−999, 102] |
| **P4** VM step at E3 only | Hypothetical | [−1009, 89] | [−1009, 89] | [−996, 102] |
| **P5** VM steps at E1, E2 and E3 | Consistent, not established | [−1009, 63] | [−983, 89] | [−970, 102] |
| **P6** V − H follows the whole scrape phase, steps and drift | Consistent, not established | [−1018, 80.5] | [−993, 109] | [−976, 122.5] |
| **P7a** P5 plus an unknown host change up to 50 ms per event | Purely hypothetical | [−1009, 112] | [−1103, 110] | [−1150, 102] |
| **P7b** same, up to 100 ms | Purely hypothetical | [−1009, 112] | [−1203, 110] | [−1300, 102] |

P2–P5 show the band at the observed step sizes. P6 includes 9 ms either way for scrape jitter. P6 and P7 show the full tested range.

| Scenario | Verdicts | Restart 11 | Counts outside the published set |
|---|---|---|---|
| P0 | 11 of 12 pass | FAIL, worst 2, 12–13 | – |
| P1 | same | same | none |
| P2, P3, P4 | same | same | none |
| P5, P6 | same | same | none |
| P7a | same | same | none |
| P7b | 10 always pass; **restart 5 passes or fails, depending on the offset** | same | restart 5: worst 2, 14 of 15 |

**Do the band limits change?** Not under B0 (P0, P1). In every other scenario the single band becomes three ranges, one for each group of restarts.

## 6. Without choosing a cause

Let **D** be the largest difference in V − H between any two moments of the run. B0 means D = 0. D covers steps, drift and any mix of the two. The band is then [−1009 − D, 102 + D] ms, cut off by each restart's own causal upper limit. Outage windows and the next stop may also move by up to D.

**Smallest D at which anything changes** (searched to 2000 ms, including the 2 ms for rounding):

| Restart | Verdict changes at | Count changes at |
|---|---|---|
| **5** (PASS) | **about 159 ms** | about 159 ms |
| 3 (PASS) | about 1877 ms | about 1877 ms |
| **11** (FAIL, D58) | **no change up to 2000 ms** | about 70 ms (14 of 15) |
| other nine | no change up to 2000 ms | no change up to 2000 ms |

- The values for restarts 5 and 3 equal A3's published tolerances (159 and 1877 ms), which were found another way. For restart 11, A3 gives 1069 ms because it lets each sample move separately.
- P5 has a D of about 39 ms and P6 about 49 ms plus jitter, both well below 159 ms.

**Is D limited by the evidence? No.**
- The host records give h at two moments only, before and after the run. They say nothing about how far it moved in between.
- **If the VM clock never ran backward between shutdown and restart**, each restart has its own lower limit: minus its outage length, from −30 s to −150 s. This is finite but useless for the passes. Each of the 11 has an offset inside its range at which it fails, between −1.17 s (restart 5) and −11.9 s (restart 6).
- **With the sleep assumption** as well, each restart's offset lies between about −0.18 and +0.26 s. All 11 passes then hold for any D up to 2000 ms, and restart 11 fails with 13–14 alignments. This is conditional and is **not** a VM-3 result.

**Restart 11 needs less than the passes do.** At every whole-millisecond offset from −90.172 to +0.266 s, its first two steps (T and T + 15 s) are both unhealthy, so it fails wherever the outage windows and next stop lie. The last event is 474 s before its restart request, so none touches its windows. This agrees with the T-anchored proof in rev5.5 §7.3, which uses no host clock assumption.

## 7. What the results depend on

- **For restart 11's failure:** the VM clock ran at the monotonic rate from T − 20 s to T + 30 s, did not run backward between shutdown and restart, and no outside sample carries a stamp in that window. None is proven.
- **For the VW ranges in §5:** V − H changed only as each scenario says, and the short-interval condition in §3 holds.
- **For P5 and P6:** scrape timing follows the VM's monotonic clock, and the host and VM monotonic clocks run at the same rate.
- **For passes and counts:** also that no outside sample carries a stamp in any window used. The model does not test this.

Not covered: AC, VM-3, the base and bounded runs, and changes in V − H above 2000 ms (except for restart 11, as above).

## 8. Comparison with A3

| A3 statement | Effect |
|---|---|
| §5.2: no VW change under the modelled shifts | **Unchanged.** P1 and P5 agree for this run |
| §5.3: 159 ms tolerance of public-API 5 | **Unchanged, and explained.** It is the distance from the lower band limit to an offset at which restart 5 fails |
| §5.3: the band is not guaranteed if B0 fails | **Confirmed** for this run; §5 gives the ranges |
| §5.3: public-API 11 widens by one count | **Confirmed.** It reaches 14 at +175 ms, or +174 ms with drift modelled |
| rev5.5 §7: D58 is conditional, not proven | **Unchanged** |

### Changes to the documentation proposal
`A3_DOCUMENTATION_IMPACT_PROPOSAL.md` was not edited. If this analysis is accepted, these parts of it need new wording:

| Place | Proposed wording |
|---|---|
| P10, last sentence | "For the public-API run, where B0 may have failed at E1–E3, see §11." |
| P13, second bullet | "The unequal-step analyses (§11) cover VW in all three runs. They do not cover AC and do not recalculate VM-3 in general. Slow drift was modelled for the public-API run only." |
| §11.4, new bullet | "**Public-API run:** if V − H followed the VM's measured shifts, the band splits into three ranges and no verdict or count changes. Without choosing a cause, restart 11 (D58) stays FAIL, while restart 5 can fail if V − H varied by about 159 ms or more. The evidence sets no useful limit on that variation without further assumptions." |
| §11.5, fifth bullet | "AC was not analysed for unequal steps." |
| §11.6 | Add the hashes of this folder's report and JSON |
| G5 | Mark as done, and replace it with: "No useful limit on the variation of V − H in the public-API run, so the restart 5 pass is conditional" |

**A3 should stay OPEN.** This closes the analysis gap for the public-API run. It does not prove B0, H-C or H-X.

## 9. Checks and files

- **Frozen rules:** the second method matched the committed evaluators in 198 comparisons: 78 against the frozen rules, with steps and moved stops, and 120 against A3's own shift model.
- **Change points:** the frozen rules confirm those for restarts 3, 5 and 11. They also give FAIL at all 152 offsets checked across restart 11's range.
- **Repeat run:** two final runs were byte-identical.
- **Fixed during development:** one check first tested restart 11's count change at the drift value (+174 ms) without modelling drift. No scenario result changed.
- The method was chosen after seeing the data, and it has had no separate review.

| File | Content |
|---|---|
| `public_api_vw.py` | Script; standard library only, under a minute |
| `public_api_vw.json` | All results |
| `public_api_vw.log.txt` | Output of the run |
| `SHA256SUMS` | Hashes of the other four files |

To repeat: `python3 -I -B public_api_vw.py --repo ~/Desktop/devpulse --out NEW.json`
