# M1: offline re-analysis of A1, A2 and B12 (NFR-062 TB rev5.5 review)

**Status: M1 analysis only. It approves nothing.**
- `../PROTOCOL_TB_rev5_5_PROPOSED.md` is unchanged and remains **PROPOSED / NOT APPROVED**.
- No rev5.6 is created here; a revision proposal is a separate, future milestone.
- **A3 (R1: H-C / H-X) remains open.**
- Section 4 (frozen v6), Section 5 (draft v12), NFR-062, D58, D60, Q35, the M0 folder, the committed evidence and the external review archives are unchanged.
- No Docker, experiment, TB pilot, network access, installation or implementation was used.

Date: 2026-12-18. Revised 2026-12-19 (inclusive lower φ_T range bound in the A1 passes; VW witness verifier). Branch: `analysis/tb-m1-offline`, from `main` at `db9121a3a7ae0c22cd006a95d76dfb6b87768508`.

## 1. Summary of conclusions

| Item | Conclusion |
|---|---|
| **A1** (rev5.5 §14; S/T rounding, §7.6 R3) | **No rev5.5-reported conclusions change, and no per-range outcome value set changes occur in AC, VM-3 or VW.** The per-range value sets are those of the historical evaluation (v6). The T-anchored witness statement of v8b (d) was re-evaluated on the widened VW range (`scripts/m1_vw_witness_check.py`): it holds there for exactly the original restart sets, and W implies a D60 FAIL for every loop end, hence for every continuous ε (§4.5). This, like every A1 conclusion, is conditional on the stated bound η < 0.5 ms (§4.1) and on the protocol's existing model assumptions (§8 items 1 and 2). VM-3 and VW: no evaluated pair changes at all. AC: at a fixed θ close to an S-anchored boundary, the outcome can change (pointwise changes, §4.5). 28,734 of 160,850 evaluated pairs change, all of them in the outage-healthy count. Of those, 96 also change the limit-2 verdict, at 16 S-anchored limit-2 transitions, and 12 of the 96 also change D60, at two S-anchored D60 transitions (public-API restart 2 at −123.486 s, base restart 2 at −132.524 s). These verdict changes shift existing transition boundaries by at most 1 ms + 2η. Neither the pointwise limit-2 changes nor the D60 changes introduce any new outcome into the reported value sets. |
| **A2** (rev5.5 §14; END truncation, §7.6 N1) | **Count changes only; no D60 verdict changes.** Only restart 12 of base and bounded, only in AC, only `worst` (+1) and `relapse` (+1). D60 and the limit-2 verdict are unchanged at every representative. VM-3 and VW: nothing changes. |
| **B12** (rev5.5 §12 (b) and (c)) | **Reproduced.** The audit chain v5 → v8c was regenerated offline from the committed evidence, using reconstructed scripts (R✓/R?) and two transcript-recovered scripts (K-T). All 10 outputs with a historical reference hash match it byte for byte. All 10 reference hashes were recorded in T1, and seven are also published in rev5.5 §7.4. The 46 checked rev5.5 claims hold against the regenerated outputs. The §5 simulation counts are reproduced by rerunning the reconstructed [R?] seeded simulation, which reads no evidence. Its stdout is byte-identical to the T1 quotation; this validates the script's behaviour, not the simulation model. The identified transcript-only material (§7) remains outside independent reproduction. |

## 2. Sources

All sources were opened read-only. Archive names are given without local paths.

| Source | Identification | Verified |
|---|---|---|
| Committed evidence `docs/requirements/evidence/nfr-062-ac14-restart/` | `MANIFEST.tsv` 565511be… | 43 OK, plus one README.md mismatch, before and after M1. The mismatch was verified against git history. `MANIFEST.tsv` is unchanged since commit 1f91eb0, and its README.md row (7715 bytes, d8ec53c6…) is exactly the README.md committed in 1f91eb0 (blob 3f1ff077…). The README was then revised as documentation in c9129e1 and ca85cf1 (now 151bfdfe…, 9413 bytes), as the evidence README itself states (line 77). No evidence file is affected |
| rev5.5 (M0 copy) | `../PROTOCOL_TB_rev5_5_PROPOSED.md` a7d4716a563d938ec8be2645fffeba0d14e254a22f10788d86a4a21362009641 | M0 `SHA256SUMS` 15/15 |
| Archive `TB_rev5_3_review_2026-12-18` | `INVENTORY.tsv`; `scratchpad_snapshot/recon/audit/audit_points_v8{,b,c}.py` | 32/32, read-only |
| Archive `TB_rev5_4_review_2026-12-18` | `MANIFEST_rev5_4_review.sha256`; `recovery/replay_root/` (offset_sweep, audit_recheck_v5, audit_exact_v6, audit_exact_v7, tb/r2_jump_verification); `recovery/RECOVERY_REGISTER.md` | 39/39, read-only |
| Archive `TB_rev5_5_review_2026-12-18` | `MANIFEST_rev5_5_review.sha256` | 13/13, read-only |
| Session transcript T1 | `14d49d68-3951-4621-bd44-1e317ed1718a.jsonl` fe1ea0ad6fbbc73b72a4c7dd1490fbf05635fd1220ac265b9cd8a00d13ec00cc; not published | unchanged |
| Interpreter | Python 3.9.6, the same build the 2026-12-17 runs used (T1); every script run with `-I` | — |

The hashes recorded on 2026-12-17, used for comparison, are as follows.
- v5, v6 and v7 JSON hashes are recorded in T1 at lines L1334, L1520 and L1648. They do not appear in rev5.5 §7.4 or in `UNAVAILABLE.md`.
- v8, v8b, v8c and verdict-point hashes are in rev5.5 §7.4 and in the rev5.3 archive's `UNAVAILABLE.md`, both of which copied them from T1.
- All 10 historical reference hashes were therefore recorded in T1. Seven (v8, v8b and v8c JSON and stdout, and the verdict points) are also published in rev5.5 §7.4. The v5, v6 and v7 references are published only in this report.

## 3. Provenance classes used in this folder

Every file is classified in `PROVENANCE.tsv`. A reconstruction or regeneration is never an original, and a matching hash shows equal bytes, not correctness or approval.

| Class | Meaning |
|---|---|
| **G-H** | Regenerated output, byte-identical to a SHA-256 recorded on 2026-12-17 (**historically hashed**) |
| **G-Q** | Regenerated output, byte-identical to the full text quoted in T1. No hash was ever recorded |
| **G-0** | Regenerated output with no historical hash and no quotation; deterministic, reproduced twice in M1 |
| **K-R✓ / K-R?** | Path-neutral copy of a **reconstructed** script (rev5.4 recovery register: R✓ = matching a hash recorded for the original, R? = no recorded hash). v6, v7: rev5.4 `recovery/replay_root/` (R✓); v8, v8b, v8c: rev5.3 archive snapshot (R✓); offset_sweep, audit_recheck_v5, r2_jump_verification: rev5.4 (R?). Only absolute path literals are replaced by tokens |
| **K-T** | Copy of a script **recovered verbatim from transcript T1**, with no historical hash (aggregate.py, v8b_verdict_points_extract.py); path tokens only |
| **N** | New file written in M1 (scripts, report, summaries, logs, M1 analysis results) |
| **N-gz** | gzip (`gzip -n -9`, no name or time stamp) of an N result. The SHA-256 of both the JSON and the .json.gz are in `results/a1a2/JSON_HASHES.tsv` |

## 4. A1: rounding of S and T

### 4.1 Definition audited
- `trials.sh:7–8` writes S and T as `f'{time.time():.3f}'`.
- rev5.5 (line 101 and §7.5 M2) states |δ| ≤ 0.5 ms, "rounded to the nearest ms". Strictly, `%.3f` rounds the double returned by `time.time()`, not the clock reading.
- So |δ| ≤ 0.5 ms + η, where η bounds the clock resolution plus the ns → double conversion error. It is of the order of a microsecond or less, and was **not measured**.
- Hence |ε| = |δT − δS| ≤ 1 ms + 2η, not "< 1 ms" as written in §7.6 R3.
- **All A1 conclusions are stated for any η < 0.5 ms.**

### 4.2 Why T rounding enters only through ε (AC, VM-3)
- θ_i := V(t_T) − T_i is defined against the recorded T_i (rev5.4 and rev5.5).
- A T-anchored window compares x − θ_i with T_i + c, i.e. x − V(t_T) with c. δT_i does not appear.
- A T-anchored breakpoint β = x − T_i − c depends only on the data.
- The scenario bounds A2, L (c_done − T) and A3 are derived against the recorded T_i (rev5.5 lines 105–111), so the AC and VM-3 ranges are exact in θ_i.
- Under the protocol's own constant-offset model on [t_S, t_T], the real stop lies at S_i + ε in θ_i coordinates. So the rounding of T acts only in three ways:
  - through ε on the outage windows, evaluated exhaustively below;
  - through nxt = S_{i+1}, which never binds: min(nxt − T − 75) is 0.471 s (public-API), 0.880 s (base) and 1.121 s (bounded);
  - through the outage-step set, which cannot change: T − S − 27 is at least 0.180 s from an integer.

The equivalence was also checked numerically with the frozen evaluator and T actually modified (`scripts/m1_a1_tcheck.py`):

  evaluator(T_i + τ, θ − τ) = evaluator(T_i, θ, S_i → S_i − τ)

- 25,930 evaluations, **0 failures**.
- They include the 8,650 stored first-pass changed pairs; the remaining points are 120 seeded random points per restart with τ = ±0.5 ms and ±1 ms.

Of the 34 verdict-changing points of §7.7, 33 are T-anchored and 1 is S-anchored: base restart 2, C, OBS, β = −132.524 s (`results/a1a2/verdict_points_anchor.tsv`).

### 4.3 VW
VW uses one θ_run per run. A restart's T-anchored windows then see φ_T = θ_run − δT_i, and its outage windows see φ_S = φ_T + ε. The evaluated φ_T range [L − 1 ms, min(U + 2 ms, A2_i)] contains every reachable value for η < 0.5 ms; its unperturbed value set was also evaluated piecewise. The A1 passes evaluated the evaluator outputs (verdicts, counts, value sets) on this widened range. The T-anchored witness W of v8b (d) was re-evaluated on it separately (§4.5, `scripts/m1_vw_witness_check.py`). The range adds cells above U in every run: one 1 ms cell for base and bounded (U off the lattice), and one 1 ms cell plus a sliver of width 2η of the next for public-API (U = +0.102 on the lattice) (§8 item 8).

### 4.4 Exhaustiveness
- Every window edge and every sample stamp lies on the 1 ms lattice. This was verified during the M1 review (0 of 641 sample stamps, 0 of 72 S/T values and 0 window edges off the lattice). For sample stamps, S and T it is also a published check: C2.2 of `scripts/m1_vw_witness_check.py` (§4.5). Window edges are S or T plus whole seconds, so they follow (§8 item 4). The T-part of the result is constant on each cell (t − 1 ms, t] of φ_T, and the outage part on each cell of φ_S. The two parts are separable: a function of the T-breakpoint interval and of the S-breakpoint interval.
- With |ε| ≤ 1 ms + 2η, the reachable pairs are (cell k, cell k + d) with d ∈ {−2, −1, 0, +1, +2}; |d| = 2 occurs only within 2η of a cell edge.
- A result can differ from the unperturbed one only if an S-anchored breakpoint separates the two cells. Every such pair was evaluated against its d = 0 reference.

Passes:
- **First pass** (`scripts/m1_a1_a2_dec.py`, d = ±1): 67,551 pairs.
- **Coverage pass** (`scripts/m1_a1_coverage.py`, d = ±1 and ±2): its ±1 pairs coincide with the first pass, set for set (the `first_pass_consistent` column of `results/a1a2/a1_pairs.tsv` is `yes` on all 117 rows), and it adds 93,299 pairs at d = ±2. These counts include the cell at the lower end point of each φ_T range (inclusive bound): 14 pairs in base restart 12 AC (both END cases), bounded restart 6 VM-3 and bounded restart 7 AC, 6 of them at d = ±1 and therefore also in the first pass. None of these 14 pairs changes the outcome.

### 4.5 Results (`results/a1a2/a1_totals.tsv`, `a1_pairs.tsv`, `a1_d60_flips.tsv`)

| Scenario | Pairs d = ±1 | Pairs d = ±2 | Changed d = ±1 / ±2 | D60 flips | Outcomes outside reported sets |
|---|---|---|---|---|---|
| AC (incl. restart 12 under both END cases) | 67,201 | 92,830 | 9,726 / 19,008 | 12 pairs at 2 transitions | 0 |
| VM-3 | 120 | 165 | 0 / 0 | 0 | 0 |
| VW (widened range) | 230 | 304 | 0 / 0 | 0 | 0 |
| **Total** | **67,551** | **93,299** | | | |

**Nature of the AC changes.** There are three distinct levels:
- **Pointwise changes at a fixed θ.** At a fixed θ within 1 ms + 2η of an S-anchored boundary, the rounding can change the outcome at that θ. 28,734 of the 160,850 evaluated pairs change. All of them change the outage-healthy count, and 28,638 change only that count. 96 pairs also change the limit-2 verdict, 6 at each of 16 S-anchored limit-2 transitions (15 distinct; public-API restart 12 appears under both END cases): base 1, 2, 3, 5, 7; bounded 2, 3, 7; public-API 1, 2, 3, 6, 7, 8, 12. rev5.5 reports no limit-2 verdict. 12 of those 96 pairs also change D60, at two transitions. This field breakdown is derived from `results/a1a2/m1_a1_coverage.json.gz` and is not in the summary tables.
- **Shifts in existing transition boundaries.** Each limit-2 or D60 change lies right at an existing transition, with the same six-pair pattern. It moves that transition by up to 1 ms + 2η and creates no new verdict: both outcomes were already reported for each of these restarts.
- **Unchanged conclusions and per-range value sets.** No pointwise change, including the limit-2 and D60 changes, introduces a new outcome into the reported value set of its range (`a1_pairs.tsv`, column `values_new_vs_reported`, 0 in all 117 rows). Apart from the §7.7 qualification for base restart 2 described below, no rev5.5 conclusion depends on the exact position of these transitions. That qualification concerns base restart 2's §7.7 float/decimal point at −132.524 s: its labels remain valid for the recorded inputs, but the true outcome at that θ is not decidable under rounding (below).

The two D60 transitions that move (AC only):
- **Public-API restart 2**, S-anchored transition FAIL → PASS at θ = −123.486 s. The possible transition zone in θ is (−123.487 − 2η, −123.485 + 2η]. rev5.5 does not state this transition, and no rev5.5 claim depends on it.
- **Base restart 2**, S-anchored transition FAIL → PASS at θ = −132.524 s, zone (−132.525 − 2η, −132.523 + 2η]. This is the S-anchored point of §7.7. Its float/decimal disagreement (about 10⁻¹⁴ s) is far below this rounding uncertainty, so the recorded inputs cannot decide it. Both labels stay documented and neither is changed.

Every other unperturbed D60 transition (56 of 58, `a1_d60_transitions.tsv`) is unchanged under A1.

**VW witness on the widened range** (`scripts/m1_vw_witness_check.py`, `results/a1a2/vw_witness_check.json`):
- **Witness.** W(i, φ) holds when some alignment ph has its first two steps (T + ph and T + ph + 15 s) both non-healthy (v8b (d), `chain_tokenized/audit_points_v8b.py` lines 63–66; rev5.5 line 118). It reads only T-anchored windows, so it depends on φ_T alone.
- **Domain.** [L − 1 ms, min(U + 2 ms, A2_i)]: public-API [−1.010, +0.104], base [−0.186, +0.066360427], bounded [−0.187, +0.064761679]. U + 2 ms binds for every restart; [L, U] equals the v8b (d) band exactly.
- **Result.** W holds at every point of the widened domain for exactly the original v8b (d) restart sets: public-API 11; base 3, 4, 6, 8, 9, 10, 11, 12; bounded 2, 10. Every other restart has no witness at any point, on the band or outside it. On [L, U] the three v8b (d) classes (every point, somewhere only, none) are reproduced exactly.
- **W implies D60 FAIL for every loop end.** For the witnessing alignment the loop processes a prefix of n steps, n = 0 … n_max, whatever the loop end min(nxt, T + 75 s) is. With n = 0 or 1 the alignment never recovers; with n ≥ 2, bad ≥ 2 > 1. A pass also needs out_healthy = 0 (`ac14_eval2.py` lines 26–41). ε, nxt and END enter only the loop end and the outage count, so the implication holds for every continuous ε under the stated model. All 234,837 cases (every witnessing cell, alignment and n) fail.
- **Kinds of evidence.**
  - Exhaustive computation: every 1 ms cell of each widened domain and the exact end points, including the off-lattice upper end, evaluated by the archived `ev()` in exact decimals and in IEEE floats and by an independent integer-millisecond evaluator, with full agreement; the witness sets; the lattice position of every sample stamp, S and T.
  - Mathematical proof: W is constant on each cell (t − 1 ms, t], because with integer-millisecond stamps and window edges W(φ) depends only on ⌈1000 φ⌉, so the cell enumeration is complete; and W implies D60 FAIL for every loop end, as above.
  - Structural source checks: the window rules of `ac14_eval.py` and the loop and pass rule of `ac14_eval2.py`, verbatim.
  - Integrity checks: the evidence `MANIFEST.tsv` against the hash recorded in rev5.5, the evidence files used against `MANIFEST.tsv`, `audit_points_v8b.json` against its historical hash, and the Collector start and signal counts and order.
  - Inherited, not tested: η < 0.5 ms; the VW band model (B0, the band conditions, the upper-end extension of rev5.5 §7.6 R2); for the real-time reading of W, H-C and H-X on the witnessing interval (rev5.5 §7.2).
- **Limitation.** Floating-point agreement is checked at the enumerated points only. The proof over the continuous domain applies to exact arithmetic.
- **Status: CONDITIONAL PASS.** The witness statement holds on the widened range, conditional on η < 0.5 ms, the VW band model and the clock assumptions, which remain inherited or unverified.

**A1 conclusion:** No rev5.5-reported conclusions change, and no per-range outcome value set changes occur in AC, VM-3 or VW. This is conditional on η < 0.5 ms and on the protocol's model assumptions (§8). In AC, outcomes at a fixed θ near S-anchored boundaries can change (outage-healthy count; limit-2 verdict at 16 transitions and D60 at 2). These verdict changes are shifts of existing transition boundaries by at most 1 ms + 2η, and no pointwise change, limit-2 and D60 included, introduces a new outcome into the reported value sets. The T-anchored witness statement of v8b (d) holds on the widened VW range for exactly the original restart sets (see "VW witness on the widened range" above).

## 5. A2: truncation of END (restart 12)

- `date +%s` truncates, so H(t_END) ∈ [END, END + 1).
- For restart 12 the loop end is min(END, T + 75). Only the alignment +0 s step at T + 60 can change.
- Both cases were evaluated exhaustively over every scenario range, at all piece midpoints and both range ends:
  - **END as recorded:** step not counted, the historical evaluation.
  - **END := T₁₂ + 75:** step counted; equivalent for every END ≥ T₁₂ + 75.
- Exact decimal [DEC] and the historical float evaluator [FLT] give identical value sets in every case.

Sources: `scripts/m1_a2_detail.py`, `results/a1a2/a2_summary.tsv`.

| Run, restart 12 | END − T₁₂ | Scenario | Counting the T+60 step changes | D60 |
|---|---|---|---|---|
| public-API | 75.189 s | AC, VM-3, VW | nothing (T + 75 binds either way) | unchanged |
| base | 74.281 s | **AC** [−160, +0.210401593] | `worst` +1 at 1,159 of 2,055 representatives and `relapse` +1 at 441. Changes lie within [−160, −44.276]. Worst set {0,2,3,4} → {0,2,3,4,5}; maximum relapse 45 → 46 | **unchanged at every representative** (FAIL in both cases) |
| base | | VM-3, VW | nothing (the step codes R6 throughout) | unchanged (FAIL) |
| bounded | 74.700 s | **AC** [−160, +0.160251512] | `worst` +1 at 1,297 of 2,372 and `relapse` +1 at 399, within [−160, −49.762]. Worst set {0–4} → {0–5}; maximum relapse 45 → 46 | **unchanged at every representative** (single transition at −4.762 in both cases) |
| bounded | | VM-3, VW | nothing (R6) | unchanged (PASS) |

**A2 conclusion:** count changes only (AC `worst` and `relapse`, base and bounded restart 12); **no D60 verdict changes** in any scenario.

Which case holds physically depends on two assumptions:
- `trials.sh` reads END after `docker compose start`, then `sleep 75`, then `date`. If `sleep 75` lasted at least 75 s on M, and H advanced at the monotonic rate up to t_END (H-C), then END − T₁₂ ≥ 75 s and the step is counted.
- **The VM-3 and VW results do not depend on this assumption**, since both cases give identical results there.

## 6. B12: reproducibility of rev5.5 §12 (b) and (c)

Method:
- The archived reconstructed scripts (R✓/R?) and the two transcript-recovered scripts (K-T) were copied, and absolute path literals replaced by `@SCRATCHPAD@` / `@EVIDENCE@/` (`scripts/tokenize_scripts_pub.py`; counts asserted; hashes in `scripts/tokenization.tsv`).
- `scripts/replay_chain.py` copies the evidence, checks its MANIFEST, substitutes the tokens, and runs each step with the same command and output capture as the original (T1).
- It has **one behavioural difference**: v5 imports only `aggregate.summary()`. `aggregate.py` runs a sweep at import time that reads the lost `theta.json`. That sweep only prints, and nothing reported depends on it.

| Output | Recorded hash | Result |
|---|---|---|
| `audit_recheck_v5.json` | 47034bc5… (T1 L1334) | **match** |
| `audit_exact_v6.json` | 913564fb… (T1 L1520) | **match** |
| `audit_exact_v7.json` | abbdbed9… (T1 L1648) | **match** |
| `audit_points_v8.json` / `.stdout` | c4d2f928… / 6ef4ca82… (§7.4) | **match** / **match** |
| `audit_points_v8b.json` / `.stdout` | 3cecaf9b… / 9d4dd27a… (§7.4) | **match** / **match** |
| `audit_points_v8b_verdict_points.txt` | 3bdf4f38… (§7.4, §7.7) | **match** |
| `audit_points_v8c.json` / `.stdout` | 1cd9ac23… / d95fa45f… (§7.4) | **match** / **match** |
| v6 and v7 stdout | never hashed | byte-identical to the full text quoted in T1 (G-Q) |
| v5 stdout | never hashed | differs by construction (no import-time sweep) (G-0) |
| §5 simulation stdout | never hashed | byte-identical to the T1 quotation (G-Q) |
| §5 simulation JSON | never hashed (originally L-) | regenerated (G-0) |

All 10 reference hashes in this table were recorded in T1. The seven marked §7.4 are also published in rev5.5.

Other B12 results:
- **Validated indirectly:** the v5 match validates the behaviour of the two [R?] scripts `offset_sweep.py` and `audit_recheck_v5.py`, and of the transcript-recovered `aggregate.summary()`. It does not prove those scripts' bytes equal the originals'.
- **Claims:** `scripts/claims_check.py` checks 46 rev5.5 claims against the regenerated outputs, and **46/46 hold** (`results/chain/claims_check.stdout`). They cover:
  - every §7 table cell (AC, AC-T, VM-1, VM-2, VM-3, VW), the invariant and the v6 fidelity statement;
  - the counts 171,247, 1,123, 1,089 / 34 (per run and restart), 320,500 and 20,664;
  - the public-API, base and bounded restart 11 details, the five public-API points, and v8c's 287 / 278;
  - base restart 11 at −143.116, the float tie −158.82599985599518, the 9,617 witness points, v8b (d) and θ = 0.
- **§5 simulation:** the counts (V-M F1 0, F2 0, F2s 59,949, F0 49,918; V-W F1 49,626, F2 4, F2s 59,194, F0 113) are reproduced by rerunning the reconstructed [R?] seeded simulation `r2_jump_verification.py`. It reads no evidence. Its stdout is byte-identical to the T1 quotation; this validates the script's behaviour, not the simulation model.
- **Reproduction runs:** the chain was regenerated three times, with identical outputs each time:
  - from the first set of copies;
  - from a clean copy of the archives with the two transcript-recovered scripts re-extracted from T1 and the evidence taken from `git archive HEAD`;
  - from this published folder.

**B12 conclusion:** §12 (b) is now reproduced. The §12 (c) items "§7 table cells" and the five counts are now independently reproduced from [A], using reconstructed scripts (R✓/R?) and two transcript-recovered scripts (K-T). The §12 (c) item "the §5 simulation counts" is reproduced by rerunning the reconstructed [R?] seeded simulation (no evidence input). Its stdout is byte-identical to the T1 quotation; this validates the script's behaviour, not the simulation model. The transcript-only material in §7 remains [T].

## 7. Unrecoverable evidence and transcript-only material

**Lost, not reconstructed and not invented:**
- `theta.json` (L-). It is read only by `aggregate.py` at import time and by `offset_sweep.py`'s `__main__` block, and nothing reported uses it.
- The original v5 stdout (never hashed).
- `audit_points_v8.failed_run1.stdout` (L, f2d6a99b…; a failed first run of an earlier v8 version).
- The 2026-12-17 manifests `MANIFEST_rev4/5/5_1/5_2.sha256` and `MANIFEST_audit_v5_v6/v7/v8/v8b/v8c.sha256` (L).
- The original §5 simulation JSON (L-).
- The original scratchpad itself.

**Transcript-recovered, without a historical hash (K-T):**
- `aggregate.py`: T1 L218, a Write that was never edited, 2,545 bytes. It is a v5 dependency **omitted from the rev5.4 recovery register and from rev5.5 §12 (b)**. Its bytes cannot be verified; only `summary()` is exercised.
- `v8b_verdict_points_extract.py`: a T1 L1827 heredoc; its output matches the recorded hash.

**Still transcript-only [T]** (rev5.5 §12 (c)), outside independent reproduction:
- the §8 pilot figures;
- the pilot and validation findings;
- the rev3 §4 source facts;
- the image IDs and package versions;
- all approvals.

The §12 (a) items were re-derived on 2026-12-18 and printed only. Those that the regenerated outputs contain are among the 46 checked claims; the rest are not re-asserted here.

## 8. Assumptions and limitations
1. **η < 0.5 ms** (§4.1). It was not measured. The conclusions hold for any value below 0.5 ms.
2. **A1 quantifies only the rounding of the recorded S and T, within the protocol's model.** The outage windows need h constant on [t_S, t_Snext] (rev5.5, lines 115–116). VW also relies on the band assumptions (H-C from t_UP onwards, B0) and on **H-C / H-X over each restart's evaluated interval, which is the open item A3**. M1 neither tests nor relaxes any of these.
3. **A2's counted case** assumes `sleep 75` ≥ 75 s on M and H-C up to t_END. The VM-3 and VW results are identical in both cases, so they do not depend on it.
4. **Lattice and separability:** exhaustiveness rests on every edge and stamp lying on the 1 ms lattice. This was verified during the M1 review, by an in-memory check of the evidence. For sample stamps, S and T it is also published as check C2.2 of `scripts/m1_vw_witness_check.py` (§4.5); window edges are S or T plus whole seconds, so they lie on the lattice too. Non-lattice range ends (A2_i, U) are evaluated as range ends.
5. **Evaluator:** the evaluator code is the frozen `ac14_eval.py` / `ac14_eval2.py`, run unchanged. The public-API copies serve all three runs, as in the original analysis (rev5.5 §7.5 L4).
6. **Reproduction environment:** reproduction was verified with Python 3.9.6 only. Other interpreter versions may format floats or JSON differently.
7. **What a matching hash shows:** equal bytes, not correctness. Behavioural validation of [R?] and K-T scripts is indirect.
8. **VW witness on the widened range:** verified by `scripts/m1_vw_witness_check.py` (§4.5). The T-anchored witness statement of v8b (d) / §7.2 ("W at every evaluated point of each VW band") holds at every point of the widened VW φ_T range for exactly the original restart sets, and W implies a D60 FAIL for every loop end. The widened range adds cells above U in every run (one 1 ms cell for base and bounded, U off the lattice; one 1 ms cell plus a sliver of width 2η of the next for public-API, U = +0.102 on the lattice); all are covered. This is conditional on items 1 and 2 (η < 0.5 ms; the VW band model, H-C and H-X), which the verifier lists but does not test. Floating-point agreement is checked only at the enumerated points; the proof over the continuous domain applies to exact arithmetic. rev5.5 §7.5 M2 already qualifies results within 0.5 ms of a band edge.

## 9. Historical float [FLT-H] and exact decimal [DEC] kept separate
- [FLT-H] results are the regenerated v5–v8c outputs in `results/chain/`. They are byte-identical to the 2026-12-17 records where hashed, and none was adjusted.
- [DEC] results are the separate M1 files in `results/a1a2/`.
- The [DEC] unperturbed value sets equal the v6 [FLT-H] value sets for all 108 restart/scenario combinations (`checks.tsv`).
- A2 was computed in both systems.
- The 34 float/decimal verdict points keep both labels; at each, float(β) takes the value of the interval above (re-checked by `claims_check.py`).

## 10. Documentation findings for the future revision milestone (not applied; rev5.5 unchanged)
1. Line 101 and §7.5 M2 state |δ| ≤ 0.5 ms; it should be 0.5 ms + η. §7.6 R3 states |δT − δS| < 1 ms; it should be ≤ 1 ms + 2η.
2. §7.5 M2, "VW results are not re-verified for δ ≠ 0": VW verdicts, counts and value sets are now verified, with no change (for η < 0.5 ms). The T-anchored witness statement of v8b (d) is now verified on the widened range too, which adds cells above U in every run (one 1 ms cell for base and bounded, U off the lattice; one 1 ms cell plus a sliver of width 2η of the next for public-API, U = +0.102 on the lattice). It holds there for exactly the original restart sets (§4.5, §8 item 8), under the inherited assumptions of §8 items 1 and 2.
3. §14 A1 can be marked analysed (no rev5.5-reported conclusions change, and no per-range outcome value set changes occur; §8 item 8), and §14 A2 analysed (count-only changes in AC).
4. §12 (b) and (c) and §7.4: the chain is regenerated and hash-matched. The §5 simulation stdout matches the T1 quotation (behaviour of the [R?] script only; no hash was ever recorded). The v5/v6/v7 JSON hashes recorded in T1 should be listed.
5. The rev5.4 recovery register and §12 (b) omit `aggregate.py`.
6. The public-API restart 2 AC transition at −123.486 s is not stated. Base restart 2's −132.524 s point lies within the rounding uncertainty.
7. For base and bounded restart 12, AC counts (`worst`, `relapse`) depend on the END case.
8. Under S/T rounding, 16 S-anchored AC limit-2 transitions and 2 D60 transitions are located only to within 1 ms + 2η. rev5.5 states none of them, except base restart 2's §7.7 point.

## 11. Recommended next steps
1. Review of this folder, and of the M1 pull request once authorized.
2. A separate milestone for a rev5.6 proposal covering §10 (PROPOSED, not approved).
3. A decision on A3: an analysis, or an explicit acceptance of the limitation.
4. D4 (branch protection) and every TB execution blocker of rev5.5 §13 remain as they are.

## 12. Reproduction
See `README.md`. Every command is offline and read-only on its inputs, writes only new files, and uses `python3 -I -B`.
