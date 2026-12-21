"""M1: exhaustive exact-decimal [DEC] analysis of A1 (S/T rounding) and A2 (END truncation) on the archived evidence [A].

Offline and read-only: reads the committed evidence; writes one JSON and one text summary to --out (new files, mode x).
No Docker, no network, no experiment. Normative arithmetic per rev5.5 §7.5 L6: exact decimals; the frozen rule code is unchanged.

Evaluator ([DEC]). ac14_eval.py's head (everything before "worst_all, fails, rows") and ac14_eval2.py's loop (everything after
"exec(head, g)\n") are read from the evidence folder and exec'd verbatim, exactly as offset_sweep.py / audit_exact_v6.py do, with:
  - the sample series injected as exact decimals (JSON number literals read with parse_float=Decimal; values, which are JSON strings
    holding integers, as int; summed per timestamp exactly), mapped x -> x - theta exactly;
  - the name float bound to Decimal in the exec namespaces, so the trial log's S and T strings parse exactly, and float("inf") /
    float("nan") in the eval2 loop become Decimal infinities / NaN (they occur only in printed figures, never in a verdict);
  - the eval2 trial loop restricted to one trial, the same one-line text change audit_exact_v6.py makes (E2ONE); every per-trial
    computation is unchanged. The step code ev() keeps its float accumulator `inc = 0.0`: it sums integer differences only, which is
    exact in binary floating point for these magnitudes (< 2^53), so no rounding enters.
Inputs varied (never the code): S_i -> S_i + eps (A1) and END -> T_12 + 75 (A2), substituted into the parsed trial list / end value.

A1 model (rev5.5 §7.5 M2, §7.6 R3). T-anchored windows see phi_T, outage windows (S-anchored) see phi_S = phi_T + eps:
  AC, VM-3 : phi_T = theta_i (exact against the recorded T_i), eps = dT_i - dS_i, |eps| <= 1 ms; theta_i ranges exactly as stated.
  VW       : phi_T = theta_run - dT_i, phi_S = theta_run - dS_i, |dT|, |dS| <= 0.5 ms. Superset used here: phi_T in
             [L - 0.5 ms, min(U + 1 ms, A2_i)], |eps| <= 1 ms (the band edges themselves move by up to 0.5 ms; §7.6 R2).
Exhaustiveness. Every window edge and sample stamp is on the 1 ms lattice, so the T-part is constant on each cell (b - 1 ms, b] of
phi_T and the outage part on each such cell of phi_S (window indicator 1 on (x - b_hi, x - b_lo]; exact arithmetic). With
|eps| <= 1 ms the reachable (phi_T cell, phi_S cell) pairs are the same cell or adjacent cells. A result can therefore differ from
the unperturbed one only across an S-anchored breakpoint b; both adjacent pairs are evaluated at lattice representatives:
(phi_T = b, eps = +1 ms) and (phi_T = b + 1 ms, eps = -1 ms), each with its unperturbed reference (eps = 0). The unperturbed
value set of each range is evaluated piecewise between all breakpoints (T- and S-anchored), plus both range ends, as v6 does.
Loop end and outage step set: nxt - T >= 75 s by more than 1 ms for every restart i < 12 and T - S - 27 is >= 0.18 s from an
integer (both checked below), so eps changes neither; for restart 12, END is handled by A2.

A2 model (rev5.5 §7.6 N1). For restart 12 the loop end is min(END, T + 75); END is truncated (H(t_END) in [END, END + 1)).
Only the alignment +0 s step at T + 60 can change. Both cases are evaluated exhaustively over every scenario range:
END as recorded (step not counted; the historical evaluation) and END := T_12 + 75 (step counted; every END >= T_12 + 75 is
equivalent because the loop end is min(END, T + 75)). The A1 perturbation of restart 12 is evaluated under both cases.
The float evaluator [FLT] is also run for both cases at the same representative points (historical implementation).
"""
import argparse, contextlib, datetime as dt, io, json, os, re, sys, time
from decimal import Decimal as D
MS, HALF = D("0.001"), D("0.0005")
ap = argparse.ArgumentParser(); ap.add_argument("--evidence", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--v6json", required=True, help="regenerated audit_exact_v6.json (hash-matched [FLT-H] reference)"); a = ap.parse_args()
EV = a.evidence.rstrip("/") + "/"
RUNS = {"pub": ("public-api-sdk-1.46.1/raw_samples_pub.json", "public-api-sdk-1.46.1/collector.log", "public-api-sdk-1.46.1/trials_pub.log"),
        "base": ("sdk-1.29.0-private-internals/raw_samples_base.json", "sdk-1.29.0-private-internals/container_logs/base_collector.log",
                 "sdk-1.29.0-private-internals/trials_base.log"),
        "bounded": ("sdk-1.29.0-private-internals/raw_samples_bounded.json", "sdk-1.29.0-private-internals/container_logs/bounded_collector.log",
                    "sdk-1.29.0-private-internals/trials_bounded.log")}
SRC = open(EV + "public-api-sdk-1.46.1/ac14_eval.py").read(); HEAD = SRC[:SRC.index("worst_all, fails, rows")]
HEAD = HEAD.replace("S = {h: raw(s) for h, s in SEL.items()}", "S = {h: _agg(_raw[h]) for h in SEL}")   # = ac14_eval2.py --json, line 11
E2 = open(EV + "public-api-sdk-1.46.1/ac14_eval2.py").read(); E2T = E2[E2.index("exec(head, g)\n") + len("exec(head, g)\n"):]
LOOP = "for i, (out, stop, t) in enumerate(trials, 1):"; assert E2T.count(LOOP) == 1
E2ONE = E2T.replace(LOOP, "for i, (out, stop, t) in [(ONLY, trials[ONLY - 1])]:")                       # = audit_exact_v6.py, line 27
def ts(s):   # RFC 3339 stamp -> exact Decimal epoch seconds (same as audit_exact_v6.ts)
    b, f = s.rstrip("Z").split("."); return D(int(dt.datetime.strptime(b, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())) + D("0." + f)
def parse(line):   # = audit_exact_v6.parse
    return {"v": re.search(r"(PASS|FAIL)\s*$", line).group(1), "worst": int(re.search(r"steps \d+-(\d+)", line).group(1)),
            "within": int(re.search(r"within limit\s+(\d+)/15", line).group(1)), "oh": int(re.search(r"healthy (\d+) \|", line).group(1)),
            "relapse": int(re.search(r"relapses (\d+)", line).group(1))}
class Run:
    def __init__(self, name, exact):
        rs, cl, tl = RUNS[name]; self.name, self.exact, self.memo = name, exact, {}
        raw = json.loads(open(EV + rs).read(), parse_float=D) if exact else json.load(open(EV + rs))
        num = D if exact else float
        def _agg(res):
            pts = {}
            for s in res:
                for t_, v in s["values"]:
                    k = D(t_) if exact else float(t_); pts[k] = pts.get(k, 0 if exact else 0.0) + (int(v) if exact else float(v))
            return sorted(pts.items())
        g = {"__name__": "x", "_agg": _agg, "_raw": raw["series"], "open": lambda *x, **k: io.StringIO(raw["log"]), "float": num}
        argv = sys.argv; sys.argv = ["x", "-", "-"]; exec(HEAD, g); sys.argv = argv
        self.g, self.S0, self.trials0, self.end0, self.num = g, {h: list(v) for h, v in g["S"].items()}, list(g["trials"]), g["end"], num
        L = open(EV + tl).read(); self.up = int(re.search(r"UP=(\d+)", L).group(1)); self.END = int(re.search(r"END=(\d+)", L).group(1))
        self.trD = [(int(o), D(s), D(t)) for o, s, t in re.findall(r"outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", L)]
        E = {"sig": [], "done": [], "start": []}
        for l in open(EV + cl):
            q = l.split()
            for kk, n in (("Received signal from OS", "sig"), ("Shutdown complete.", "done"), ("Starting otelcol...", "start")):
                if kk in l: E[n].append((ts(q[0]), ts(q[1])))
        self.A2 = [min(E["start"][k + 1][0], E["start"][k + 1][1] + MS) - T for k, (o, S, T) in enumerate(self.trD)]
        self.A1 = [min(E["sig"][k][0], E["sig"][k][1] + MS) - S for k, (o, S, T) in enumerate(self.trD)]
        self.A3 = [E["done"][k][1] - (T - o) for k, (o, S, T) in enumerate(self.trD)]
        self.L = E["start"][0][1] - (self.up + 1); self.U = min(min(x, y) for x, y in zip(self.A1, self.A2))
        self.xs = sorted({D(repr(x)) if not exact else x for v in self.S0.values() for x, _ in v})
    def classify(self, i, phi, eps=D(0), end=None):
        """eval2 limit 1 and 2 for restart i at sample offset phi, with S_i -> S_i + eps and optionally END -> end (memoized)."""
        key = (i, phi, eps, end)
        if key not in self.memo: self.memo[key] = self._classify(i, phi, eps, end)
        return self.memo[key]
    def _classify(self, i, phi, eps, end):
        o_, stop_, t_ = self.trials0[i - 1]; n = self.num
        phi_, eps_ = (phi, eps) if self.exact else (float(phi), float(eps))
        tr = list(self.trials0); tr[i - 1] = (o_, stop_ + eps_, t_)
        self.g["trials"] = tr; self.g["end"] = self.end0 if end is None else (end if self.exact else float(end))
        self.g["S"] = {h: [(x - phi_, v) for x, v in self.S0[h] if stop_ - 170 <= x <= t_ + 77] for h in self.S0}
        res = []
        for lim in (1, 2):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf): exec(E2ONE, {"g": self.g, "limit": lim, "float": n, "ONLY": i})
            line = [l for l in buf.getvalue().splitlines() if re.match(rf"\s*trial\s+{i}:", l)][0]; res.append(parse(line))
        self.g["trials"], self.g["end"] = self.trials0, self.end0
        return (res[0]["v"], res[1]["v"], res[0]["worst"], res[0]["within"], res[0]["oh"], res[0]["relapse"])
    def edges(self, i, count_t60=False):
        o, S, T = self.trD[i - 1]; nxt = self.trD[i][1] if i < len(self.trD) else D(self.END)
        lim = D(75) if count_t60 else min(nxt - T, D(75))
        eT = {T + ph + k * 15 + off for ph in range(15) for k in range(6) if ph + k * 15 + 15 <= lim for off in (-20, 0, 15)}
        eS = {S + 12 + ph + k * 15 + off for ph in range(15) for k in range(20) if S + 12 + ph + k * 15 + 15 <= T for off in (-20, 0, 15)}
        return eT, eS
    def bps(self, E, lo, hi, closed=False):
        o = {x - e for x in self.xs for e in E}
        return sorted(b for b in o if (lo <= b <= hi if closed else lo < b < hi))
def lattice_up(v):   # smallest lattice point >= v (the representative of the cell containing v)
    q = (v / MS).to_integral_value(rounding="ROUND_CEILING"); return q * MS
def analyse(R, i, sc, lo, hi, ext_lo=None, ext_hi=None, end=None, count_t60=False):
    """Unperturbed value set on [lo, hi] (pieces), extended unperturbed set on [ext_lo, ext_hi] (VW), and every A1 pair."""
    eT, eS = R.edges(i, count_t60); elo, ehi = (lo if ext_lo is None else ext_lo), (hi if ext_hi is None else ext_hi)
    def pieces(a_, b_):
        cuts = [a_] + R.bps(eT | eS, a_, b_) + [b_]
        vals = {}; trans = []; prev = None
        for p, q in zip(cuts, cuts[1:]):
            c = R.classify(i, (p + q) / 2, end=end); vals.setdefault(c, (p, q))
            if prev is not None and prev[0] != c[0]: trans.append([str(p), prev[0], c[0]])
            prev = c
        for e_ in (a_, b_): vals.setdefault(R.classify(i, e_, end=end), (e_, e_))
        return vals, trans, len(cuts) - 2
    v0, tr0, nb = pieces(lo, hi)
    vext, trext, _ = pieces(elo, ehi) if (elo, ehi) != (lo, hi) else (v0, tr0, nb)
    sb = R.bps(eS, elo - MS, ehi + MS, closed=True)
    pairs, changed, d60flip, newvals = 0, [], [], set()
    allv = set(vext)
    for b in sb:
        for rep, eps in ((b, MS), (b + MS, -MS)):
            cell_lo, cell_hi = rep - MS, rep            # phi_T cell (cell_lo, cell_hi]; evaluated only if it meets the range
            if not (cell_hi >= elo and cell_lo < ehi): continue
            ref = R.classify(i, rep, end=end); per = R.classify(i, rep, eps, end=end); pairs += 1
            allv |= {ref, per}
            if per != ref: changed.append([str(rep), str(eps), list(ref), list(per)])
            if per[0] != ref[0]: d60flip.append([str(rep), str(eps), ref[0], per[0]])
    newvals = allv - set(v0)
    return {"range": [str(lo), str(hi)], "extended_range": [str(elo), str(ehi)], "n_breakpoints": nb, "values_unperturbed": sorted(map(list, v0)),
            "D60_transitions_unperturbed": tr0, "n_S_breakpoints_in_reach": len(sb), "n_pairs_evaluated": pairs,
            "n_pairs_changed": len(changed), "pairs_changed": changed, "D60_flips": d60flip,
            "values_new_vs_reported": sorted(map(list, newvals)), "values_extended_unperturbed": sorted(map(list, vext)),
            "D60_transitions_extended": trext}
t0 = time.time(); out = {"meta": {"python": sys.version.split()[0], "method": "see docstring"}, "checks": {}, "A1": {}, "A2": {}, "fidelity": {}}
V6 = json.load(open(a.v6json))
for name in RUNS:
    R = Run(name, True); F = Run(name, False); n = len(R.trD)
    # structural checks behind the A1 reduction
    m_nxt = min(R.trD[k + 1][1] - T - 75 for k, (o, S, T) in enumerate(R.trD[:-1]))
    m_int = min(min((T - S - 27) % 1, 1 - (T - S - 27) % 1) for o, S, T in R.trD)
    out["checks"][name] = {"min_nxt_minus_T_minus_75_s_restarts_1_11": str(m_nxt), "min_distance_T_minus_S_minus_27_to_integer_s": str(m_int),
                           "END_minus_T12": str(D(R.END) - R.trD[-1][2]), "VW_band": [str(R.L), str(R.U)]}
    assert m_nxt > MS and m_int > MS
    out["A1"][name] = {}; out["fidelity"][name] = {}
    for i in range(1, n + 1):
        A2i, A3i = R.A2[i - 1], R.A3[i - 1]
        scen = {"AC": (D(-160), A2i, None, None), "VM-3": (A3i, A2i, None, None),
                "VW": (R.L, R.U, R.L - HALF, min(R.U + MS, A2i))}
        out["A1"][name][i] = {}
        ends = [(None, False, "END as recorded")] + ([(R.trD[-1][2] + 75, True, "END := T12 + 75")] if i == n else [])
        for sc, (lo, hi, elo, ehi) in scen.items():
            for end, c60, lab in ends:
                key = sc if end is None else f"{sc} | {lab}"
                out["A1"][name][i][key] = analyse(R, i, sc, lo, hi, elo, ehi, end=end, count_t60=c60)
        # fidelity: [DEC] unperturbed value sets vs the regenerated, hash-matched v6 [FLT-H] value sets
        v6t = V6[name]["trials"][str(i)]
        for sc6, sc in (("OBS", "AC"), ("VM", "VM-3"), ("VW", "VW")):
            dec = sorted(map(list, (tuple(x) for x in out["A1"][name][i][sc]["values_unperturbed"])))
            flt = sorted(list(x) for x in v6t[sc6]["values"])
            out["fidelity"][name][f"{i}:{sc}"] = {"equal": dec == flt, "dec_only": [x for x in dec if x not in flt], "flt_only": [x for x in flt if x not in dec]}
        print(f"{name} {i} done {time.time() - t0:.0f}s", flush=True)
    # A2: restart 12, END as recorded vs END := T12 + 75, [DEC] and [FLT] at the same representative points
    i = n; o, S, T = R.trD[-1]; out["A2"][name] = {}
    for sc, (lo, hi) in {"AC": (D(-160), R.A2[-1]), "VM-3": (R.A3[-1], R.A2[-1]), "VW": (R.L, R.U)}.items():
        eT, eS = R.edges(i, True); cuts = [lo] + R.bps(eT | eS, lo, hi) + [hi]
        reps = [(p + q) / 2 for p, q in zip(cuts, cuts[1:])] + [lo, hi]
        res = {}
        for model, M_ in (("DEC", R), ("FLT", F)):
            nc = {M_.classify(i, p) for p in reps}; c = {M_.classify(i, p, end=T + 75) for p in reps}
            diffpts = [str(p) for p in reps if M_.classify(i, p) != M_.classify(i, p, end=T + 75)]
            res[model] = {"values_step_not_counted": sorted(map(list, nc)), "values_step_counted": sorted(map(list, c)),
                          "n_representatives": len(reps), "n_representatives_where_counting_changes_the_result": len(diffpts),
                          "examples": diffpts[:5]}
        # the T + 60 step itself (alignment +0 s), [DEC]: its code at every representative
        codes = set()
        for p in reps:   # all samples (no pre-filter): the step's windows [T + 40, T + 75) are reached from x >= T - 120 s in AC
            R.g["S"] = {h: [(x - p, v) for x, v in R.S0[h]] for h in R.S0}; codes.add(R.g["ev"](T + 60))
        res["DEC_code_of_step_T_plus_60_over_range"] = sorted(codes)
        out["A2"][name][sc] = {"range": [str(lo), str(hi)], **res}
    print(f"{name} A2 done {time.time() - t0:.0f}s", flush=True)
os.makedirs(a.out, exist_ok=True)
with open(os.path.join(a.out, "m1_a1_a2_dec.json"), "x") as f: json.dump(out, f, indent=1, sort_keys=True)
print(f"written {time.time() - t0:.0f}s")
