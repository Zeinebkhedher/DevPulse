# TB protocol, revision 5.5 — PROPOSED (for review; not approved; TB not started; not executable, see §13)
Changes from rev5.4 (rev5.4 kept unchanged): documentation only. Addresses the second independent review (R1–R10) and records the
L6 decision: the V-W witness restated on real intervals (H-C, H-X; rev5.4's H7 withdrawn as true by definition); Docker stamping
carried into the V-W band (exact endpoints, binding terms); S/T rounding split into T- and S-anchored effects and quantified; harness
behaviour outside the stop conditions (§10.8); rev3 event matching reinstated as a proposal (§4); scope, notation, endpoint, blocker,
query, environment and image-ID corrections; U-limit feasibility risk (§10.9); L6 decided with conditions (§7.5, §7.7); new item N1
(END truncation). Adds §7.6, §7.7, §10.8, §10.9, §14 and §15. No code, threshold or verdict rule changes; τ (§4) is a proposal.

Changes from rev5.3 (rev5.3 kept unchanged): documentation only. Addresses the independent forensic audit of rev5.3: C1 (§10–§11
procedure and required artifacts, from reconstructed rev2/rev3 and harness), H1 (V7/H7 no-revisit assumption), H2 (§12 provenance
and reproducibility), M1 (V3 to dockerd's stamping; t_start defined), M2 (θ against the recorded rounded T; ±0.5 ms), M3 (counting
units; duplicated base β values), M4 (§7.5 notation), L1–L7. No code, threshold, procedure or verdict rule changes; L6 is a proposal.

Changes from rev5.2 (rev5.2 kept unchanged): documentation only, §7: public-API and base restart 11 float/decimal disagreement
counts corrected (v8b, v8c); base restart 11 boundary at β = −143.116 s; V-W assumptions defined (h constant) with minimum assumptions
per conclusion; public-API restart 11 T-anchored proof with witness values at θ = 0 and every VM-clock assumption with its interval
(adds V non-decreasing on [t_T, t_start], which D58 (B) had omitted); audit references with provenance labels. §7.1–§7.4 added.
No code, threshold, procedure or verdict rule changes.

Changes from rev5.1 (rev5.1 kept unchanged): documentation only, §7: pointwise breakpoint verification; restart 11's float transition;
the witness steps and the exact interval V-M must cover; V-W assumptions stated in full.

Changes from rev5 (rev5 kept unchanged): documentation only. §7 replaced: clock definitions and derivations; the assumptions each
bound needs; the T-anchored failure witness; "Observation only" renamed archive-constrained (conditional on A2); D58 stays conditional.

Changes from rev4 (rev4 kept unchanged): documentation only. §7 replaced (historical A3 not exact; three-scenario exact analysis;
the archive alone does not establish a D58 failure); §8 pilot sampling limits restated. No code, threshold or procedure change.

Changes from rev3 (rev3 kept in tb/rev3/): R2 margin redefined as a magnitude ε with proof; signed J withdrawn (shown unsafe);
recording-only driver/probe changes (bracketed wall/monotonic pairs at S, R, T, OK). Primary measurement and verdict unchanged.

## 1. Approved elements (unchanged)
Monotonic-only D = OK receipt − T_mono; T_mono read immediately before the historical wall-clock T, then the compose start CLI.
Verdict per restart: PASS iff D ≤ 0.600 s; NONE and TB stops if U > 50 ms or OK RTT > 50 ms (Option 1). 40 ms timeout, 5 ms after
completion, one Export in flight, new channel per attempt. tbq35 with e0q35 image IDs and archived config hashes; e0q35 untouched.
30 restarts, outage U(30,150) s. Unique trial/attempt labels; exact Prometheus confirmation; controls.
rev5.4: the complete procedure and every required artifact by hash are in §10–§11; open blockers in §13.

## 2. Verdict independence
tb_run.py computes the verdict from D_upper, U and the OK RTT only (all monotonic). It never reads wall-clock values, Docker logs,
ε or R2 output. R2 is a separate post-run script writing a separate file; its result can flag a restart, never change a verdict.

## 3. Wall-clock quantities
h(t) := W(t) − M(t)   (host wall minus host monotonic).
At each sampled host instant X ∈ {S, R, T, OK}: bracketed read m1, W_X, m2 ⇒ h_X = W_X − (m1+m2)/2, read half-width w_X = (m2−m1)/2.
ε := max over X ∈ {S, R, OK} of ( |h_X − h_T| + w_X ) + w_T      (≥ 0, a magnitude; sampled instants only)
ε is NOT the maximum excursion of h over the whole interval; it bounds |h_X − h_T| only at the instants whose wall stamps R2 uses.
R1: if ε > 5 ms the restart is excluded from R2 (both checks); its verdict is unaffected.

## 4. R2 equations (F2: raw wall stamps with magnitude margin)
Target φ: offset of the VM wall clock from the host monotonic clock calibrated to wall time at T (φ = θ at instant T).
Assumption V-M: over one restart window [S, OK], V(t) − M(t) is constant (VM realtime runs at the host monotonic rate).
Timestamp semantics (source-verified, rev3 §4): c_e ≤ t_e < c_e + 1 ms (truncation); d_e ≥ t_e (copier stamps after read).
Let U_e := min(d_e, c_e + 1 ms) (upper bound on t_e), L_e := c_e (lower bound on t_e).

| | Inequality | Observed | Causal ordering used | Assumptions | Margins |
|---|---|---|---|---|---|
| A1 | φ ≤ U_sig − S + ε | S; d_sig, c_sig | t_S ≤ signal ≤ log call | V-M; shared VM clock | +1 ms on c; +ε |
| A2 | φ ≤ U_start − T + ε | T; d_start, c_start | t_T ≤ process start ≤ log call | V-M | +1 ms on c; +ε (exact term is 0; kept for uniformity) |
| A3 | φ ≥ L_done − R − ε | R; c_done | log call ≤ exit ≤ CLI return ≤ t_R | V-M; stop returns after exit | none on c; −ε |
| B1 | φ ≥ L_grpc − W_OK − ε | W_OK; c_grpc | log call (otlp.go:117) < Listen (119) < acceptance ≤ OK receipt | V-M; OK from this instance | none on c; −ε |

Lifecycle-only check:  L-check passes iff A3 ≤ min(A1, A2).
Full check:            F-check passes iff max(A3, B1) ≤ min(A1, A2).
Both are reported separately. Passing means only: some constant φ satisfies every listed constraint for that restart.
Event matching (rev3 §3; dropped in rev4 with no recorded withdrawal; reinstated by rev5.5 as a proposal, approval pending with the R2
rule, §13 B2, B14): per restart, exactly one "Received signal from OS" and one "Shutdown complete." line with Docker stamps in
[S − τ, T + τ], and exactly one "Starting otelcol..." and one "Starting GRPC server" line in [T − τ, S_next + τ] (for the last
restart, the end record's wall time in place of S_next); the stop pair from one service.instance.id and the start pair from another.
Otherwise the restart is flagged "event match ambiguous" (rev3: zap sampling can drop lines) and no R2 result is computed for it.
rev3 compared the stamps with S, T and S_next directly (τ = 0); rev5.5 proposes τ = 2 s (not approved). With τ = 2 s the rule
matches all 36 historical restarts uniquely (§7.6 R5).

## 5. Proof that the signs are conservative for positive and negative jumps (under V-M)
Write V(t) = M(t) + h_T + φ and W_X = M_X + h_X.
A1: the log call t_l satisfies t_l ≥ t_S, so M(t_l) ≥ M_S and U_sig ≥ V(t_l) ≥ M_S + h_T + φ.
    ⇒ φ ≤ U_sig − M_S − h_T = U_sig − S + (h_S − h_T) ≤ U_sig − S + |h_S − h_T| ≤ U_sig − S + ε.
A2: likewise φ ≤ U_start − M_T − h_T = U_start − T + (h_T − h_T) ≤ U_start − T + ε.
A3: t_l ≤ t_R, so L_done ≤ V(t_l) ≤ M_R + h_T + φ ⇒ φ ≥ L_done − R + (h_R − h_T) ≥ L_done − R − |h_R − h_T| ≥ L_done − R − ε.
B1: t_grpc ≤ t_OK, so L_grpc ≤ V(t_grpc) ≤ M_OK + h_T + φ ⇒ φ ≥ L_grpc − W_OK + (h_OK − h_T) ≥ L_grpc − W_OK − ε.
Each step uses only |a| ≥ a and |a| ≥ −a, so it holds whatever the sign of h_X − h_T: positive and negative jumps alike.
Read uncertainty: replacing exact h_X by bracketed h_X changes each |h_X − h_T| by at most w_X + w_T, included in ε.
A signed margin J = h_T − h_S is NOT safe: if h_S − h_T = +a, the valid A1 bound is U − S + a but U − S + J = U − S − a (too tight by 2a).
Numerical verification (out/r2_jump_verification.json, 200 000 random restarts per model, ~106 000 with negative and ~106 000 with
positive steps): under V-M the true φ was outside the F2 bounds 0 times; signed J 59 949 times; no margin 49 918 times.
Under the alternative model V-W (VM clock tracks host WALL time), sampled ε cannot bound jumps between samples: F2 failed 4 times in
200 000. Under V-W, R2 is therefore not provable; a resulting empty intersection is a flag, never a verdict change.

## 6. Without B1
The L-check (A1, A2, A3) remains valid under the same assumptions but tests only host stop/start stamps against the Collector
lifecycle; it says nothing about the probe's acceptance endpoint. B1 is source-established (otlp.go:117/119, h1-verified module).

## 7. Archived audit (historical runs; diagnostic only, independent of TB)
Provenance. trials.sh (SHA-256 793de05898ec750d5b2e2775c7ea9ea737c1c46eb055966e2783157d57ab7858, used by both runs), lines 7–8: `S = time.time()`; `docker compose stop collector`; `sleep $OUT`;
`T = time.time()`. The stop-return time R and every monotonic reading were never recorded. The trial logs hold only UP, TRIAL (outage, S, T)
and END. "R ≤ T − outage" was an audit derivation, not a record. rev4's description of the historical A3 as exact is withdrawn.
No archived measurement bounds the host wall-clock change between any two instants, so no numerical margin can be justified.
(T − S) − (c_start − c_sig) lies in [−0.182, −0.045] s in every run; this is not a bound.

Clocks. H = host wall clock, M = host monotonic clock, V = VM clock, h = H − M. Recorded (trials.sh:7–8, `f'{time.time():.3f}'`):
T_i = H(t_T) + δT_i, S_i = H(t_S) + δS_i, |δ| ≤ 0.5 ms (rounded to the nearest ms); nxt_i = S_{i+1}, or END (`date +%s`, truncated).
The evaluator maps each VM sample x to x − θ and compares it with host wall anchors: T + j (the D60 steps; edges T − 20 … T + 75),
S + 12 + … (the outage windows) and nxt (the loop end). Definition (rev5.4): θ_i := V(t_T) − T_i with T_i the recorded value
(rev5.3: V(t_T) − H(t_T), which differs by δT_i; §7.5 M2).
- Upper bound A2 (Collector start after T, timestamp semantics): T + θ_i = V(t_T) ≤ V(t_start) ≤ U_start ⇒ θ_i ≤ U_start − T, with
  t_start the log call of the new instance's "Starting otelcol..." line and U_start = min(d_start, c_start + 1 ms) (§7.5 M1).
  Needs: V non-decreasing on [t_T, t_d,start] (dockerd's stamping of that line); one VM clock for the Docker daemon, Collector and Prometheus.
- Lower bound L (shutdown before T): c_done ≤ V(t_done) ≤ V(t_T) = T + θ_i ⇒ θ_i ≥ c_done − T.
  Needs: V non-decreasing on [t_done, t_T]. h appears only at t_T, where θ_i is defined. Needs neither V-M, h stability, nor sleep.
- Lower bound A3: under V-M, V = M + c on [t_done, t_T]; if `/bin/sleep` lasted ≥ OUT on M, then M(t_done) ≤ M(t_T) − OUT, so
  c_done ≤ M(t_T) − OUT + c = T + θ_i − OUT ⇒ θ_i ≥ c_done − (T − OUT). Needs V-M and the sleep condition; does not need h stability.
- Applying θ_i: T-anchored windows are correct only if V advances at the monotonic rate on the real span [t_T − 20 s, t_T + 75 s] of
  the wall-anchored windows [T − 20, T + 75) (V-M there) and no sample taken outside that real span carries a stamp in
  [V(t_T) − 20 s, V(t_T) + 75 s) (the analogue of V7 for this span; V7 itself, §7.3, covers only the witness windows).
  The outage windows and nxt are wall stamps from other instants. Under V-M they are displaced by h(t_T) − h(t_S) and
  h(t_Snext) − h(t_T), so one θ per restart is exact only if h is constant on [t_S, t_Snext]. The archive contains no evidence for that.
  In recorded values they are also displaced by δT_i − δS_i, |δT_i − δS_i| < 1 ms (§7.6 R3).
- T-anchored failure witness W: some alignment whose first two steps (ev(T+ph), ev(T+ph+15)) are both non-healthy. W implies a D60
  FAIL for every displacement of the outage windows and of nxt: both steps counted gives bad ≥ 2; an earlier loop end leaves that
  alignment unrecovered; a later one cannot reduce bad; outage-healthy steps only add failures. W depends only on θ_i, on V-M over the
  real interval [t_T + ph − 20 s, t_T + ph + 30 s] (V4) and, where a step is non-healthy because a sample is present, on V7;
  with V1 and V6 (§7.3). No PASS can be established without h stability, because PASS needs zero outage-healthy steps (stop-anchored).

| Assumptions | Lower bound on θ_i |
|---|---|
| none | none (V could step backwards) |
| V non-decreasing on [t_done, t_T] | c_done − T (public-API restart 11: −90.170 s) |
| V-M on [t_done, t_T] | c_done − T (V-M implies V non-decreasing) |
| V-M + `/bin/sleep` ≥ OUT on M | A3 = c_done − (T − OUT) (public-API restart 11: −0.170 s) |
| h stable (without V-M or V-W) | nothing beyond the V non-decreasing bound |
| `/bin/sleep` on M, without V-M | nothing beyond the V non-decreasing bound (nothing relates M to V) |
| known bound on the wall-clock change | not available: the archive contains no such bound |
| recorded monotonic time at T or R | not available: the archive contains none (TB records both) |

Scenarios (θ_i per restart; VW uses one θ per run). All results are exact within their stated ranges (method below).
- AC = archive-constrained, conditional on A2 and on one θ per restart window: θ_i ≤ A2_i; tested [−160 s, A2_i]. Below −160 s untested.
- AC-T = archive-constrained, T-anchored witness only: same range, no assumption about h.
- VM-1 = V-M on the real interval [t_done, t_T + 75 s], plus V7, no h or sleep assumption: [c_done − T, A2]; T-anchored witness only.
- VM-2 = VM-1 + `/bin/sleep` ≥ OUT on M: [A3, A2]; T-anchored witness only.
- VM-3 = VM-2 + h constant on [t_S, t_Snext]: [A3, A2]; full evaluator.
- VW = V − H constant over the whole run, i.e. the VM clock follows every host wall-clock adjustment: c_start,0 − (UP + 1) ≤ θ ≤
  min_i min(A1_i, A2_i). The bounds need H (equivalently V) non-decreasing on [t_start,0, t_UP], [t_S, t_d,sig] and [t_T, t_d,start] where d binds
  (to t_sig and t_start where c + 1 ms binds; §7.6 R2), which
  excludes a backward host wall-clock step there. VW does not make the host wall clock stable. Wall anchors keep the windows aligned with
  the samples, but a 15 s step is 15 real seconds only if H advances at the monotonic rate (h constant, H-C) on each evaluated real interval
  (t_S − 8 s to the real instant of min(nxt, T + 75 s)). The VW column below assumes that, and H-X (§7.2), for its passes and counts; its failures need only the weaker
  conditions of §7.2. Wall-clock anchors alone do not guarantee real elapsed window durations (§7.2). A3 unusable.
The lifecycle-only check: not available in AC (no lower bound); non-empty for every trial in VM-1, VM-2 and VW. Full check: not available.
rev5.4: for VM-1 and VM-2 this statement needs assumptions those scenarios do not state and supports no conclusion (§7.5).

| Run | AC | AC-T | VM-1 and VM-2 | VM-3 | VW |
|---|---|---|---|---|---|
| Public-API | No restart fails at every tested offset. Restart 11 fails for θ ∈ (−158.826, +0.2647], passes on [−160, −158.826]. | No restart. Restart 11 has W for θ ∈ (−112.826, +0.2647]. | Restart 11 fails: W holds at alignment +0 s (steps T and T + 15 s, codes R2 or R3 each) at every offset of [−90.170, +0.2647]. No pass established. | 11/12; restart 11 fails (worst 2, within limit 13–14); no outage-healthy steps, no relapses. | Band [−1.009, +0.102]: 11/12; restart 11 fails (worst 2, within limit 12–13). |
| Base (historical) | 4, 6, 8, 9, 11, 12 fail at every tested offset. | 9. | 3, 4, 6, 8, 9, 10, 11, 12 fail. No pass established. | Same 8 fail; 1, 2, 5, 7 pass; restart 3 worst 3–4; within limit: 4 → 4–5, 9 → 9–10, 11 → 7–8. | Band [−0.185, +0.064360427] (exact; §7.6 R2): same 8 fail; restart 11 within limit 7–8. |
| Bounded (historical) | No restart. | No restart. | 10 fails. No pass established. | 10 fails; 2 fails for θ ≤ +0.106 and passes above it (band to +0.153). | Band [−0.186, +0.062761679] (exact; §7.6 R2): 2 and 10 fail. |

Invariant across all tested scenarios: base restart 9 fails. Public-API restart 11 and bounded restart 10 fail in VM-1, VM-2, VM-3 and VW;
in AC and AC-T they do not fail at every tested offset. Every pass, count, worst case and alignment figure requires VM-3 or VW.

Method: exact, not a grid. θ enters the frozen rules only through window membership a ≤ x − θ < b (ac14_eval.py:15). All x, T and stop
values have 1 ms resolution, so each result is constant on every open interval between consecutive breakpoints β = x − e (1 ms lattice).
Each window indicator is 1 on (x − b, x − a], so in exact decimal arithmetic the value at β equals the value on the interval below it.
Pointwise check (audit_points_v8): all 171,247 breakpoint entries (one per scenario range and restart; a β in overlapping ranges counts once per range) were evaluated in the archived float code at float(β), at the five
neighbouring offsets k·u and at the four ties between them, together with both adjacent intervals. Here u = 2^-22 s is the float spacing of
every timestamp; window edges are exact in float, so between ties the float evaluator depends on θ only through round(θ/u). No point gave a
value outside its two adjacent intervals, and no reported result set changed. At 1,123 such entries, float(β) takes the value of the interval
above β instead of below (each float transition lies within u of β). The rule code is exec'd verbatim; 36 random cross-checks of the full
classification against the full pipeline matched; W uses the verbatim ev().
Public-API restart 11 boundary. In exact decimal arithmetic: PASS for θ ≤ −158.826, FAIL above. In the archived float evaluator, the sample
x_f = 1797364475.223 (H1 = 0) and the edge T_f + 75 = 1797364634.049 give β_f = −158.82599997520447 s, and the transition is at the tie
β_f + u/2: PASS for θ < −158.82599985599518, FAIL for θ ≥ −158.82599985599518. float(−158.826) gives PASS in both models. The models differ
by 1.4 × 10⁻⁷ s; neither has an ambiguous interval.
Witness for public-API restart 11 over [−90.170, +0.2647] (9,617 points: interval midpoints, breakpoints and their float neighbours): alignment +0 s
witnesses at every point. Its steps s = T and s = T + 15 both return R2 (H1 missing or 0 in [s, s + 15)) or R3 (no H2 increase, or no H2 sample
in [s − 20, s) or [s, s + 15)). Proof against ac14_eval2.py:26–41: if both steps are counted, bad ≥ 2 > limit, so ok_n < 15. If the loop
end (min(nxt, T + 75)) stops before the second step, that alignment never becomes healthy, so never > 0. If the loop end is later, the two
leading steps are unchanged. Outage-healthy steps can only add failures. In every case passed = False. The steps use the windows
[T − 20, T + 30) only.

D58. (A) Archive-constrained: no archive-supported lower bound excludes the offsets at which public-API restart 11 passes; **the historical
archive alone does not prove D58 unsatisfied**. (B) If the VM clock is non-decreasing from shutdown to dockerd's stamping of the Collector start line,
never revisits the witness windows' stamps (V7) and runs at the host monotonic rate from T − 20 s to T + 30 s (with one VM clock, the causal order of the logged events and the timestamp semantics; §7.3),
public-API restart 11 fails D60 for every θ_i in [−90.170, +0.2647]. This needs no assumption about the host wall clock, `/bin/sleep`,
R or the next stop. (C) Under VW, with h constant on the real interval [t_T − 20 s + δT, t_T + 30 s + δT] (H-C) and, where a witness step is
non-healthy because a sample is present, H-X on that interval (§7.2, §7.6 R1), public-API restart 11 fails.
B and C rest on unverified clock assumptions. The historical D58 conclusion is therefore conditional, not proven.

Labels used in §7.1–§7.4: [A] archived evidence (committed, docs/requirements/evidence/nfr-062-ac14-restart/, MANIFEST.tsv);
[D] derived calculation (scratchpad audit scripts run on [A]; §7.4); [S] assumption (not established by the archive).
"Restart 11" is qualified by run (public-API, base (historical) or bounded (historical)) in §7 body text; change notes quote earlier
revisions verbatim. rev5.4 adds the provenance labels [R✓] [R?] [L] [L-] [N] [T] (§12).

### 7.1 Float/decimal disagreements (v8b, v8c) [D]
Definitions. A disagreement is a breakpoint β at which the archived float evaluator at float(β) does not give the value of the interval
below β (the exact decimal value at β). It is verdict-changing if the two values differ in the D60 classification or in the presence of
the T-anchored witness W; it is count-only if they differ only in a count (alignments within limit, outage-healthy steps, worst case,
recovery) with the same verdict. A disagreement is a single-point difference between two models; neither model is ambiguous there.
All restarts (v8, v8b) [L; figures transcript-only]: 1,123 disagreement entries in total, counted per scenario range and restart; 1,089 count-only, 34 verdict-changing (public-API 17: restarts 1, 4, 7, 12; base 4:
restarts 2, 4, 11; bounded 13: restarts 1, 4, 7). At every one of them float(β) takes the value of the interval above β; each float
transition lies within u = 2^-22 s of β. Python's float arithmetic was checked against exact rationals (v8b): 320,500 sample-minus-offset
subtractions correctly rounded (half-to-even at ties), all 20,664 computed window edges exact, the half-open test run verbatim.
Restart 11 (v8c; the v8 entries with restart index 11, in every run):

| Run | Disagreements | Verdict-changing | Count-only |
|---|---|---|---|
| Public-API | 64 | 0 | 64, all in the archive-constrained (AC) classification range; β from −148.547 to −85.547 s |
| Base (historical) | 31 | 1: T-anchored witness, AC-T range, β = −143.116 s | 30: 28 AC (including one at β = −0.123 s and one at β = −143.116 s); 1 VM-3 and 1 VW, both at β = −0.123 s |
| Bounded (historical) | 0 | 0 | 0 |

Correction. The v8b report's sentence "none of the 34 involves restart 11" referred to public-API restart 11 only, and omitted the
count-only disagreements. Base restart 11 has one verdict-changing disagreement; public-API restart 11 has 64 count-only ones.
Public-API restart 11, count-only. Five of the 64 lie inside its VM-1/VM-2 range [−90.170, +0.2647]: β = −89.547, −88.547, −87.547,
−86.547 and −85.547 s. Each changes only the stop-anchored outage-healthy count, by one, in the AC classification. VM-1 and VM-2 use the
T-anchored witness only, which these points do not change: at float(β) and at both adjacent doubles the alignment +0 s steps are R2/R2 and
D60 is FAIL. All 64 lie outside the VM-3 range [−0.170, +0.2647] and the V-W band [−1.009, +0.102]. No count change is a verdict change.
Base restart 11, count-only at β = −0.123 s (VM-3 and VW): alignments within limit change from 7 to 8; already reported as 7–8 in §7.
Base restart 11 boundary at β = −143.116 s (the one verdict-changing restart 11 entry):

| Item | Value |
|---|---|
| Interval below (exact decimal model) | (−143.117, −143.116]: W holds |
| Interval above | (−143.116, −142.898]: no W |
| Exact decimal model at β | W holds (value of the interval below) |
| float(β) | repr −143.116; exactly −5035446595865281/2^45 = β − 1.387 × 10⁻¹⁴ s |
| Adjacent doubles | −143.11600000000004 and −143.11599999999999 |
| Float evaluator at float(β) and both adjacent doubles | no W (alignment +0 s steps R3, then R6) |
| Float transition | below float(β), within u = 2^-22 s of β (v8); v8c did not locate it more precisely |
| D60, full archived pipeline, at the three points | FAIL (15/15 alignments within limit; 21 relapses) |

Scope: this point affects only the archive-constrained T-anchored scenario (AC-T) of base restart 11, for which §7 claims no failure at
every offset (the AC-T column lists base restart 9 only). It lies below base restart 11's VM-1/VM-2 lower bound c_done − T
(−90.146 s; §7.6 R8) and outside the base V-W band [−0.185, +0.064360427]. It does not affect the public-API restart 11 proof (§7.3) or any stated V-M or
V-W range or result.
What v8c verifies. It runs the full archived pipeline (offset_sweep.run: the verbatim ac14_eval head, the ac14_eval2 loops and
review_readings) for restart 11 only, at: θ = 0 for public-API and for base restart 11 (2 evaluations), and for each of the 95 restart 11
entries at float(β) and at math.nextafter(float(β), ±inf) (285 evaluations); 287 evaluations in total, D60 FAIL at every one. The v8c
report's figure "286 points" counted θ = 0 once; the script evaluates it once per run (audit_points_v8c.py:47). Entries in one run can
share a β: base β = −0.123 s appears three times (AC, VM-3, VW) and β = −143.116 s twice (AC, AC-T). From the v8c output quoted in
the session transcript [T], v8c evaluated 278 distinct (run, θ) values: public-API 1 + 64 × 3 = 193, base 1 + 28 × 3 = 85. v8c does not verify any other offset or any other restart, and does not by itself prove a result for every possible offset. The
every-offset statements in §7 rest on the exact interval analysis (v6, v7) and the breakpoint sweep (v8), under the stated assumptions.

### 7.2 V-W assumptions
Definition. No host wall-clock adjustment on a real-time interval I means h(t) = H(t) − M(t) is constant for every t in I, i.e. the host
wall clock advances at exactly the host monotonic rate throughout I. It excludes:
- forward and backward clock steps;
- gradual slewing;
- rate (frequency) changes, including a change without any discrete step.
Why the anchors are not enough. Under V-W a VM sample taken at real time t carries the stamp H(t) + θ. A window [a, b) on wall anchors
selects the real instants with a ≤ H(t) < b. Wall anchors keep the windows aligned with the samples, but they do not guarantee real
elapsed window durations: a forward step by δ inside a 15 s window leaves 15 − δ real seconds; a backward step by δ gives 15 + δ real
seconds, possibly two disjoint stretches; a rate of 1 + r gives 15/(1 + r) real seconds. With scrapes about 10 s apart, a sample near an
edge can enter or leave a window, so the error can go either way.
Base assumption B0 [S]: V − H constant from the first Collector start through every evaluated restart (the VM clock follows every
host wall-clock adjustment); one VM clock; the causal order and timestamp semantics of §4 and §7.3.

| Conclusion | Minimum assumptions |
|---|---|
| The V-W band (the θ range) | B0; H non-decreasing on [t_start,0, t_UP], on each [t_S, t_d,sig] and on each [t_T, t_d,start] (to t_sig and t_start where c + 1 ms binds; the endpoint value needs only its binding term's interval; §7.6 R2). This excludes backward steps on those intervals only; forward steps and slewing are allowed. |
| T-anchored failures: public-API 11; base 3, 4, 6, 8, 9, 10, 11, 12; bounded 2, 10 | The band assumptions, plus, on the real interval I_ph = [t_T + ph − 20 s + δT, t_T + ph + 30 s + δT] of the witnessing alignment ph (rev5.5, §7.6 R1): H-C, h constant on I_ph, which suffices where each witness step is non-healthy because a window is empty; and H-X, no sample taken outside I_ph has a wall stamp in [T + ph − 20, T + ph + 30), needed where a step is non-healthy because a sample is present (H strictly increasing over the run's sample span implies H-X). For public-API restart 11, ph = 0 (alignment +0 s witnesses at every point of its band); for the others ph ≤ 14, within [t_T − 20 s, t_T + 44 s] shifted by δT. rev5.4's H7 is withdrawn: read on the wall preimage it holds by definition. No condition on the outage windows or nxt. |
| Passes and counts (11/12, alignments within limit, worst cases, recovery, outage-healthy and relapse counts in the VW column) | The band assumptions, plus H-C and H-X on each restart's whole evaluated real interval, from t_S − 8 s to the real instant of min(nxt, T + 75 s), including t_Snext when nxt is the binding loop end. Not covered within 0.5 ms of an S-anchored breakpoint (§7.6 R3); for the last restart see §7.6 N1. |

v8b re-evaluated the T-anchored witness at every evaluated point (intervals and breakpoints) of each V-W band for the listed failures.
No tolerance form (|h − h_T| ≤ η) has been analysed; none is claimed. The V-M route (§7.3) needs none of these host wall-clock conditions.

### 7.3 Public-API restart 11: T-anchored proof (V-M route; separate from V-W)
Archived [A]: T = 1797364559.049 (host wall at t_T); nxt − T = 81.501 s, so the loop end is min(nxt, T + 75) = T + 75.
Witness steps at θ = 0 [D from A] (alignment +0 s; windows half-open, a ≤ x − θ < b, ac14_eval.py:15; D = 15 s):

| Step s | H1 in [s, s + 15) | H2 in [s − 20, s) | H2 in [s, s + 15) | Code |
|---|---|---|---|---|
| T | 1 at T + 6.172 | none | none | R3 |
| T + 15 | 1 at T + 16.174 and T + 26.173 | none | 6 and 12 | R3 |

H1 already shows the Collector up, but neither step has an H2 sample in the 20 s before it; the first H2 sample after the restart is at
T + 16.174, outside [T − 5, T + 15). At θ = 0 the D60 line is FAIL with 13/15 alignments within limit; alignments +0 s and +1 s witness.
Over [−90.170, +0.2647] (v8: 9,617 points, interval midpoints, breakpoints and their float neighbours), the alignment +0 s pair is always
non-healthy: R2/R2, R2/R3 or R3/R3.
Loop end (ac14_eval2.py:26–41; limit 1 for D60). The loop is `while s + D <= min(nxt, t + 75)` (line 28), so step s is counted iff
s + 15 ≤ E, where E is the loop end. A non-R6 step before the first R6 increments bad (line 34); after it, relapse (line 33).
- E ≥ T + 30: both steps counted, bad ≥ 2 > 1, so this alignment is not within limit and ok_n ≤ 14 < 15 (lines 40–41): FAIL.
- T + 15 ≤ E < T + 30: one non-healthy step counted, the loop exits with ok False, never ≥ 1 (line 36): FAIL.
- E < T + 15: no step counted, ok stays False, never ≥ 1: FAIL.
- A later E leaves the first two iterations unchanged, and bad never decreases. Outage-healthy steps (lines 37–38) and relapses can only
  add failures (line 41 requires both to be 0). In every case passed = False.
VM-clock assumptions [S], each with its exact interval (real time; t_X is the real instant of event X):
- V1: one VM clock for Docker daemon log stamps, Collector log stamps and Prometheus sample stamps.
- V2: V non-decreasing on [t_done, t_T]. Gives θ ≥ c_done − T = −90.170 s.
- V3: V non-decreasing on [t_T, t_d,start], where t_start is the log call of the new instance's "Starting otelcol..." line and
  t_d,start ≥ t_start is dockerd's stamping of it. Gives θ ≤ A2 = min(d_start, c_start + 1 ms) − T = +0.264662555 s (d binds; §7.5 M1).
- V4: V − M constant (VM clock at the host monotonic rate) on [t_T − 20 s, t_T + 30 s], which contains the real instants whose samples
  fall in the two witness windows [T − 20, T + 30).
- V5: causal order: shutdown logged ≤ `docker compose stop` returns ≤ T read; T read ≤ Compose CLI start ≤ Collector start.
- V6: timestamp semantics (source-verified, rev3 §4): Collector stamps truncated to 1 ms (c ≤ t < c + 1 ms); Docker stamps ≥ log call.
- V7 (rev5.4): no sample taken outside the real interval of V4 carries a VM stamp in [V(t_T) − 20 s, V(t_T) + 30 s). V strictly increasing
  over the run's sample span suffices. V7 is needed wherever a witness step is non-healthy because a sample is present (R2 on an H1
  value of 0; R3 with H2 samples but no increase), as on the R2/R2 part of the range. It is not needed where a step is non-healthy
  only because a window is empty (R3/R3 at θ = 0).
Nothing is assumed about the host wall clock beyond the definition θ := V(t_T) − T (h enters only at t_T), nor about `/bin/sleep`, R,
the outage windows or nxt. Under V1–V7, public-API restart 11 fails D60 for every θ in [−90.170, +0.2647]. V1–V7 are not verified by the
archive; the D58 conclusion stays conditional (§7, D58).

### 7.4 Evidence and audit references
Archived evidence [A] (repository, commit b4c0a52414e3be1434c70b3204036844cb675ca8):
- docs/requirements/evidence/nfr-062-ac14-restart/MANIFEST.tsv  565511be7dc0aacdd77af2d3183bf4b7761352430ef1a0be130f5ad0125db4d1
- docs/requirements/evidence/nfr-062-ac14-restart/public-api-sdk-1.46.1/ac14_eval.py  4709974acb8d6d351aca7c5dc41d937944127be04c8beb20eba3d72f3c479a6b
- docs/requirements/evidence/nfr-062-ac14-restart/public-api-sdk-1.46.1/ac14_eval2.py  740e7ea52905f7b200ba83432cafe46be69abcbe4fe5d1456d1e297a8719a7be
Derived calculations [D]: audit artifacts, written 2026-12-17 to a temporary scratchpad directory (absolute path withheld in the published copy). That directory was
cleared by a host reboot before 2026-12-18. The three scripts were rebuilt from the session record and match their recorded hashes (✓).
The other files are no longer present; their hashes are as recorded on 2026-12-17 and cannot be re-verified now (R).

| Artifact | SHA-256 | Status |
|---|---|---|
| audit_points_v8.py | 5af5c84a6c84d8081f6d7d1f294af1ca3a9160204924be82f54e91055758af52 | ✓ |
| audit_points_v8.json | c4d2f928eda5393b0eaa1ec2830a7fde884cae0933b33e51abecb6dfd801453d | R |
| audit_points_v8.stdout | 6ef4ca821e67b8ddd681fa6b270d2fdf365a47dde8b6e0ed664b4a9921c897cc | R |
| audit_points_v8.failed_run1.stdout | f2d6a99b59851b2990a4b07d02536e61d4eb7b6ba1e90354057ffbf888d40063 | R |
| MANIFEST_audit_v8.sha256 | 53960e4f22f7b44d85b95ba8b2bd5e2876d14368a2418f56050ddda0903d22a5 | R |
| audit_points_v8b.py | 44a9dcb8c20501dca6dbd405e2b719fb1c72b26ea7dcdf5634ed0e95825e4a75 | ✓ |
| audit_points_v8b.json | 3cecaf9b009c511e444d8fcc84d05f344b8c18e4febff5f56c92d315e39b2c69 | R |
| audit_points_v8b.stdout | 9d4dd27a5fa19c04b5b4ad6b093e60adf607f023109bb942e0b25efd56263042 | R |
| audit_points_v8b_verdict_points.txt | 3bdf4f380789e6ab51dd1dd1a3d9b218e2ae40c443307c9dcc23caa5526fa139 | R✓ (rev5.5: rebuilt from the session transcript; §7.7) |
| MANIFEST_audit_v8b.sha256 | 8501745f90f32fa27f175d6adddb92fd127d6c551c65d37cf513df8e2c238666 | R |
| audit_points_v8c.py | cfc3f95d967863ab9507ba2867fb30ad6730511fdbd7d6d491a53df5d6fecfba | ✓ |
| audit_points_v8c.json | 1cd9ac23a3f215cae9211b73e6033847206061caa6aa940844b664ea98770524 | R |
| audit_points_v8c.stdout | d95fa45f9728f2c7f1b8471c785e6df60517633db0d9d9ea677b1269fc0eb8f7 | R |
| MANIFEST_audit_v8c.sha256 | f017208fc06200f34dbb8423e277333f59641eaf7aa748979ff69711fca61485 | R |

rev5.4: further reconstructions and the status of every artifact are in §12.
Base of rev5.3: PROTOCOL_TB_rev5_2.md 6d388127f960307222f5ff19af02f8d5d56b18bf6057ba95de30e2a908ba6fdf, rebuilt from the session
record (rev4 as written, then the recorded rev5, rev5.1 and rev5.2 edit steps replayed). The rebuilt rev4, rev5, rev5.1 and rev5.2 each
match their recorded SHA-256.
Assumptions [S]: V1–V6 (§7.3), B0 and the conditions of §7.2, V-M and h stability as stated per scenario in §7. None is established by
the archive.

### 7.5 Corrections and conventions added in rev5.4
Notation (M4).
- t_X is a real instant, measured on the host monotonic clock M. H(t) and V(t) are clock readings at t.
- A recorded value (S_i, T_i, nxt_i, UP, END) is a wall reading as written by trials.sh.
- A window [a, b) with recorded or wall-valued ends selects samples by stamp, a ≤ x − θ < b. Its preimage is the set of real instants
  whose samples fall in it; it can consist of disjoint real stretches. Assumptions are stated on real intervals, which are
  contiguous on M (rev5.5, §7.6 R1).
- Real intervals use t_ terms and closed brackets. Wall-anchored windows use recorded values and half-open brackets.
- Offset intervals such as θ ∈ (−158.826, +0.2647] are sets of offsets, not time intervals.

M1 (t_start and V3).
- t_start := the real instant of the log call that writes the new instance's "Starting otelcol..." line.
- t_d,start := the instant dockerd's copier stamps that line, so t_d,start ≥ t_start (rev3 §4 (T2)).
- U_start = min(d_start, c_start + 1 ms) bounds V(t_start) through d_start only if V is non-decreasing on [t_start, t_d,start]. V3
  therefore covers [t_T, t_d,start].
- Public-API restart 11 [A]: d_start − T = +0.264662555 s and c_start + 1 ms − T = +0.265 s, so d binds.
- The same instance logged "Setting up own telemetry..." earlier (d − T = +0.263928 s). A2 is not tightened to that line; it stays as
  defined, which is conservative.

M2 (rounding of S and T).
- trials.sh:7–8 records S and T with `f'{time.time():.3f}'`, which rounds to the nearest ms, so |δ| ≤ 0.5 ms.
- rev5.5 (R3) corrects rev5.4, which called every per-restart scenario unaffected. T-anchored quantities are exact against the recorded
  T_i (θ_i is defined against it), so AC-T, VM-1 and VM-2 are unaffected. S-anchored quantities (outage windows; nxt = S_{i+1}) are
  displaced relative to them by δT_i − δS_i, |δT_i − δS_i| < 1 ms, in AC and VM-3. Quantified in §7.6 R3.
- Under VW (one θ per run, B0), each restart's T-anchored windows are displaced by δT_i and its S-anchored windows by δS_i (each at
  most 0.5 ms), so a single θ is exact only when δ = 0.
- VW results are not re-verified for δ ≠ 0. A VW result within 0.5 ms of a breakpoint or band edge, on θ or on an outage-window anchor,
  is not covered by the exactness claim; the true upper band endpoint can exceed the stated one by up to 0.5 ms (§7.6 R2).
- TB records T_wall in ns (tb_run.py:43), so this limitation applies only to the historical runs.

L2 (exact endpoints).
- Public-API restart 11: c_done − T = −90.170 s (Collector stamp, ms) and A2 = +0.264662555 s. The displayed +0.2647 is rounded outward.
- Base restart 11's c_done − T is −90.146 s exactly (rev5.5, derived from [A]; §7.6 R8). rev5.4 gave about −90.15 s.

L4 (evaluator provenance). The reconstructed offset_sweep.py [R?] evaluates all three runs with the public-API copies of ac14_eval.py
and ac14_eval2.py. The evidence archive's base-run folder has no ac14_eval2.py; its ac14_eval.py has the same hash as the public-API copy.

L5 (idealisations; assumptions [S]).
- The host monotonic clock M is taken as true elapsed time: rate 1, and no host sleep during a run.
- Docker Desktop's VM clock synchronisation, which V-M and V-W idealise, is not evidenced.

L6 (decided by the project owner on 2026-12-18, with conditions; recorded here; this decision does not approve rev5.5).
- Exact decimal arithmetic [DEC] is the normative method for future mathematical analysis of the historical runs. It applies the frozen
  rule logic unchanged (ac14_eval.py:15–25, ac14_eval2.py:23–41); only the arithmetic differs.
- Inputs, exactly as recorded (representation verified, §7.6 L6):
  - Prometheus sample timestamps: the JSON number literals of raw_samples_pub.json, raw_samples_base.json and raw_samples_bounded.json,
    read as exact decimals (all on the 1 ms grid);
  - sample values: the JSON strings, read as exact decimals (all integers), summed per timestamp across series exactly (the archived
    code sums floats: ac14_eval.py:12, ac14_eval2.py:12–16);
  - trials logs: S and T as the 3-decimal strings (rounded, M2), outage as an integer, UP and END as integers (truncated);
  - log stamps: Collector stamps c (ms, truncated) and Docker stamps d (ns), as written;
  - constants: D = 15 s and the offsets 12, 20 and 75 s, as integers.
  θ ranges over exact rationals. Every difference and comparison is exact; nothing is rounded.
- Exactness is relative to the recorded values. The rounding of S and T and the truncation of UP, END and c remain input uncertainties
  (M2; §7.6 R3, N1).
- Labels: [DEC] for exact decimal results; [FLT-H] for historical results of the archived float evaluator. The §7 interval results are
  [DEC]; the points where [FLT-H] differs are those of §7.1 and §7.7.
- Historical [FLT-H] results and verdicts are preserved as historical results. No [DEC] result replaces an [FLT-H] verdict silently:
  where they differ, both are shown with their labels.
- The 34 verdict-changing points remain documented individually (§7.7).
- rev5.4's "No current conclusion depends on this choice" is narrowed: no D58 conclusion depends on it, but stated endpoints do
  (public-API restart 11 at −158.826 s; base restart 11 at −143.116 s; §7, §7.1).

Lifecycle-only check. A1 is anchored at S. In VM-1 and VM-2 it would also need V-M on [t_S, t_T] and h(t_S) = h(t_T), which those
scenarios do not state. The §7 statement that the check is non-empty in VM-1 and VM-2 therefore supports no conclusion.

### 7.6 Corrections added in rev5.5 (second independent review, R1–R10)
Checks [D], in the rev5.5 review folder; exact Decimal arithmetic; read-only; no evaluator, Docker or experiment run (hashes in §12 (d)):
- checks/math_checks_rev5_5.py on the committed evidence [A] (stdout checks/math_checks_rev5_5.stdout);
- checks/r1_logic_check.py on synthetic clocks and samples only (stdout checks/r1_logic_check.stdout; claims K1–K6).

R1 (V-W witness: real interval versus wall preimage).
- Under B0 a sample taken at real time t carries the stamp H(t) + θ, so the evaluator compares H(t) with the wall window.
- The wall preimage P := {t : H(t) in the window} is a set of real instants. With clock steps it can consist of disjoint real stretches.
- rev5.4's H7 ("no sample taken outside that span carries a stamp in those windows", the span read as P) holds by definition under B0
  and assumes nothing (K1). It is withdrawn.
- "h constant on P" is not enough: H can leave the window range and return (a forward and a backward step) with h equal on both
  stretches. A scrape in the gap lies in the real 15 s window but not in the wall window, so an emptiness-based step (R3/R3 at θ = 0 for
  public-API restart 11) is not established (K2, explicit counterexample).
- Replacement, on the real interval I_ph := [t_T + ph − 20 s + δT, t_T + ph + 30 s + δT] (contiguous on M; δT from M2):
  - H-C: h constant on I_ph. Every sample taken in I_ph then has a wall stamp in [T + ph − 20, T + ph + 30) (K3), so a window that is
    empty by stamp is empty in real time. This suffices where a step is non-healthy because a window is empty (H1 missing: R2; an H2
    window missing: R3): on any subset of the samples such a step stays non-healthy, as R2 or R3 (K6).
  - H-X: no sample taken outside I_ph has a wall stamp in [T + ph − 20, T + ph + 30). With H-C the two sample sets are equal (K4). It is
    needed where a step is non-healthy because a sample is present (an H1 value of 0; H2 present without an increase; K6), and H-C does
    not imply it (K5). H strictly increasing over the run's sample span implies H-X.
- This mirrors the V-M route: V4 corresponds to H-C and V7 to H-X.

R2 (Docker stamping in the V-W band). Band = [c_start,0 − (UP + 1), min_i min(A1_i, A2_i)], A1_i = min(d_sig, c_sig + 1 ms) − S_i,
A2_i = min(d_start, c_start + 1 ms) − T_i (Collector event lines matched as in R5).
- Lower endpoint: uses only c_start,0, a lower bound on V. The Docker stamp does not enter it.
- Each A1_i term needs H non-decreasing on [t_S, t_d,sig] where d binds and on [t_S, t_sig] (with V6) where c + 1 ms binds; A2_i likewise
  on [t_T, t_d,start] or [t_T, t_start]. The endpoint's value needs only the interval of its binding term.
- Under M2 a term bounds θ by U − H(t_S) = U − S_i + δS_i (A2: U − T_i + δT_i), so the true upper endpoint can exceed the stated one by
  up to 0.5 ms.

| Run | Band, exact [D from A] | Upper endpoint: binding term | d binds in A1 (restarts) | d binds in A2 (restarts) |
|---|---|---|---|---|
| Public-API | [−1.009, +0.102] | restart 9, A1, c + 1 ms binds | 1, 4, 7, 10, 11 | 1–11 |
| Base (historical) | [−0.185, +0.064360427] | restart 6, A1, d binds | 2, 4, 6, 7, 8, 9, 10, 11 | 1–12 |
| Bounded (historical) | [−0.186, +0.062761679] | restart 2, A1, d binds | 1, 2, 3, 5, 6, 7, 9, 10 | 1–5, 7–9, 11, 12 |

rev5.4 displayed the base upper endpoint as +0.064 (rounded inward by 0.36 ms) and the bounded one as +0.063 (outward). v8b evaluated
the base V-W witness over the exact band [−0.185, 0.064360427] (session transcript [T]).

R3 (rounding of S and T; corrects rev5.4 §7.5 M2, which called every per-restart scenario unaffected).
- T-anchored quantities are exact against the recorded T_i, because θ_i is defined against it. AC-T, VM-1 and VM-2 use only T-anchored
  windows and are unaffected.
- S-anchored quantities are the outage windows S_i + 12 + ph + kD and nxt_i = S_{i+1}. In AC and VM-3 they are displaced relative to the
  T-anchored windows by δT_i − δS_i, |δT_i − δS_i| < 1 ms. In VW, relative to the run θ, they are displaced by δS_i, |δS_i| ≤ 0.5 ms.
- The set of outage steps (s + D ≤ T, i.e. ph + kD ≤ T − S − 27): T − S − 27 lies at least 0.180 s from an integer in all 36 restarts,
  so the step set is unaffected.
- The loop end through nxt = S_{i+1}: nxt − T ≥ 75 s in every restart i < 12, so T + 75 binds and nxt does not enter. For i = 12, see N1.
- Outage-window membership: an S-anchored breakpoint β = x − e (e ∈ {s − 20, s, s + 15} for every used outage step s; x every sample
  stamp, H1–H4) within 1 ms (AC, VM-3) or 0.5 ms (VW) of the scenario's θ range means that a result near β may take the value of the
  adjacent interval. Restarts with such breakpoints (number of breakpoints):

| Run | VM-3: in [A3 − 1 ms, A2 + 1 ms] | VW: in the exact band ± 0.5 ms |
|---|---|---|
| Public-API | 1 (1), 5 (10) | 1 (1), 2 (6), 3 (7), 4 (9), 5 (10), 6 (11), 7 (13), 8 (14), 9 (15), 10 (7), 11 (10), 12 (13) |
| Base (historical) | 6 (12), 8 (14), 10 (7), 11 (10), 12 (13) | 6 (12), 8 (14), 10 (7), 12 (13) |
| Bounded (historical) | 5 (3), 6 (7), 7 (13), 10 (7) | 6 (12), 7 (13), 10 (7) |

- The VM-3 results of every restart not listed, including public-API restart 11 (no such breakpoint), are unaffected by the rounding.
  The AC ranges [−160 s, A2] contain many S-anchored breakpoints; they were not enumerated.
- Whether any reported AC, VM-3 or VW result changes at these points was not evaluated (§14 A1).

N1 (END truncation; found by the rev5.5 checks; not in any earlier revision).
- END is written by `date +%s` after `sleep 75` (trials.sh:9–11) and is truncated: H(t_END) ∈ [END, END + 1).
- For the last restart nxt = END (ac14_eval2.py:24) and the loop end is min(nxt, T + 75) (line 28).
- END − T_12 [D]: public-API 75.189 s (T + 75 binds; unaffected); base 74.281 s; bounded 74.700 s.
- For base and bounded restart 12 the real loop end lies between END − T_12 (± 0.5 ms) and 75 s. Exactly one step, alignment +0 s at
  T + 60 s (ph + kD + 15 = 75), may or may not belong to the loop; the archived evaluator does not count it.
- Its classification, and whether counting it changes either restart's reported results, were not evaluated (§14 A2). Bounded restart 12
  is reported passing in VM-3 and VW.

R5 (event matching on the historical logs). The rev3 rule as reinstated in §4, with Docker stamps searched in [S_i − 2 s, T_i + 2 s] for
"Received signal from OS" and "Shutdown complete." and in [T_i − 2 s, nxt_i + 2 s] for "Starting otelcol..." and "Starting GRPC server",
one line each, each pair from one service.instance.id and the two IDs distinct: unique in all 36 restarts [D]. The 2 s tolerance is a
review choice, proposed in §4, not approved.

R8 (L2 endpoint). Base restart 11: c_done − T = −90.146 s exactly ("Shutdown complete." c = 18:53:39.399 at base_collector.log:99;
T = 1797360909.545 at trials_base.log:12) [D from A]. c_done − T, A1, A2 and A3 for every restart are in checks/math_checks_rev5_5.stdout;
public-API restart 11's values (−90.170, +0.112660804, +0.264662555, −0.170) agree with §7.3 and §7.5.

L6 inputs [D]. raw_samples_pub.json, raw_samples_base.json and raw_samples_bounded.json hold 515, 469 and 499 sample values. Every
timestamp is a JSON number on the 1 ms grid; every value is a JSON string with an integer value; in all three runs the embedded log
equals the trials_*.log file.

### 7.7 The 34 verdict-changing points (L6 condition)
Source [R✓]: audit_points_v8b_verdict_points.txt, rebuilt in rev5.5 from the session transcript 14d49d68-3951-4621-bd44-1e317ed1718a
(tool result of 2026-12-17T20:30:02Z); SHA-256 3bdf4f380789e6ab51dd1dd1a3d9b218e2ae40c443307c9dcc23caa5526fa139, equal to the recorded hash.
Kind: C = D60 classification, W = T-anchored witness. Range, labels as in audit_points_v8.py:44–45: OBS = [−160 s, A2] (C: AC; W: AC-T);
L = [c_done − T, A2] (VM-1/VM-2). [DEC] = the exact decimal value at β (the interval below). [FLT-H] = the archived float evaluator at
float(β), historical; in all 34 it equals the value of the interval above β. Both are kept; neither replaces the other.

| Run | Restart | Kind | Range | β (s) | [DEC] | [FLT-H] |
|---|---|---|---|---|---|---|
| Public-API | 1 | C | OBS | −95.383 | PASS | FAIL |
| Public-API | 1 | C | OBS | −5.383 | FAIL | PASS |
| Public-API | 1 | W | OBS | −49.383 | no W | W |
| Public-API | 1 | W | OBS | −5.383 | W | no W |
| Public-API | 1 | W | L | −5.383 | W | no W |
| Public-API | 4 | C | OBS | −156.518 | FAIL | PASS |
| Public-API | 4 | C | OBS | −6.521 | FAIL | PASS |
| Public-API | 4 | W | OBS | −156.518 | W | no W |
| Public-API | 4 | W | OBS | −6.521 | W | no W |
| Public-API | 4 | W | L | −6.521 | W | no W |
| Public-API | 7 | C | OBS | −11.550 | FAIL | PASS |
| Public-API | 7 | W | OBS | −145.554 | no W | W |
| Public-API | 7 | W | OBS | −11.550 | W | no W |
| Public-API | 7 | W | L | −11.550 | W | no W |
| Public-API | 12 | C | OBS | −10.589 | FAIL | PASS |
| Public-API | 12 | W | OBS | −10.589 | W | no W |
| Public-API | 12 | W | L | −10.589 | W | no W |
| Base (historical) | 2 | C | OBS | −132.524 | FAIL | PASS |
| Base (historical) | 4 | W | OBS | −129.939 | W | no W |
| Base (historical) | 4 | W | OBS | −103.939 | no W | W |
| Base (historical) | 11 | W | OBS | −143.116 | W | no W |
| Bounded (historical) | 1 | C | OBS | −124.738 | FAIL | PASS |
| Bounded (historical) | 1 | C | OBS | −4.735 | FAIL | PASS |
| Bounded (historical) | 1 | W | OBS | −124.738 | W | no W |
| Bounded (historical) | 1 | W | OBS | −4.735 | W | no W |
| Bounded (historical) | 1 | W | L | −4.735 | W | no W |
| Bounded (historical) | 4 | C | OBS | −144.981 | PASS | FAIL |
| Bounded (historical) | 4 | C | OBS | −4.984 | FAIL | PASS |
| Bounded (historical) | 4 | W | OBS | −98.981 | no W | W |
| Bounded (historical) | 4 | W | OBS | −4.984 | W | no W |
| Bounded (historical) | 4 | W | L | −4.984 | W | no W |
| Bounded (historical) | 7 | C | OBS | −7.353 | FAIL | PASS |
| Bounded (historical) | 7 | W | OBS | −7.353 | W | no W |
| Bounded (historical) | 7 | W | L | −7.353 | W | no W |

No point lies in a VM-3 range or a V-W band. Base restart 11 at β = −143.116 s is the only point with restart index 11 (§7.1).

## 8. Worked example (pilot restart 1; out/r2_worked_example_pilot01_v3.txt)
Recorded: the stop command (S → R) changed h by +0.0026 ms. The 70 T → OK readings are 35 attempts × (send, receipt) pairs of
adjacent, unbracketed wall and monotonic reads, and the gap between the two reads in each pair was not measured. They establish that,
at those 70 instants, h − h_T was in [0, +0.0048] ms, plus that unmeasured gap. They establish nothing about the 5–45 ms between
samples, the R → T outage (no reading links R and T), or the time after OK. The pilot's ε is therefore unknown, and ε = 0 is a
hypothesis only. With ε = 0: lifecycle-only check [−0.217040, +0.059317]; full check [−0.006668, +0.059317], slack 66.0 ms.
With ε = 5 ms: lifecycle-only check [−0.222040, +0.064317]; full check [−0.011668, +0.064317], slack 76.0 ms.
The example does not establish the pilot's actual offset or that ε ≤ 5 ms held.

## 9. Evidence (rev2 list restated in full, with the rev4 additions)
Everything goes under the TB folder's out/, never in the repository, and every file is created with no-overwrite:
- out/<label>.jsonl: the meta record, the positive control, then one record per restart: all attempts, the negative control, the S/R/T/OK
  wall-monotonic triples (pairs_ns), eps_ms, xcheck_excluded, D_upper_s, D_accept_lo_s, D_ready_lo_s, U_ms, success_rtt_ms and the
  verdict; then an ABORT or end record;
- `docker logs --timestamps` of every tbq35 service;
- Prometheus exports for every trial/attempt label;
- analysis output (tb_analyze.py [N]; §13 B1);
- R2 output in its own file (script [N]; §13 B2);
- MANIFEST_tb.sha256 over all of the above.

## 10. Procedure (self-contained; consolidated by rev5.4 from rev2, rev3, rev4 and the reconstructed harness; nothing new is introduced)
Sources:
- PROTOCOL_TB_rev2.md [R✓ 4ca035c4…], PROTOCOL_TB_rev3.md [R✓ b6f6837c…], PROTOCOL_TB_rev4.md [R✓ 12ac0eb8…];
- tb_run.py [R✓ b3e777cd…], otlp_probe.py [R✓ c3a123b3…], compose.tb.yaml [R✓ bc096cee…]; full hashes in §11.
Where the code and the documents differ, both are given and the difference is listed in §13. Approval records exist only in session
transcripts [T]: R1, Option 1, the sequential probe, tbq35, the 30 × 30–150 s design, and B1's source basis.

10.1 Verdict.
- Per restart: D_upper = OK receipt − T_mono (monotonic; tb_run.py:62). PASS iff D_upper ≤ 0.600 s.
- If the successful attempt's RTT > 50 ms or U > 50 ms, the verdict is NONE, the run aborts (S4) and TB stops (tb_run.py:69, 74, 77).
- TB PASS iff all 30 restarts have a verdict and D ≤ 0.600 s, no control fails, no measurement is missing or ambiguous, every accepted
  trial metric is in Prometheus, and no negative-control metric is (rev3 §1).
- Recorded quantities (tb_run.py:62–63, 70):
  - D_accept_lo = OK send − T_mono;
  - D_ready_lo = last failed send − T_mono (T_mono if there was no failed attempt);
  - U = OK receipt − last failed send (OK receipt − T_mono if there was no failed attempt).

10.2 Stack (tbq35; rev2 "Stack", compose.tb.yaml).
- Images: compose.tb.yaml names them by tag only (lines 9, 15, 21–23): prom/prometheus:v3.4.0, otel/opentelemetry-collector:0.128.0,
  ac14_pub-order, ac14_pub-payment and ac14_pub-inventory (all :latest); pull_policy never. The required image IDs are in §11; no
  procedure step or harness check compares them (§13 B6).
- Configs: ./config/collector.yaml and ./config/prometheus.yml, mounted read-only, byte-identical to the evidence archive (§11).
- Differences from e0q35, all for measurement only:
  - the Collector publishes 127.0.0.1:14317 → 4317;
  - Prometheus publishes 127.0.0.1:19095 → 9090;
  - the project and network are named tbq35;
  - host-probe OTLP traffic (service.name tb-probe-host, metric tb_probe_host).
- The pilot's in-network probe (probevm) is removed; its stopped container remains.
- e0q35's containers and volume are never started, modified or removed.

10.3 Commands (rev2 "Commands"). Lifecycle stop only, never down, rm or volume prune.
- Up: `docker compose -p tbq35 -f compose.tb.yaml up -d`, then 90 s warm-up.
- Run: `.venv/bin/python -I tb_run.py tb 30 <seed>`. The seed is unspecified (§13 B4). Prerequisites: tb/out/ exists and the .venv is
  recreated (§13 B5, B13).
- After: `docker logs --timestamps` for every tbq35 service; tb_analyze.py [N]; the R2 cross-check [N]; SHA-256 manifest.
- Stop: `docker compose -p tbq35 -f compose.tb.yaml stop`.

10.4 Sequence (tb_run.py:26–79).
Before the first restart:
- Write a meta record with all limits and the seed.
- Positive control: one Export, trial <label>-pos, attempt 0. It must be accepted, otherwise S2 (lines 29–31).

For each restart i = 1…30, trial = <label>-NN:
1. outage = U(30, 150) s from the seeded RNG, rounded to 1 ms.
2. Bracketed read at S; `docker compose stop collector`; bracketed read at R. S1 if the stop fails or the Collector is still running.
3. Sleep for the outage.
4. Negative control: one attempt, attempt = −1. S2 if it is accepted. Then wait 5 ms.
5. T_mono, then T_wall, then T_mono2, then launch `docker compose start collector` (lines 43–44). D uses T_mono.
6. Probe loop: one attempt at a time; the next attempt starts 5 ms after the previous one completes. A new attempt starts only while
   less than 5 s have passed since T_mono (line 47); the loop ends at the first OK.
   - S5 if an Export returns OK with rejected points.
   - S3 if no attempt returned OK. An attempt started before T_mono + 5 s whose OK arrives later is accepted (§10.8 H-5).
7. Wait for the start CLI (proc.communicate(timeout=60), line 54). S1 if it exits non-zero or the Collector is not running (line 59).
   If it has not finished after 60 s, an uncaught exception ends the run with no S1 and no ABORT record (§10.8 H-1).
8. Compute D_upper, U, RTT and ε (§3). Record xcheck_excluded = ε > 5 ms.
9. Record the trial, then apply the verdict rule of §10.1 (S4).
10. Dwell 30 s.

After the last restart: write an end record.

10.5 Probe (otlp_probe.py).
- One synchronous Export per attempt, from a single thread. The in-flight counter is asserted to stay ≤ 1.
- A brand-new channel per attempt: local subchannel pool, retries disabled, reconnect backoff 1 ms. The channel is closed before the
  attempt returns.
- Timeout 40 ms; spacing 5 ms after completion.
- Acceptance = Export returns OK with 0 rejected points.
- Each data point carries the labels trial and attempt; service.name is tb-probe-host and the metric is tb_probe_host.
- Recorded instants: create, send and recv (monotonic and wall), done, and recv_mono2.

10.6 Stop conditions.
- S1: compose stop/start non-zero exit, or wrong running state. Hangs and timeouts are not detected (§10.8 H-1, H-2).
- S2: positive control fails, or negative control accepted.
- S3: no attempt returned OK (for the 5 s boundary see §10.4 step 6 and §10.8 H-5).
- S4: OK RTT or U above 50 ms (verdict NONE).
- S5: OK with rejected points.
- S6: retired by R1. A wall-clock jump never aborts; it only excludes the restart from R2.
- S7: in-flight counter above 1. This is an assertion; it ends the run with no ABORT record (§10.8 H-3, §13 B8).
- Post-run, the run is invalid with no verdict if any OK attempt is missing from Prometheus, or if any negative-control data point is
  present (rev2). This check is not implemented (§13 B1).

10.7 Wall clock: R1 as in §3. R2 as in §4–§6, diagnostic only. Its rule's approval is not recorded (§13 B2).

10.8 Harness behaviour outside the stop conditions (rev5.5, R4; read from the [R✓] code; the harness is not changed).
- H-1 Start-CLI timeout. proc.communicate(timeout=60) (tb_run.py:54) raises subprocess.TimeoutExpired, which is not caught: no S1, no
  ABORT record, the trial record (lines 55–58) is never built, and the `docker compose start` child is not killed.
- H-2 No timeouts. `docker compose stop` (line 35) and `docker inspect` (line 23) run without a timeout. A hang blocks the run, and no
  stop condition detects it.
- H-3 Uncaught exceptions. The S7 assertion (otlp_probe.py:31), H-1, an OSError (for example a missing docker binary), any gRPC
  exception not derived from grpc.RpcError (otlp_probe.py:38 catches only RpcError) and an interrupt all end the run with a traceback.
  The jsonl then has neither an ABORT nor an end record; tb_analyze.py (§13 B1) would have to treat such a file as an invalid run.
- H-4 No cleanup. abort() (line 17) writes the record and exits. After S5 (line 50) the start-CLI child (line 44) may still be running
  and is not waited for; after S1 at line 37 or S2 at line 40 the Collector is left stopped. No path restores or stops the stack, so its
  state after any abort is undefined and must be checked (separate authorization) before a rerun.
- H-5 S3 boundary. The 5 s deadline is tested before each attempt (line 47). An attempt started before T_mono + 5 s can return OK up to
  its 40 ms timeout later; that OK is accepted, the restart gets a verdict (FAIL, since D > 0.600 s) instead of S3, and the run goes on.
- H-6 S1 detects a non-zero exit and the running state only (lines 37, 59), not hangs (H-2) or timeouts (H-1).
The per-restart verdict rule (§10.1) is implemented as stated (lines 62–74). The TB-level verdict, the Prometheus confirmation and the
post-run invalidity checks are not implemented (§13 B1).

10.9 Feasibility risk of the U limit (rev5.5, R10).
- U = OK receipt − last failed send (tb_run.py:63). If the last failed attempt ended at its 40 ms deadline (DEADLINE_EXCEEDED;
  otlp_probe.py:34, 39), then U ≥ 40 ms + channel close + the ≥ 5 ms sleep (tb_run.py:52) + channel creation + the OK attempt's
  send-to-receipt time. This assumes gRPC does not report the deadline before 40 ms [S].
- U ≤ 50 ms then needs those last three terms to total at most about 5 ms; otherwise the restart is NONE and TB stops (S4). An attempt
  refused at once (UNAVAILABLE) has no such floor.
- rev2 recorded this as an open decision (rev2 "Open decision: U limit vs 40 ms timeout"); Option 1 resolved it by accepting S4 [T].
- The evidence that measured how often the last failed attempt times out, and the OK RTTs (pilot and validation outputs), is lost
  ([L]/[L-]). No surviving record quantifies the risk. It is a risk of an inconclusive TB (NONE), not of a wrong verdict (§13 B15).

## 11. Required external artifacts (exact hashes)
| Artifact | SHA-256 / ID | Status |
|---|---|---|
| tb_run.py | b3e777cdc8b01d57352fdee39a53394511206e615530c8330b374d0b8f8d36d8 | R✓ |
| otlp_probe.py | c3a123b3968848b3348885f7ade0e6d62c03c499220de21ea092ab21b0749a0d | R✓ |
| compose.tb.yaml | bc096cee215821324e06cc3becc63209fc001022e5ab40a1a6d07506d569229d | R✓ |
| config/collector.yaml | 70923a94568baf526e87dfab347930354b3f0eeaefcb655ed933bd1c5ffa0667 | A (evidence public-api-sdk-1.46.1/collector.yaml) |
| config/prometheus.yml | e247dbae3fc1dfc75f892c77435da95f2b756a79a32e0a8fbe01cbdd46ca2956 | A (evidence public-api-sdk-1.46.1/prometheus.yml) |
| prom/prometheus:v3.4.0 | sha256:78ed1f9050eb9eaf766af6e580230b1c4965728650e332cd1ee918c0c4699775 | T (image ID; not re-checked) |
| otel/opentelemetry-collector:0.128.0 | sha256:580cc87f5ea6c9e3969c37f3c5394b7a8385abb8189df0ddc63b9575a00f52fc | T |
| ac14_pub-order:latest | sha256:76331d38bb02b2c679f8b1bd01aa1ab872c0f77a0ee01d992e174f3ee409e99a | T |
| ac14_pub-payment:latest | sha256:264d99ec4ec872eba91e3202f918bc812c7e57db09e875c645a8457b5d4be28b | T |
| ac14_pub-inventory:latest | sha256:ae7e57ba12d7a77a2bf5147e82c069edce61a1601cf51614980a4a05f20f3fa8 | T |
| e0q35 Prometheus volume (must stay untouched) | 4fa4ac9d0de1c852ef70f8d8d1ea50f43c8cb2f93417cefc64f90ebd55a61e9d | T (volume name) |
| Python environment | uv venv, ~/.local/bin/python3.12; grpcio==1.86.1, opentelemetry-proto==1.46.1 (protobuf 7.37.0 resolved) | T; no lockfile (§13 B5) |
| Source verification (basis of §4 timestamp semantics) | src/SOURCE_VERIFICATION.txt c98aa2fec40c15be794e47cff0faffc632169a4361c078bcc6322685bdfc29e8 | R? |
| Evidence MANIFEST.tsv | 565511be7dc0aacdd77af2d3183bf4b7761352430ef1a0be130f5ad0125db4d1 | A |
| PROTOCOL_TB_rev2.md / rev3.md | 4ca035c4ae62145c42d54539a788fe324635b84d7314603cdbd90afe2cadd45b / b6f6837c55ef7d8d9e7b2004723b4abe775df7eb22b40165356ea86e203c0773 | R✓ |
| tb_analyze.py; R2 script | — | N (never written) |

## 12. Provenance and reproducibility (H2)
Labels:
- [A] committed evidence.
- [R✓] reconstructed from the session record, matching a recorded SHA-256.
- [R?] reconstructed, with no recorded hash.
- [L] lost, hash recorded.
- [L-] lost, no hash recorded.
- [N] never written.
- [T] exists only as a quotation in a session transcript.

A reconstruction is never an original. A matching hash shows equal bytes, not correctness or approval. The file-level register is
recovery/RECOVERY_REGISTER.md in the rev5.4 review folder.

(a) Re-derived from [A] during the read-only forensic review of 2026-12-18. The computation can be repeated from [A]; its results were
printed only and saved as no file:
- the public-API restart 11 line at θ = 0 (13/15, FAIL; run 11/12; alignments +0 s and +1 s witness; the §7.3 step table);
- c_done − T and A2 (§7.5 L2), and the public-API V-W band [−1.009, +0.102];
- the alignment +0 s witness at all 77 exact points of [−90.170, A2], with code pairs R2/R2, R2/R3 and R3/R3;
- the AC-T transition at −112.826;
- the float tie at −158.82599985599518;
- base restart 11 at −143.116, in both the exact and float models;
- the five public-API count-only points;
- base β = −0.123 (7 → 8).

(b) Reproducible in principle but not re-run. The audit chain v5 → v6 → v7 → v8 → v8b → v8c and the §5 simulation
(r2_jump_verification.py [R?]) can be regenerated from the reconstructed scripts and [A]. If the regenerated outputs equal the recorded
[L] hashes, that would also validate the two [R?] scripts they depend on (offset_sweep.py, audit_recheck_v5.py). Re-running needs
separate authorization.

(c) Transcript-only [T]:
- every §7 table cell not covered in (a);
- the counts 171,247, 1,123, 1,089, 320,500 and 20,664 (rev5.5: the 34 verdict-changing points are now listed from an [R✓] file,
  §7.7);
- the §5 simulation counts;
- the §8 pilot figures;
- the pilot and validation findings;
- the rev3 §4 source facts;
- the image IDs and package versions;
- all approvals.

(d) Added by rev5.5 [D] (rev5.5 review folder; read-only on [A] or synthetic; no evaluator, Docker or experiment run):
- checks/math_checks_rev5_5.py 51042230d84fcf693341fa5e8922786727501a43938b22d79a6add164ef4c910, stdout 1e94285029780342022c578b774bb5c1236c15683b6a558b9e842535823d4d69;
- checks/r1_logic_check.py a98c71aece0c2f4cd6039c1f6d63fc416e0247bc9c0bea924cdbef70311412d4, stdout 0f61783d8b9b1938ad106e1bfae4ade5c1baf1ab90781925d852351e57ce7356;
- recovered/audit_points_v8b_verdict_points.txt 3bdf4f380789e6ab51dd1dd1a3d9b218e2ae40c443307c9dcc23caa5526fa139 [R✓].

## 13. Open blockers (execution cannot be considered until each is resolved)
- B1. tb_analyze.py was never written. Without it there is no post-run Prometheus confirmation of every accepted attempt, no check that
  negative-control data is absent, and no statistics, so a TB PASS (§10.1) cannot be established.
- B2. The R2 post-run script was never written, and approval of the R2 rule (§4) is not recorded.
- B3. The R✓ harness equals the recorded bytes, but it has not been reviewed or approved as code. The pilot ran pilot_v1, not this
  version.
- B4. The seed is unspecified.
- B5. The Python environment has no lockfile or wheel hashes; only two packages are pinned.
- B6. The Docker-side state is unverified: the image IDs (compose.tb.yaml uses tags only; §10.2), e0q35 being untouched, the tbq35
  leftover containers and the stack state after the pilot. The Docker daemon was found running during the 2026-12-18 archive copy (not
  started by Claude [T]); its state was not inspected for rev5.5. Checking needs separate authorization for Docker commands.
- B7. tb/config/ must be recreated from the evidence bytes in §11.
- B8. The harness handles timeouts, exceptions and aborts incompletely (§10.8 H-1 to H-6): no ABORT record for an S7 assertion
  (otlp_probe.py:31), a start-CLI timeout (tb_run.py:54) or any other exception; no timeout on compose stop or docker inspect; no
  cleanup of the start-CLI child or of the stack after an abort.
- B9. The Prometheus confirmation queries (selectors, time range) are specified nowhere. Probe data points carry host wall-clock
  stamps (otlp_probe.py:18) and reach Prometheus through the Collector's batch processor and otlphttp/prom exporter (collector.yaml),
  so the query range must be in host time and allow for the batch flush. Metric and label names after Prometheus' OTLP translation
  are unverified.
- B10. Post-run evidence collection (logs, exports, manifest) is manual and unscripted.
- B11. The rev5.4 and rev5.5 corrections (V7, H-C and H-X, M1 and R2, M2 and R3, the lifecycle-check note, §10.8) need review. L6 was
  decided on 2026-12-18 with conditions (§7.5); that decision does not approve rev5.5.
- B12. Any conclusion resting on class (b) or (c) results needs either a regenerated, hash-matched output or an explicit acceptance as
  transcript-only.
- B13. Prerequisites that no step creates: tb/out/ must exist (tb_run.py:14–15 opens out/<label>.jsonl with mode "x"), and the .venv
  must be recreated (lost, [L-]; §11).
- B14. The event-matching rule (§4) is reinstated as a proposal; it and its tolerance τ = 2 s need approval together with the R2 rule (B2).
- B15. The U limit may make TB inconclusive (§10.9); no surviving evidence quantifies the risk.

## 14. Open analysis items (historical audit; not TB execution blockers)
- A1 (R3). Whether any reported AC, VM-3 or VW result changes within 1 ms (VW: 0.5 ms) of the S-anchored breakpoints of §7.6 R3.
- A2 (N1). Whether counting the alignment +0 s step at T + 60 s changes base or bounded restart 12's reported results.
- A3 (R1). The VW passes and counts rest on H-C and H-X over each restart's whole evaluated real interval; nothing in the archive tests
  them.
Each needs either the archived evaluator run on [A] (an analysis of archived data; separate authorization) or an explicit acceptance of
the limitation.

## 15. Finding-resolution matrix (second independent review of rev5.4; rev5.5)
Status values: Resolved = the text is corrected and the correction was checked; Documented = the text now states the behaviour or risk,
which itself is unchanged; Partly resolved / Open = see §14.

| ID | Review severity | rev5.5 change | Independent check | Status |
|---|---|---|---|---|
| R1 | High | §7.2 rows 2–3, §7 D58 (C), §7 VW bullet, §7.5 notation, §7.6 R1; rev5.4's H7 withdrawn; H-C and H-X on real intervals | r1_logic_check K1–K6 | Resolved as a statement; H-C and H-X are unverified assumptions [S]; A3 open |
| R2 | Medium | §7 VW bullet, §7.2 row 1, §7.5 M2, §7.6 R2 table, exact base and bounded endpoints in the §7 table | Bands recomputed exactly from [A]; binding terms identified | Resolved |
| R3 | Medium | §7 outage-window bullet, §7.2 row 3, §7.5 M2 rewritten, §7.6 R3 | Step sets, loop ends and S-anchored breakpoints counted exactly from [A] | Partly resolved: claim corrected and exposure quantified; effect on results open (A1) |
| R4 | Medium | §10.4 steps 6–7, §10.6, §10.8 H-1 to H-6, §13 B8 | Read against tb_run.py and otlp_probe.py line by line | Documented; harness behaviour unchanged (B8) |
| R5 | Medium | §4 event-matching rule reinstated as a proposal with τ = 2 s | Applied to all 36 historical restarts: unique matches | Reconciled; approval open (B14) |
| R6 | Low | §7 V7 scope (T − 20 to T + 75 s), W dependency text, D58 (C) notation | Validator text checks | Resolved |
| R7 | Low | §7.5 L6 replaced by the decision record and normative inputs; §7.7 lists the 34 points | Input representation verified from [A]; 34 rows equal the [R✓] file | Resolved under the decision's conditions |
| R8 | Low | §7.1 scope paragraph, §7.5 L2, §7.6 R8: −90.146 s | Recomputed from [A] | Resolved |
| R9 | Low | §10.2 images by tag, §10.3 prerequisites, §13 B6, B9, B13 | Read against compose.tb.yaml, otlp_probe.py, collector.yaml | Documented |
| R10 | Low | §10.9, §13 B15 | Bound derived from the code; no evidence survives | Documented; risk open |
| N1 | (new) | §7.6 N1, §14 A2 | END − T_12 computed from [A] | Open |
| L6 | decision | §7.5 L6, §7.7 | As R7 | Decision recorded; not an approval of rev5.5 |

Findings of the first audit (C1, H1, H2, M1–M4, L1–L7) keep their rev5.4 resolutions, amended where R1–R9 apply (H1: R1; M1: R2;
M2: R3; M4: R6; L2: R8; L6: R7; C1: R4, R5, R9).
