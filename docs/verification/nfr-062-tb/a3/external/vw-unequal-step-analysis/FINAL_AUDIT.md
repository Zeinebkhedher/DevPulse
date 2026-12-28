# Audit of the unequal host/VM clock-step analysis

2026-12-27. Read-only and offline. **A3 stays OPEN; rev5.5 stays PROPOSED / NOT APPROVED.** B0, H-C and H-X are not proven.

## 1. Result

**9 checks PASS and 1 FAILS (check 7).** No critical claim fails: every verdict, count and band endpoint in the analysis was reproduced. Check 7 fails on one sentence that claims too much. Two other statements in the report are also wrong (§3). None changes an A3 result.

**How independent this is.** I wrote both the analysis and this audit, so it is not a third-party review. The audit script is new code. It imports none of `a3_impact.py`, `m1_a1_a2_dec.py` or `vw_unequal_steps.py`, and reads the raw samples, trial logs and Collector logs directly. It does share the analysis's model of what a clock step does (report §3).

- **Against the frozen rules:** its evaluator matched the archived `ac14_eval.py` / `ac14_eval2.py` text, run verbatim in exact decimals, in 192 comparisons with 0 mismatches. 120 of these used unequal steps on restart 5.
- **Method:** it finds the exact points where a step's result can change, instead of sweeping cell by cell.

## 2. Checks

"Report" is `VW_UNEQUAL_STEP_ANALYSIS.md`, "JSON" is `vw_unequal_steps.json`, "script" is `vw_unequal_steps.py`. Evidence is under `docs/requirements/evidence/nfr-062-ac14-restart/`. a is the VM step, b the host change, c = a − b.

| # | Claim | Result | Source and calculation | Discrepancy | Impact on A3 |
|---|---|---|---|---|---|
| 1 | Restart 5 stays PASS, 15/15 | **PASS** | `raw_samples_{base,bounded}.json`, `trials_*.log`; JSON `restart5`. All 20,940,465 (base) and 24,990,489 (bounded) combinations covered: PASS, worst 1, 15/15, 0 healthy outage steps | None. The control also matches: first change at b = −19,534 / −26,592 ms, none up to +30,000 | Restart 5's VW result does not depend on the host step within ±1000 ms, under the model |
| 2 | ±1000 ms is hypothetical, not measured | **PASS** | Report §4: "a wide search range, not a measurement"; script `B_MAX` | The word "hypothetical" is used for the scenarios in §6, not for this range | None |
| 3 | −274 to +143 ms is correctly derived, sleep assumption explicit | **PASS** | Collector logs and trial logs; JSON `V_minus_H_bounds.joint`. c from −188.762 to +206.360, so b from −68 − 206.360 = −274.360 to −46 + 188.762 = +142.762 | −274 is rounded inward. Rounded outward, with rounding of S and T, it is −276 to +144. It also needs the other assumptions of report §8 and the same V − H in both runs | Still includes 0, an equal step and −110 ms, so it cannot decide B0 |
| 4 | Band endpoints before and after F1 | **PASS** | Collector and Docker stamps against S and T, in exact fractions; JSON `bounds`. All ten values equal | Numbers correct. The statement that no finite lower limit exists without the sleep assumption is wrong (§3, D2) | None on verdicts |
| 5 | Count changes for base 4 and base 6 | **PASS** | JSON `scenarios`. Base 4 goes from 4 to 5 for offsets above +67 ms; base 6 from 11 to 10 for offsets of −240 ms and below. Both FAIL throughout | The base 4 change needs base's own upper bound (+77.9). If both runs share one V − H, as in report §5, the limit is +62.8 and base 4 stays at 4 | None; both already reported in A3 for wider ranges |
| 6 | The band must be split after F1 | **PASS**, conditional | The base band takes its lower end from before F1 and its upper end from stop 6, after F1. The bounded band takes both ends from before F1. If c ≠ 0, neither is a valid single range for the run | It applies only if B0 fails at F1. The evidence does not show whether it did | Supports A3 §5.3: "If B0 fails, the VW band itself is not guaranteed" |
| 7 | Nothing generalized beyond the scenarios | **FAIL**, wording | Report §1 item 5 against JSON `scenarios` | "The results above do not depend on choosing a value" is too broad (§3, D1). The other conclusions are limited to the tested scenarios or stated assumptions | None on verdicts |
| 8 | The earlier A3 statement is accurately qualified | **PASS** | `A3_EVIDENCE_REPORT.md` §5.2 and `a3_impact.json` `summary`: 6,365,940 VW and 1,902,810 VM-3 evaluations, 0 changes; report §7 | Report §3 leaves out A3's tolerance result (§3, D3) | The A3 statement stands as worded |
| 9 | No VM-3 conclusion inferred from VW | **PASS** | Report §7 says VM-3 was not recalculated in general. Its one VM-3 remark comes from evaluating restart 5 directly over that offset range | That remark covers verdict and counts on an offset range. It is not a VM-3 result: VM-3 needs a constant host clock, which a host step breaks | VM-3 under unequal steps remains open |
| 10 | Scripts reproduce the baseline and scenarios | **PASS** | Original script rerun: JSON and log byte-identical. Audit script: VW baseline equal for 24 of 24 restarts, against both JSON and the published `a3_impact.json`; all 8 scenarios equal for all 12 restarts in both runs | None | Results are reproducible |

Also reproduced: restart 11 with the VM step at F2, restart 12 over its own range, and the "keeps its verdict down to" figures in report §6.

## 3. Errors found in the report

**D1. Report §1 item 5 claims too much (check 7).** It says the results do not depend on the host value.
- True for the restart 5 result and for all VW verdicts in the tested scenarios.
- Not true for the band or the counts. The band splits when c ≠ 0, and the base 4 and base 6 counts change only in some scenarios.

**D2. Report §6 is wrong that "no finite band after F1 can be given" without the sleep assumption.** rev5.5 §7 has a weaker bound, which only needs the VM clock not to run backward between shutdown and restart request.
- It gives a lower limit of −60.134 s (base) and −60.177 s (bounded), both from restart 10.
- The limit is finite but far too wide to help. Bounded 8 already changes verdict below −687 ms and bounded 11 below −802 ms.
- Without the sleep assumption, b is limited only to about −317 ms to +60.2 s.
- The report's −185 + c and −186 + c remain correct as expressions.

**D3. Report §3 is incomplete about what A3 tested.** It says A3 did not test host values other than b = a and b = 0. That is true of A3's step sweeps. But A3's tolerance (§5.3) lets the samples, S and the loop end move independently, and is at least 2000 ms for restart 5 in both runs. A3 therefore already covered unequal steps for the restart 5 **verdict**, on its offset ranges. The new analysis adds the counts and the split band.

**Smaller point.** Report §8 item 2 assumes V − H is constant after F1, while F2 may change it again before restart 12. The report says this under its open points. Restart 12 is therefore supported by its own bounds and the sleep assumption, not by the scenario table alone.

## 4. Not verifiable from the evidence

- That F1 was a step of the VM wall clock, which the choice of a relies on.
- The size of the host step, and whether B0 held at F1.
- That V − H was constant within each part, the sleep assumption, H-C and H-X.
- The weak host estimates (−38 ± 30, −55 ± 22, −84 to −137 ms). They match `HOST_CLOCK_ANALYSIS.md` §4 but were not derived again here.

## 5. Impact on A3

The A3 conclusions are unchanged. Under the stated model, unequal steps change no VW verdict in any tested scenario. The audit does not close A3. The three errors should be corrected before the report is relied on or quoted; no existing file was changed here.

## 6. Integrity

- The four files in `SHA256SUMS` match, and `SHA256SUMS` itself is unchanged (`18de2ebb27e9f055718ad423b37f8cea19be5c08cb28ddbea9d30cf194a9819c`). It does not list this audit file.
- The preserved logs, the host clock analysis and the 15 committed A3 checksums also match.
- Git: `main` at `7aa6d30`, working tree clean.
- The audit script was kept outside this folder, in temporary storage, because only this file was requested. SHA-256: `6a352451da0e5a30cfcc1131a172fbb109b075d9d98556e52e5e6e00b4f7b32e`.
