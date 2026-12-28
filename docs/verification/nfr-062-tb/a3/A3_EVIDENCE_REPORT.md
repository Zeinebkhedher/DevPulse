# A3 evidence report: do the archived clock stamps support or contradict H-C / H-X?

Status and limits
- **A3 remains OPEN.** This report neither closes it nor accepts its limitation.
- **rev5.5 remains PROPOSED / NOT APPROVED.** No rev5.6 is created or proposed here.
- Sections 4 and 5, NFR-062, D58, D60, the protocol, M0, M1 and the committed evidence are unchanged.
- Offline analysis: no Docker, experiment, TB pilot or network access. Every result in §3–§5 comes from committed evidence only, except statements labelled [X]. Statements labelled [X], and §11, use evidence or analysis from outside the archive.

Date: 2026-12-27; corrected the same day after a source review (§10 lists every change). Branch: `analysis/tb-a3-offline`, from `main` at `5ef2c083f684742d0e583762661d7df66568b935`.
"rev5.5" means `../PROTOCOL_TB_rev5_5_PROPOSED.md`; "V-only", "H+V" and other terms are defined in §2 and §5.

Numbers in §1–§9 are the **corrected** results. The first version's script and outputs are kept unchanged in `superseded/`; the entry-by-entry comparison is `results/a3_compare.log.txt`.
**The corrected impact analysis was generated exactly once. Its full output has not been independently reproduced** (§8, §10). A separate implementation later reproduced two parts of it: the VW baseline of all 24 base and bounded restarts, and the restart 5 verdicts and counts under both readings of §5.1 (§11). It did not cover AC, the tolerances, the public-API run or VM-3 in general, and was not a third-party review. For the public-API run, a second method that shares the committed single-step rule gave the same VW baseline for all 12 restarts; it is only a partly separate check. A later audit with re-coded rules, by the same author, also gave that baseline.

Statement labels: **[F]** verified fact (computed from hash-checked evidence); **[S]** assumption used; **[Hyp]** hypothesis, consistent with the evidence but not established; **[N/A]** evidence that does not exist in the archive; **[X]** evidence or analysis from outside the archive (§11).

## 1. Summary

| Question | Answer |
|---|---|
| Are the shifts real? | **Yes as shifts of the stamps [F].** The −58 ms shift was also measured in three bounded service logs that do not involve Prometheus; two base service logs show a compatible (shortened) delay but have no typical excess to compare it with. The +19/+20 ms shift appears in two Prometheus instances. The three public-API shifts (+16, +10, +13 ms) appear in one instance only. |
| Are they evidence about H-C or B0? | **In the archive, they bear on the two jointly, not on either one alone.** If the timers ran on the VM's monotonic clock [S], at least one of three things failed at the −58 ms event: B0, H-C, or equal rates of the host and VM monotonic clocks. The archive cannot say which. **Outside the archive [X]**, a host log shows a wall-clock adjustment inside the F1 gap. H-C therefore probably failed for base 5 and bounded 5. The size of the host step is unknown, so B0 at F1 is neither shown nor refuted (§11). |
| 7 or 6 restarts? | **6 restarts, 7 event-restart rows [F].** Public-API restart 2 contains two events and was counted twice. |
| Could the shifts change A1, A2 or VW results? | **VW and VM-3: no result changes under the shifts as modelled in §5.1.** That model does not cover unequal host and VM steps in general. For VW these were tested separately [X] (§11). Base and bounded: no verdict changes in any tested scenario, but the VW band splits at F1 if B0 fails, and the base 4 and base 6 counts can widen by one. Public-API: restart 11 fails in every tested scenario, but restart 5 can fail if V − H fell by about 159 ms or more during the run, and the evidence sets no useful limit on that variation. VM-3 was not generally recalculated for unequal steps. **AC: only three step sizes per event were tested, without S rounding.** At those sizes some pointwise results move and two restarts each gain one count combination, but no D60 outcome appears that was not already reported. A2: no VW or VM-3 effect as modelled; in AC only pointwise counts move at the tested sizes. |
| Is any result fragile? | **One VW verdict: bounded (historical) restart 2.** Its D60 FAIL is guaranteed only for displacements within ±40 ms. The next smallest VW tolerance is ±159 ms. Both hold only under the conditions in §5.3. |
| Recommendation | **Limitation acceptance possible**, as a project-owner decision, on the terms in §9. |

## 2. What A3 asks
- rev5.5 §14: "The VW passes and counts rest on H-C and H-X over each restart's whole evaluated real interval; nothing in the archive tests them."
- H = host wall clock, M = host monotonic clock, V = VM wall clock, h = H − M. M_v = VM monotonic clock (added here).
- **B0:** V − H is constant. **H-C:** h is constant on the interval. **H-X:** no sample taken outside the interval carries a stamp inside the window (rev5.5 §7.2, §7.6 R1).

What the archive can show is limited by this identity:

> V − M_v = (V − H) + (H − M) + (M − M_v)

- A change of V − M_v is what a timer inside the VM can reveal.
- B0 fixes the first term and H-C the second. The third, equal rates of the two monotonic clocks, is a separate assumption that rev5.5 does not state.
- So a change of V − M_v shows that **at least one** of the three terms changed. It does not show which one.

## 3. The shifts (`results/a3_clock_events.json`)

### 3.1 Detected events [F]
Prometheus stamps are 10 s apart to within ±8 ms, except at 7 gaps. "Level shift" compares the median scrape phase before and after (up to 10 scrapes each side); the two sets of phases do not overlap at any event.

| Event | Gap (Unix s, 1797…) | Run | Gap shift | Level shift |
|---|---|---|---|---|
| E1 | 362965.177 → 362975.193 | public-API | +16 ms | +14 ms |
| E2 | 362995.191 → 363005.201 | public-API | +10 ms | +9 ms |
| E3 | 364075.205 → 364085.218 | public-API | +13 ms | +13 ms |
| F1 | 359731.508 → 359741.450 | base | −58 ms | −58 ms |
| F1 | 359731.601 → 359741.545 | bounded | −56 ms | −60 ms |
| F2 | 360931.422 → 360941.441 | base | +19 ms | +18.5 ms |
| F2 | 360931.516 → 360941.536 | bounded | +20 ms | +18.5 ms |

- **The detection rule is post hoc.** The threshold (≥ 9 ms) was fixed after seeing the gaps. The set is the same for any threshold from 9 to 10 ms. At 8 ms, bounded gains one gap (−8 ms) that base does not share. At 11 ms, E2 drops out.
- **Slow drift [F].** Between F1 and F2 the phase also falls gradually, by about 22 ms per 1000 s in both base and bounded (26 ms in total). Public-API rises by 7–11 ms per 1000 s after E2. Within one restart this is a few ms, about the size of the scrape jitter.

### 3.2 Independent check of F1: the service logs [F]
The demo services log "retrying in N s" before each wait. The time to the next line should be N plus a small overhead (typically 3–4 ms; about 10 s + 7 ms for the "2 s" lines, which include the 10 s export interval).

| Service (bounded) | From → to (1797359…) | Wait | Observed excess | Typical excess | Implied step |
|---|---|---|---|---|---|
| order | 734.518 → 735.462 | 1 s | **−55.6 ms** | +3.8 ms | −59.4 ms |
| payment | 727.854 → 739.801 | 2 s + 10 s | −52.6 ms | +6.9 ms | −59.5 ms |
| inventory | 724.517 → 736.465 | 2 s + 10 s | −51.9 ms | +7.3 ms | −59.2 ms |

- A logged 1 s wait spans only 0.944 s of stamps. The payment and inventory waits on either side of it are normal, so the step lies between 734.518 and 735.462, a window of under one second.
- Base payment and inventory also show a negative excess (about −48 ms over 32 s + 10 s) on a wait spanning F1. No comparable wait exists there to set a typical excess, so these two logs are compatible with the step but do not measure it.
- **One look-alike was checked and rejected.** At 359549.2 the bounded order service has a +87 ms wait followed by a −40 ms one. That is one late log line: it starts positive, affects one service only, and neither Prometheus instance moves. F1 has no late line before it, appears in several services, and persists over the scrapes compared (10 on each side).
- F2 and E1–E3 have **no** such confirmation: no service was logging short waits at those times.

### 3.3 What the shifts mean

| Statement | Label |
|---|---|
| The stamps shifted by the amounts above, and each shift persisted across the scrapes compared: up to 10 on each side, and only 3 between E1 and E2. Persistence beyond those scrapes is not claimed | [F] |
| **P1:** Prometheus v3.4.0 schedules scrapes on a monotonic timer and stamps them with the wall clock | [S], not verified in the repository (`../sources/SOURCE_VERIFICATION.txt` covers the Collector, Go and Docker only) |
| **P2:** the services' waits run on a monotonic timer | [S], not verified in the repository |
| At F1 the VM wall clock stepped back about 59 ms against the VM monotonic clock | Follows from P1 or P2. Strongly supported: two unrelated timer implementations agree on size and time |
| The same reading for F2 | [Hyp], supported by two Prometheus instances |
| The same reading for E1–E3 | [Hyp], one instance only. As lasting *host* clock steps they are weakened [X]: the net host change over a bracket containing the run was −2.2 ms, while the VM phase rose by 49 ms. Changes that cancelled out inside the bracket are not excluded. A VM clock change alone is consistent with these figures but not established; a jump of the VM monotonic clock is not excluded (§11) |
| The host wall clock stepped at the same time by the same amount (B0 holds, H-C fails) | [Hyp]. A host adjustment inside the F1 gap is logged [X]; an equal amount is not established |
| The host and VM wall clocks both stepped, by different amounts (B0 and H-C both fail) | [Hyp]. Same evidence [X]; the size of the host step is unknown |
| Only the VM clock stepped, for example a correction against the host (H-C holds, B0 fails) | [Hyp], weakened at F1 by the logged host adjustment [X] |
| The VM monotonic clock jumped about 59 ms relative to the host's (B0 and H-C both hold) | [Hyp], weakened at F1 by the same entry [X] |

**Can the host stamps decide between these? No.** The archive has 12 host/VM time pairs per run at each of stop and restart, but the unknown command latency in them is larger and unstable. Across F1 the mean restart latency falls by 53 ms in base and rises by 77 ms in bounded. Both stacks share the same clocks, so these are latency changes, not a clock change.

**Correction to the earlier, unpublished gap analysis (2026-12-21).** It said B0 and exact H-C cannot both hold if P1 does. That also needs the third assumption, equal monotonic rates. It also placed "about −58/+20 ms" shifts in all listed restarts; the public-API shifts are +10 to +16 ms.

## 4. Reconciliation: 7 rows, 6 restarts [F]

| # | Restart | Event | Position relative to restart request T | Where it falls | Reported VW verdict |
|---|---|---|---|---|---|
| 1 | public-API 2 | E1 | T + 18.2 … T + 28.3 s | witness span and post-restart loop | PASS |
| 2 | **public-API 2** | E2 | T + 48.3 … T + 58.3 s | post-restart loop | (same restart) |
| 3 | public-API 8 | E3 | T + 63.9 … T + 74.0 s | post-restart loop | PASS |
| 4 | base 5 | F1 | T − 32.8 … T − 22.9 s | outage windows | PASS |
| 5 | base 11 | F2 | T + 21.9 … T + 31.9 s | witness span and post-restart loop | FAIL |
| 6 | bounded 5 | F1 | T − 30.0 … T − 20.0 s | outage windows | PASS |
| 7 | bounded 11 | F2 | T + 24.2 … T + 34.2 s | witness span and post-restart loop | PASS |

The earlier check printed these seven rows and its summary reported "7 restarts". The distinct restarts are the six it named. No seventh restart exists at this threshold.

- Five of the six are reported VW **passes**, which are the results that depend on H-C and H-X over the whole interval.
- **Six is a count of detected steps, not of all exposed restarts.** The drift in §3.1 also crosses base and bounded restarts 6–10, among others. It cannot be resolved restart by restart, so exact constancy is not shown for any of the 36. Host records outside the archive [X] agree: h changed between every pair of readings that spans a run, at times that are not known except for the adjustment at F1 (§11).
- F1 may also contradict a stated assumption elsewhere. If the VM wall clock did step back (the first three readings of §3.3), VM-1 to VM-3 are affected: they need V non-decreasing or V − M constant on [t_done, t_T], which contains F1 for base 5 and bounded 5. The VM-3 lower bound for those two restarts was therefore widened by 68 ms in §5. Neither restart is among the failures reported for VM-1 or VM-2.

## 5. Could the shifts change a reported result? (`results/a3_impact.json`)

Three different things are kept apart here:
- **observed timestamp shifts** (§3): facts about the stamps;
- **pointwise changes:** at one assumed clock offset, the evaluator gives a different count or verdict once a shift is applied;
- **actual verdict changes:** a reported result becomes wrong, because a restart takes a D60 outcome that was not reported for its range.

### 5.1 Method
- **Inputs are verified first.** Both scripts check their inputs against recorded SHA-256 values and stop on any mismatch, before calculating.
- An integer-millisecond version of the frozen rules was used. It gave **0 mismatches in 719 comparisons** with the archived evaluator (360 without shifts, 359 with random shifts up to ±1.5 s).
- Its baseline value sets equal M1's in **all 117 ranges** (39 each for VW, VM-3 and AC, counting restart 12 under both END cases), and its VW witness restarts equal M1's published sets.
- In VW and VM-3, offsets are swept piecewise: one evaluation per stretch on which the result is constant, counted for every 1 ms cell in it. This was checked cell by cell on 52,816 cells with 0 mismatches.
- Each event was applied as a step between two scrapes, under two readings: **V-only** (B0 fails, H-C holds; the host change is zero) and **H+V** (B0 holds, H-C fails, so S and the next stop move too; the host change equals the VM step). Other host changes were not part of this sweep. For the D60 verdict they are covered by η only within its conditions, which include an offset inside the range swept (§5.3). For VW counts, and for offsets outside that range, see §11. Under the fourth reading of §3.3 the wall-clock stamps are right and only the scrape timing moved, so the reported results need no correction.
- **VW and VM-3 step sizes:** every whole millisecond within ±10 ms of the observed value, together with the A1 rounding of S. Where two events are in reach, their sizes vary independently.
- **AC step sizes:** only the three sizes per event listed below, **without** S rounding, at the offsets where a result can change.

**AC step sizes tested (ms).** Each is an assumed clock step at that event. All events of a run take the same column together.

| Event | Observed − 10 | Observed | Observed + 10 |
|---|---|---|---|
| E1 (public-API) | +6 | +16 | +26 |
| E2 (public-API) | **0** | +10 | +20 |
| E3 (public-API) | +3 | +13 | +23 |
| F1 (base / bounded) | −68 / −66 | −58 / −56 | −48 / −46 |
| F2 (base / bounded) | +9 / +10 | +19 / +20 | +29 / +30 |

The lower value for E2 is **0 ms, so it does not test an E2 step**. E2 is therefore tested in AC at two non-zero sizes only.

### 5.2 Effect of the observed shifts

| Range | Cells or points evaluated | Pointwise | D60 | Limit-2 | Witness | New values | **Actual verdict changes, as tested** |
|---|---|---|---|---|---|---|---|
| **VW**, 6 affected restarts, band widened by 100 ms each side | 6,365,940 | 0 | 0 | 0 | 0 | 0 | **0** |
| **VM-3**, same restarts | 1,902,810 | 0 | 0 | 0 | 0 | 0 | **0** |
| **AC**, offsets down to −160 s | 1,169,112 | 50,849 | 138 | 222 | 38 | 87 | **0, at the three tested step sizes only** |

- **VW and VM-3:** the zeros apply to the shifts as modelled in §5.1. They do not by themselves cover unequal host and VM steps, apart from the V-only case. §11 reports those for VW in all three runs. VM-3 has not been generally recalculated for them.
- **AC:** the zero applies only to the tested step sizes. Other sizes, independent E1 and E2 sizes, S rounding and slow drift were not tested, so it does not show that AC verdicts are unaffected in general.
- For the **other 30 restarts**, no detected event touches their VW or VM-3 evaluated intervals.
- **A1:** its VW and VM-3 parts are unaffected under the modelled shifts; its AC part has the pointwise changes below.
- **A2** (restart 12, END counted or not): no event is in reach in VW and VM-3. In AC some counts move pointwise, with no change to D60, limit-2 or the reported value sets.
- AC rows count evaluated offsets, over both readings and both END cases. They are not a share of the offset range.

AC details (at the tested step sizes):
- **Public-API restart 3** has all 138 D60 changes and all 38 witness changes. PASS and FAIL were both already reported for it. One unreported count combination appears (FAIL, FAIL, worst 1, 15 within, 0 outage-healthy, 6 relapses) at offsets between −127.938 and −127.915 s.
- **Base restart 6** (H+V only) gains one unreported combination (FAIL, FAIL, 0, 15, 6, 17) at −160.000 to −159.965 s. It still fails at every tested offset.
- **Base 5 and bounded 5:** limit-2 flips at some offsets; D60 does not.
- M1's statement that no AC value set changes concerned S/T *rounding* and stands. It would not extend to these clock steps for public-API 3 and base 6.
- The claims "base 4, 6, 8, 9, 11, 12 fail at every tested offset" and the public-API restart 11 results are unaffected at the tested step sizes.

### 5.3 How large would a shift have to be?
- **At the observed positions:** single steps of 1 to 1000 ms in either direction, in either reading, give 0 changes of any kind (pointwise, D60, limit-2, witness, new values) in 17,436,000 VW cells.
- **Anywhere, any shape:** η is a displacement, relative to t_T, for which *no* pattern of clock steps, slewing or drift within ±η can change the D60 verdict. The pattern moves the samples, S and the loop end (the next stop, or END). η is a **guaranteed lower bound**: the true tolerance may be larger.

| Restart | VW verdict | η (VW), original → corrected | η (VM-3), original → corrected | Observed phase spread in its interval |
|---|---|---|---|---|
| **bounded 2** | FAIL | **40 ms**, unchanged | **0**, unchanged (verdict already varies with offset) | 4 ms |
| public-API 5 | PASS | 159 ms, unchanged | 235 → 998 ms | 6 ms |
| bounded 8 | PASS | 500 ms, unchanged | 524 ms, unchanged | 10 ms |
| bounded 11 (event) | PASS | 615 ms, unchanged | 634 ms, unchanged | 25 ms |
| base 12 | FAIL | 656 ms, unchanged | 512 ms, unchanged | 7 ms |
| public-API 11 (the D58 failure) | FAIL | 1069 ms, unchanged | 908 ms, unchanged | 4 ms |
| bounded 3 | PASS | 1494 ms, unchanged | 1503 → 1531 ms | 5 ms |
| public-API 3 | PASS | 1653 → 1877 ms | 1653 → ≥ 2000 ms | 7 ms |
| public-API 1 | PASS | 551 → ≥ 2000 ms | 551 → ≥ 2000 ms | 5 ms |
| public-API 2 (events) | PASS | 443 → ≥ 2000 ms | 443 → ≥ 2000 ms | 27 ms |
| base 4 | FAIL | 1363 → ≥ 2000 ms | 1363 → ≥ 2000 ms | 6 ms |
| base 7 | PASS | 1258 → ≥ 2000 ms | 1258 → ≥ 2000 ms | 9 ms |
| base 10 | FAIL | 850 → ≥ 2000 ms | 850 → ≥ 2000 ms | 7 ms |
| base 11 (event) | FAIL | 440 → ≥ 2000 ms | 440 → ≥ 2000 ms | 22 ms |
| bounded 5 (event) | PASS | 560 → ≥ 2000 ms | 560 → ≥ 2000 ms | 64 ms |
| bounded 7 | PASS | 1525 → ≥ 2000 ms | 1525 → ≥ 2000 ms | 9 ms |
| other 20, including base 5 and public-API 8 (events) | as reported | ≥ 2000 ms, unchanged | ≥ 2000 ms, unchanged | 4–64 ms |

- **Random test at η:** 108,000 random displacement patterns over the 72 ranges gave 0 verdict changes. 1,500 of them (bounded 2, VM-3) have η = 0 and test nothing.
- **Random test at 2η:** verdicts changed in all 14 ranges whose η is between 0 and the search limit (2,453 of 7,000 patterns). So the test can detect a change when one is possible.
- **Conditions on η:** it holds only for displacements within ±η relative to t_T, and only for offsets inside the range swept (the VW band widened as in M1 4.3, or the VM-3 range). It covers the D60 verdict only, **not** the counts, and excludes the ≤ 1 ms S rounding. It says nothing about larger displacements.
- "≥ 2000 ms" means the search limit was reached.
- "Phase spread" includes scrape jitter and measures V − M_v only. It is **not** a bound on h.
- **If B0 fails, the VW band itself is not guaranteed.** The band is derived assuming one constant V − H per run. Without B0 the true offset may lie outside it, where η (VW) gives no assurance. On the band widened by 100 ms, 35 of 36 verdicts are unchanged. Bounded 2 passes above +0.106 s. "Within limit" or "worst" ranges widen by one for base 3, 4, 6, 9 and 12 and public-API 11.
- **What replaces the band if B0 fails only at F1 [X].** The base and bounded bands each split into one range before F1 and one after it (§11). The published endpoints then no longer apply to the whole run. No verdict changes on the split ranges in any tested scenario; bounded 2 still fails, because its range ends at +62.8 ms.
- **For the public-API run, where B0 may have failed at E1–E3 [X],** see §11. The widened band above does not reach −1170 ms, the first offset at which restart 5 fails, so its unchanged verdict there is not an assurance if V − H fell by about 159 ms or more.

## 6. What can and cannot be established

| Without new measurements, the archive **can** establish | It **cannot** establish |
|---|---|
| The stamps shifted at the listed times, by the listed amounts | Whether the host wall clock stepped, slewed or stayed constant at any moment |
| Those shifts, as modelled in §5.1, do not change any VW or VM-3 result; in AC they add no D60 outcome at the three tested step sizes | Whether H-C or B0 is the one that failed at F1 |
| A displacement each VW D60 verdict is guaranteed to tolerate, under the conditions in §5.3 | That the real displacement of h stayed within that tolerance |
| Sample stamps never go backwards (smallest gap 9.942 s) | H-X in general. A host-clock step that the VM did not follow would leave no trace here |

This table describes the archive only. Evidence from outside it is in §11.

**Absent from the archived evidence [N/A]:** host monotonic readings at any instant; host clock-adjustment logs; VM clock-synchronization logs; the return time R of `docker compose stop`. **The logs kept by the host and by Docker Desktop were inspected afterwards [X].** Some host clock records and a power log for the run period survive. The Docker Desktop and VM logs from the runs do not, so no direct VM clock reading was found. §11 gives what the host records show. A new experiment could not supply readings from these runs; it would only show how such a host typically behaves.

**Still checkable offline, with network authorization:** P1 and P2, from the Prometheus v3.4.0 and Python/OpenTelemetry sources. This would firm up §3.3 but would not separate H-C from B0.

## 7. Missing acceptance criteria
The repository does not define these. None is proposed as a rule here.
1. **What closes A3.** rev5.5 §14 names two routes, analysis or explicit acceptance, without a criterion for either.
2. **Who may accept the limitation.** L6 was decided by the project owner; no rule covers A3.
3. **Whether exactness is required.** rev5.5 §7.2 requires h to be exactly constant and says no tolerance form is claimed. η in §5.3 is a computed property, not an approved tolerance.
4. **What size of h displacement is plausible**, and on what evidence. Host records [X] give a net change of −110.4 ms over the 968 s ending at F1. That is not the size of the step, which is unknown (§11). Over a bracket containing the public-API run the net change is −2.2 ms, which does not limit how far h moved in between.
5. **The scope of H-X over the whole evaluated interval.** §7.6 R1 defines it only for the witness interval.
6. **Whether counts need the same assurance as verdicts.** This now matters in practice: in some tested scenarios the base 4 and base 6 counts widen by one while their verdicts do not change (§11). The public-API restart 11 count can also reach 14 of 15 if V − H varied by about 70 ms or more; it still fails.

## 8. Limitations of this analysis
- The event threshold and the ±10 ms sweep were chosen after seeing the data.
- Steps smaller than the ±8 ms scrape jitter are not detected individually.
- A change of the VM's clock *rate* that moves V and M_v together is invisible to this method.
- In AC, only three step sizes per event were evaluated (observed, and observed ±10 ms, the same change for all events of a run). For those sizes, every combined shift of several events is covered. The lower size for E2 is 0 ms and tests no E2 step. S rounding was not applied. The AC statements hold for those sizes only.
- The slow drift was not simulated as such. For VW and VM-3 D60 verdicts, drift that stays within η is covered under the conditions in §5.3; bounded restart 2 in VM-3 has η = 0 and is not covered. Counts and AC are not covered.
- The amplitude sweep and η were computed for VW (and η for VM-3), not for AC.
- The host and Docker Desktop logs were inspected only after this analysis (§6, §11). No result in §3–§5 uses them, except statements labelled [X].
- The unequal-step analyses (§11) cover VW in all three runs. They do not cover AC and do not recalculate VM-3 in general. Slow drift was modelled for the public-API run only. The public-API analysis was audited with a second implementation by the same author, not by a third party.
- **The corrected impact analysis was run exactly once.** Its full output has not been independently reproduced; parts of it have (header, §11). The cross-checks in §5.1 ran inside that same run; they are not a reproduction.
- Run with Python 3.9.6 only.

## 9. Recommendation: limitation acceptance possible
Of the three outcomes requested, **limitation acceptance is possible**. This is a recommendation, not a decision: **A3 stays OPEN** until the project owner decides.

### 9.1 Technical findings
1. **H-C, H-X and B0 are unproven**, and the archived evidence cannot verify them. If P1 or P2 holds, F1 counts against assuming that B0, H-C and equal monotonic rates all hold exactly. A host log outside the archive [X] makes it probable (medium to high confidence) that H-C failed for base 5 and bounded 5. For the other 34 restarts H-C is neither shown nor refuted. H-X was not tested. B0 is neither shown nor refuted.
2. **VW and VM-3:** the observed shifts, as modelled in §5.1, change no result. For unequal steps at F1 [X], base 5 and bounded 5 stay PASS with 15 of 15 alignments in every tested scenario, and no other base or bounded VW verdict changes. Base 4 and base 6 counts can widen by one. In the public-API run [X], restart 11 fails in every tested scenario; restart 5 passes in all but one purely hypothetical scenario, where it passes or fails depending on the offset. VM-3 has not been generally recalculated for unequal steps.
3. **AC:** at the three tested step sizes per event, without S rounding, no unreported D60 outcome appears. Some counts, limit-2 results and witness values change pointwise, and two restarts gain an unreported count combination. Other step sizes are untested, and AC has no tolerance.
4. **Tolerance:** 35 of 36 VW D60 verdicts are unchanged by any displacement within ±159 ms relative to t_T. This assumes the offset lies in the VW band, excludes S rounding, and does not cover counts. If B0 fails, the band is not guaranteed; §11 gives ranges for a failure at F1 only and for the tested public-API scenarios. Public-API restart 5 is the pass most exposed to this: it can fail if V − H fell by about 159 ms or more during that run.
5. **Bounded restart 2 is the exception:** ±40 ms in VW and none in VM-3. It belongs to the historical experiment, which cannot establish D58.
6. **Nothing in the archive alone bounds the true displacement of h**, so it is not shown to be within any of these tolerances. Combining the Collector logs with added assumptions limits the net host change between S and T of restart 5 to between about −274 and +143 ms [X] (§11). This is conditional, applies to that interval only, and is not a measurement. For the public-API run, no useful limit on the variation of V − H follows without further assumptions.
7. Host clock readings are absent from the archived evidence. The host and Docker Desktop logs were inspected afterwards (§6) [X]. They gave a few host clock readings and one logged clock adjustment, but no VM clock reading. No remaining source is known that would give the size of that adjustment or test B0 directly for these runs.

### 9.2 Decisions for the project owner
1. Whether to accept the limitation. The host and Docker Desktop logs have since been inspected (§6), so inspecting them first is no longer an open choice. Two points bear on this decision. First, H-C probably failed for base 5 and bounded 5, so for the clock change at F1 those two passes would rest on the conditional robustness results (§5.3, §11), not on H-C. Second, if B0 does not hold, the public-API restart 5 pass needs V − H not to have fallen by about 159 ms or more, or the sleep assumption within the limits of §11.4. Neither is shown.
2. Whether the tolerances and their conditions are sufficient, including bounded restart 2 as a named exception and the untested AC step sizes.
3. Items 1–3 of §7: what closes A3, who may accept the limitation, and whether exactness is required.

### 9.3 What an acceptance would and would not mean
- It would record that the project proceeds with H-C, H-X and B0 **unproven**, and with H-C **probably false** for base 5 and bounded 5. It would **not** prove, verify or support any of them.
- It would need to state the findings in §9.1, including the exception and the AC limits.
- VW passes and counts would remain conditional on B0, H-C and H-X, and D58 would stay conditional, as rev5.5 §7 already says. For base 5 and bounded 5, where H-C probably failed, the VW pass would rest, for the clock change at F1, on the tested scenarios of §11; it would still need the other assumptions in §11.5. If B0 does not hold, the public-API restart 5 pass would need V − H not to have fallen by about 159 ms or more, or the sleep assumption within the limits of §11.4. The restart 11 failure behind D58 does not need B0, but it needs the assumptions V1–V7 listed in §11.5.
- Recording a decision in the protocol belongs to a future revision and is not done here.

## 10. Corrections after the source review
Two runs of the **first** version gave byte-identical output, so repetition could not reveal these points; reading the source did. The **corrected** version was run once, and its full output has not been independently reproduced (§8).
Between the two versions, **no baseline verdict changed, and no VW or VM-3 effect of the observed shifts changed.** The tolerances and the AC counts did change, as listed.

| # | Problem in the first version | Correction | Original → corrected result |
|---|---|---|---|
| 1 | In AC, offsets were built from each event's shift separately. Samples beyond both E1 and E2 move by the sum. | Every combined shift is used, and every offset where an anchor or an event's reach changes side | 786,496 → 1,169,112 points; pointwise 43,676 → 50,849; D60 130 → 138; limit-2 198 → 222; witness 38 → 38; new values 69 → 87. The same two new combinations; still no unreported D60 outcome |
| 2 | η was cut off whenever the next stop came within 2η of the loop end, although no verdict was at risk. The report also called η the "largest" tolerance. | The loop end is displaced by up to η and evaluated | 20 of 72 values raised, 0 lowered, 52 unchanged |
| 3 | For restart 12, η did not displace END | END is displaced by up to η, plus its truncation of under 1 s | Values unchanged. The 6 separate END rows are now covered by the 72 |
| 4 | η for VM-3 of base and bounded restart 5 used the range without the 68 ms extension of §4 | The extended range is used throughout | Base 5: ≥ 2000 ms, unchanged. Bounded 5: 560 → ≥ 2000 ms, because of correction 2 |
| 5 | The amplitude sweep recorded only the first change of three kinds, not pointwise changes | All changes are counted | 0 pointwise changes in 17,436,000 cells |
| – | The impact script did not verify its inputs | Both scripts verify all inputs before calculating | – |
| – | The report gave −127.915 s as the first offset of the new public-API 3 combination; that depended on evaluation order | The full offset range is reported | −127.938 to −127.915 s |

Checks that had existed only in temporary files are now in `scripts/a3_impact.py` (AC baseline, witness sets, loop end, amplitude counts, random tests), `scripts/a3_compare.py` and `scripts/a3_validate.py`.
The clock-event script gained only the input checks; its JSON and log are byte-identical to the first version.

A later documentation-only review narrowed the wording of §1, §3, §5, §6, §8, §9 and this section. No script, result or log was changed or rerun for it.

**Later evidence (2026-12-27 and 2026-12-28).** Host clock records and two unequal-step analyses were added on 2026-12-27, after this report was merged. The public-API analysis was audited on 2026-12-28 with a second implementation by the same author, which is not a third-party review. Together they changed the wording of the header, §1, §3.3, §4, §5–§10 and added §11. No script, result, log, verdict, count or tolerance in this package was changed. The folder `external/` was added with the later VW analyses and their audits.

## 11. Evidence from outside the archive [X]
These findings come from evidence that is not part of the archive. The raw logs and the host clock analysis are private and are not in the repository. The files used are identified by SHA-256 in 11.6. **They do not close A3.**

**What is public and what can be checked.** The VW analyses and their audits are in `external/`. With the committed evidence, a reader can rerun the VW calculations, except for one check in the public-API audit that needs a private host clock file. This reproduces the calculations; it does not verify the host evidence. The host clock readings are not published as data, although some figures derived from them appear in this report and in the audit files. Public readers cannot check:
- the logged adjustment at 18:35:31.915 UTC, and so the finding that H-C probably failed for base 5 and bounded 5;
- the net changes of h, −110.4 and −2.2 ms, against the private file they come from;
- that no host sleep was logged during the three runs;
- that the Docker Desktop and VM logs from the runs no longer exist.

Both audits are by the same author as the analyses. They are not independent third-party verification.

### 11.1 Host clock records
- macOS logged a host wall-clock adjustment at **18:35:31.915 UTC**, inside the F1 gap of both runs. The cause is not recorded.
- h changed by **−110.4 ms in total** between 18:19:23.832 and 18:35:31.915. This is a net change over 968 s, **not the size of the step**.
- **The size of the host step at F1 is unknown.** Three rough estimates disagree and none is a measurement.
- H-C therefore probably failed for base 5 and bounded 5 (medium to high confidence). H-X was not tested. B0 is neither shown nor refuted.
- No host record lies near F2. Over a bracket containing the whole public-API run, h changed by −2.2 ms net, while the VM phase rose by 49 ms. If the scrape timer ran on the VM's monotonic clock [S], and unless h moved and came back, B0 and equal monotonic rates did not both hold exactly in that run.
- No host sleep was logged during any of the three runs.

### 11.2 Unequal host and VM steps: restart 5, VW
- Tested: every whole-millisecond VM step from −68 to −46 ms combined with every host change from −1000 to +1000 ms. The host range is a search range, not a measurement.
- Base 5 and bounded 5 stay PASS, with 15 of 15 alignments within the limit, no healthy outage step and no relapse.
- This holds for the tested scenarios and the assumptions in 11.5. The tolerance in §5.3 had already covered the verdicts, but not the counts.

### 11.3 The base and bounded VW band if B0 fails at F1
The single band assumes one V − H for the run. If V − H changes at F1 by an unknown amount c and is constant on each side, the ranges are, in ms:

| | Base | Bounded |
|---|---|---|
| Published, whole run (needs B0) | [−185, +64.360] | [−186, +62.762] |
| Before F1 | [−185, +77.915] | [−186, +62.762] |
| After F1, with the sleep assumption | [−126, +64.360] | [−154, +102.653] |
| After F1, without it | lower limit −185 + c, with c unknown | lower limit −186 + c, with c unknown |

- *Sleep assumption*: the VM clock runs at the host's monotonic rate and `/bin/sleep` lasts at least the requested outage.
- Without it, a lower limit of about −60 s follows only if the VM clock did not run backward between shutdown and restart. That is too wide to be useful.
- With it, and with the same V − H in both runs, the net host change between S and T of restart 5 lies between about −274 and +143 ms. This includes zero, a step equal to the VM's, and −110 ms, so it cannot decide whether B0 held.

### 11.4 Verdicts and counts in the tested scenarios
**Base and bounded**
- **Verdicts:** none changes. Base passes 4 of 12 (1, 2, 5, 7) and bounded 10 of 12 (all but 2 and 10), as published.
- **Counts can vary by scenario:** base 4 from 4 to 4–5 alignments within the limit, and base 6 from 11 to 10–11. Both restarts still fail. §5.3 already reported both ranges for the band widened by 100 ms.
- **VM-3 has not been generally recalculated** for unequal steps. VM-3 also assumes a constant host clock from S to the next stop, which a host step in restart 5 would break.

**Public-API run.** Nothing here is taken from F1. The table gives V − H at the restart request, in ms. S2–S5 are at the observed step sizes; S6 and S7 show the full tested range. S1–S5 were also tested at ±10 ms.

| Scenario | Support | Restarts 1–2 | Restarts 3–8 | Restarts 9–12 |
|---|---|---|---|---|
| S0 published, B0 | Reference | [−1009, 102] | [−1009, 102] | [−1009, 102] |
| S1 equal host and VM steps, B0 | Hypothetical, weakened | [−1009, 102] | [−1009, 102] | [−1009, 102] |
| S2 VM step at E1 only | Hypothetical | [−1009, 86] | [−993, 102] | [−993, 102] |
| S3 VM step at E2 only | Hypothetical | [−1009, 92] | [−999, 102] | [−999, 102] |
| S4 VM step at E3 only | Hypothetical | [−1009, 89] | [−1009, 89] | [−996, 102] |
| S5 VM steps at E1, E2 and E3 | Consistent, not established | [−1009, 63] | [−983, 89] | [−970, 102] |
| S6 V − H follows the whole scrape phase, steps and drift | Consistent, not established | [−1018, 80.5] | [−993, 109] | [−976, 127] |
| S7a S5 plus an unknown host change up to 50 ms per event | Purely hypothetical | [−1009, 112] | [−1103, 110] | [−1150, 102] |
| S7b same, up to 100 ms | Purely hypothetical | [−1009, 112] | [−1203, 110] | [−1300, 102] |

- **Number of ranges:** S2, S3 and S4 give two different ranges; S5 to S7b give three.
- **S5 at the full ±10 ms:** [−1009, 93], [−1003, 99] and [−1000, 102].
- **S6** allows 9 ms either way for scrape jitter, but not at the start of the run. Allowing it there too lowers the three lower limits to −1027, −1002 and −985 ms, and no result changes. The upper limit of 127 ms is the audited value; the original analysis gives 122.5, which is too narrow for its own allowance. No result changes up to 127 ms.
- **S0 to S7a:** no verdict or count changes. 11 of 12 pass and restart 11 fails, with 12–13 of 15 alignments within the limit.
- **S7b:** restart 5 passes or fails depending on the offset (14 of 15 when it fails). Nothing else changes.
- **Without choosing a cause:** let D be the largest difference in V − H between any two moments of the run (B0 means D = 0). D was searched up to 2000 ms. D limits V − H, not the host clock itself, so the stop and next stop can move by more than D: by up to D + 56 ms if the VM clock follows the scrape phase. Moving them by D + 60 ms changed no result.
  - **Restart 5 (PASS)** can fail from D of about 159 ms. The frozen rules give FAIL at −1170 ms and PASS at −1169 ms. From the band limit of −1009 ms, −1170 ms is exactly 161 ms away; it is 159 ms from −1011 ms, the limit after a 2 ms allowance for the rounding of S and T. **Only a fall of V − H can cause this failure,** since restart 5 passes at every offset from −1169 ms up to its causal limit. A fall of that size makes a failure possible, not certain: V − H must also have been near its lowest possible value at the start.
  - **Restart 3 (PASS)** can fail from D of about 1877 ms.
  - **Restart 11 (FAIL)** has no verdict change up to 2000 ms **only if** windows are placed in elapsed time from the restart request and the VM clock follows the recorded scrape phase. If windows are placed on host wall readings instead, the FAIL is guaranteed only up to 1070 ms. At 1071 ms a counterexample exists: V − H rises by 1071 ms about 6 s after the request. It would also have to come back before the next stop. This case is purely hypothetical; nothing in the evidence suggests it.
  - The restart 11 count can reach 14 of 15 from D of about 70 ms.
  - The other nine restarts do not change.
- **The evidence sets no useful limit on D.** The −2.2 ms net host change compares two moments outside the run and says nothing about the time between them. If the VM clock did not run backward between shutdown and restart, each offset has a lower limit of −30 to −150 s, too wide to secure any of the 11 passes.
- **With the sleep assumption as well,** all 11 passes hold for D up to 2000 ms, and restart 11 still fails, with 13–14 alignments. This is conditional and is not a VM-3 result.
- **D58 stays conditional and unproven.** Restart 11 fails in every tested scenario, and at every whole-millisecond offset from −90.172 to +0.266 s. Its failure does not need B0. It does need the assumptions in 11.5, because it would pass at other offsets: from −158.826 s down to −160 s (the lowest tested), and from +1.175 to +11.178 s. Only unproven assumptions about the VM clock exclude these (rev5.5 §7).

### 11.5 Assumptions and limits
Base and bounded:
- F1 is a single step of the VM wall clock, scrape timing follows the VM's monotonic clock, and V − H is constant before F1 and constant after it. Slow drift is not modelled.
- Otherwise the host and VM clocks run at equal rates over the evaluated windows, and no sample from outside a window carries a stamp inside it.
- The host clock did not step backward in the short intervals that set the band endpoints.
- F2 may change V − H again before restart 12. Restart 12 is supported by its own range, which needs the sleep assumption.
- The audit of this analysis used separate code by the same author. It is not a third-party review.

Public-API:
- **The restart 11 failure needs all of rev5.5 §7.3, V1–V7.** None is proven:
  - V1: one VM clock for the Docker, Collector and Prometheus stamps.
  - V2: the VM clock did not run backward between shutdown and the restart request. This excludes offsets below −90.172 s, including the passing ones from −158.826 s down.
  - V3: the VM clock did not run backward between the restart request and Docker's stamp of the Collector start line. This excludes offsets above +0.266 s, including the passing ones from +1.175 s.
  - V4: the VM clock ran at the host's monotonic rate from T − 20 s to T + 30 s.
  - V5: causal order. Shutdown was logged before the stop command returned, that before T was read, and that before the Collector started.
  - V6: stamp semantics. Collector stamps are cut to 1 ms, and Docker stamps are not earlier than the log call.
  - V7: no sample from outside the V4 interval carries a stamp in that window.
- **The ranges need:** V − H changed only as each scenario says, and the host clock did not step backward in the short intervals that set the band endpoints.
- **S5 and S6 also need:** scrape timing follows the VM's monotonic clock, and the host and VM monotonic clocks run at the same rate.
- **All passes and counts also need:** no outside sample carries a stamp in any window used. This was not tested.
- The second calculation method shares the committed single-step rule. A later audit re-coded that rule and reproduced every verdict; it is by the same author and is not a third-party review. The analysis method was chosen after seeing the data.

All runs:
- AC was not analysed for unequal steps, and VM-3 was not generally recalculated.

### 11.6 Sources (SHA-256)
| File | SHA-256 |
|---|---|
| `HOST_CLOCK_ANALYSIS.md` | `2a7fe25e14043e1450123c72c69d2fb54f9d753e1aa4e3f638fa8e12ed12abc5` |
| `host_clock_analysis.json` | `88bb7853bf3b5972b4ec92823f05e9f9738191859e415df34e5a767d9f9d0083` |
| `VW_UNEQUAL_STEP_ANALYSIS.md` | `0e89b425e3809c54d56b4d9d6d824530b67b9159bf0dbc9f7658401337d536d0` |
| `vw_unequal_steps.json` | `41d2d537464016b0998a472e907c61a1a640220018966e35d7e701f3eb311016` |
| `PUBLIC_API_VW_ANALYSIS.md` (calls the scenarios S0–S7b above P0–P7b) | `74197abb4b55ee17e71faebb282c0c9d59cf88383cbae355b60c4bf8c95e444d` |
| `public_api_vw.json` | `50839df0943b754c7e8c9a324b6e3c606faa4d8287a8b52db64bb755b4ec4e44` |
| `PUBLIC_API_VW_AUDIT.md` | `98a647b927311e99b0f14b8602a90142ec4bb39017e2c1d3c767891ab989ed28` |
| `independent_results.json` (audit) | `1037d1ca8d13f773f088aa1bd0c063cd886a550f30e4014c28cc72cb7686dc06` |
| `FINAL_AUDIT.md` (describes `VW_UNEQUAL_STEP_ANALYSIS.md` before its wording was corrected) | `5cf28979ffee758020490da185bde9253a6887e4834194afc8d61cdb9b93779a` |
| `2026.12.15.asl` (raw power log; **private, not published**) | `0acf112ddc73cf5aa0a2897e09437707067964b126920f0ae23f3cca941d32ec` |
| `0000000000000121.timesync` (raw host clock file; **private, not published**) | `025fdd48256d92a5464d8fa1c60eb9c98a10bca31d79259b2e7bff86b7bdf367` |
| `unified_log_clock_events_2026-12-15.ndjson` (raw log entry; **private, not published**) | `da48e2120a44548723823746b28701c725036ba2107a425c90937be909a3ee05` |

`HOST_CLOCK_ANALYSIS.md`, `host_clock_analysis.json` and the three raw logs are private and not published. Their hashes prove nothing to a public reader. They only let a reviewer who is given the files confirm that they are the same ones. The other files are in `external/`.
