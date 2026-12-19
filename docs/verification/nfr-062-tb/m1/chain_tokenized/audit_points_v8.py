"""v8 (read-only): pointwise breakpoint verification for the v6 (classification) and v7 (T-anchored witness) analyses.
Float facts (checked below): every sample x_f, T_f, stop_f lies in [2^30, 2^31), so all are on the grid u = 2^-22 s; window edges
T_f + j, s +/- D, s - 20 are exact (same binade). fl(x_f - theta) = x_f - u*round(theta/u) except at exact ties theta = (k + 1/2)u,
where each sample rounds half-to-even independently. Hence near each breakpoint the archived float evaluator can take only the values
it takes at theta = k*u (k = round(beta/u) - 2 .. + 2) and at the 4 tie points between them; elsewhere in a piece it equals the
interior value. For every breakpoint beta (decimal), this evaluates: float(beta), the 5 grid points, the 4 ties, and both adjacent
open-interval midpoints. Checks: (1) every point value is one of the two adjacent interval values; (2) the value at float(beta) equals
the exact-decimal prediction (the interval BELOW beta: each window indicator is 1 on (x-b, x-a], left-continuous in theta)."""
import json, re, sys, math, io, contextlib, random
from decimal import Decimal as Dd, Decimal as D
import datetime as dt
sys.path.insert(0, "@SCRATCHPAD@")
import offset_sweep as O
src6 = open("@SCRATCHPAD@/audit_exact_v6.py").read()
exec(src6[src6.index("EV = "):src6.index("out_all = {}")])     # EV, RUNS, ts, V5, LOOP, E2ONE, parse, make, breakpoints (verbatim)
U = 2.0 ** -22
def bounds(run):
    cl, tl = RUNS[run]; E = {"sig": [], "done": [], "start": []}
    for l in open(EV + cl):
        q = l.split()
        for kk, n in (("Received signal from OS", "sig"), ("Shutdown complete.", "done"), ("Starting otelcol...", "start")):
            if kk in l: E[n].append((ts(q[0]), ts(q[1])))
    L = open(EV + tl).read(); up = int(re.search(r"UP=(\d+)", L).group(1))
    trD = [(int(a), D(b), D(c)) for a, b, c in re.findall(r"outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", L)]
    MS = D("0.001")
    A2 = [float(min(E["start"][k + 1][0], E["start"][k + 1][1] + MS) - T) for k, (o, S, T) in enumerate(trD)]
    A1 = [float(min(E["sig"][k][0], E["sig"][k][1] + MS) - S) for k, (o, S, T) in enumerate(trD)]
    A3 = [float(E["done"][k][1] - (T - o)) for k, (o, S, T) in enumerate(trD)]
    Lb = [float(E["done"][k][1] - T) for k, (o, S, T) in enumerate(trD)]
    return A1, A2, A3, Lb, float(E["start"][0][1] - (up + 1))
report = {}
for run in ("pub", "base", "bounded"):
    raw, g, S0, xs, trials, classify = make(run); ev = g["ev"]
    allf = [x for v in S0.values() for x, _ in v] + [t for _, _, t in trials] + [s for _, s, _ in trials]
    assert all(2 ** 30 <= f < 2 ** 31 for f in allf) and all((f / U) == int(f / U) for f in allf), "grid assumption violated"
    A1, A2, A3, Lb, vw_lo = bounds(run); vw_hi = min(min(a, b) for a, b in zip(A1, A2))
    def W(i, theta):
        o_, stop_, t_ = trials[i - 1]
        g["S"] = {h: [(x - theta, v) for x, v in S0[h] if t_ - 190 <= x <= t_ + 61] for h in S0}
        return any(ev(t_ + ph) != "R6" and ev(t_ + ph + 15) != "R6" for ph in range(15))
    rr = {"n_breakpoints": 0, "n_point_evals": 0, "outside_adjacent": [], "floatbeta_not_below": [], "result_set_changes": []}
    for k_, (o, stop, t) in enumerate(trials):
        i = k_ + 1
        jobs = [("C", "OBS", -160.0, A2[k_]), ("C", "VM", A3[k_], A2[k_]), ("C", "VW", vw_lo, vw_hi),
                ("W", "OBS", -160.0, A2[k_]), ("W", "L", Lb[k_], A2[k_]), ("W", "A3", A3[k_], A2[k_])]
        for kind, sc, lo, hi in jobs:
            f = (lambda th: classify(i, th)) if kind == "C" else (lambda th: W(i, th))
            bps = breakpoints(xs, o, stop, t, lo, hi)
            cuts = [Dd(repr(lo))] + bps + [Dd(repr(hi))]
            piece = [f(float((a + b) / 2)) for a, b in zip(cuts, cuts[1:])]
            interval_vals = set(piece) | {f(lo), f(hi)}
            point_vals = set()
            for j, b in enumerate(bps):
                below, above = piece[j], piece[j + 1]
                kc = round(float(b) / U)
                pts = [float(b)] + [(kc + d) * U for d in range(-2, 3)] + [(kc + d + 0.5) * U for d in range(-2, 2)]
                vals = [f(p) for p in pts]; rr["n_point_evals"] += len(pts); point_vals |= set(vals)
                bad = [(p, v) for p, v in zip(pts, vals) if v not in (below, above)]
                if bad: rr["outside_adjacent"].append([kind, sc, i, str(b), str(below), str(above), [(repr(p), str(v)) for p, v in bad]])
                if vals[0] != below: rr["floatbeta_not_below"].append([kind, sc, i, str(b), str(below), str(above), str(vals[0])])
            rr["n_breakpoints"] += len(bps)
            if point_vals - interval_vals: rr["result_set_changes"].append([kind, sc, i, [str(v) for v in point_vals - interval_vals]])
    report[run] = rr
    print(f"{run}: breakpoints {rr['n_breakpoints']}, point evaluations {rr['n_point_evals']}, values outside the two adjacent intervals "
          f"{len(rr['outside_adjacent'])}, float(beta) differs from the interval below {len(rr['floatbeta_not_below'])}, "
          f"result-set changes {len(rr['result_set_changes'])}", flush=True)
# pub restart 11 transition detail (float evaluator) and T-anchored witness steps over [c_done - T, A2]
raw, g, S0, xs, trials, classify = make("pub"); ev = g["ev"]; A1, A2, A3, Lb, vw_lo = bounds("pub")
o, stop, t = trials[10]; b = Dd("-158.826"); kc = round(float(b) / U)
grid = [(d, (kc + d) * U, classify(11, (kc + d) * U)[0]) for d in range(-3, 4)]
ties = [(d + 0.5, (kc + d + 0.5) * U, classify(11, (kc + d + 0.5) * U)[0]) for d in range(-3, 3)]
x_f = 1797364475.223; edge = t + 75
detail = {"float_beta": repr(float(b)), "D60_at_float_beta": classify(11, float(b))[0], "grid": [(d, repr(p), v) for d, p, v in grid],
          "ties": [(d, repr(p), v) for d, p, v in ties], "x_f": repr(x_f), "edge_T_plus_75_f": repr(edge), "x_f_minus_edge_f": repr(x_f - edge),
          "x_f_minus_edge_f_over_u": (x_f - edge) / U}
def steps(theta):
    g["S"] = {h: [(x - theta, v) for x, v in S0[h] if t - 190 <= x <= t + 61] for h in S0}
    return {ph: (ev(t + ph), ev(t + ph + 15)) for ph in range(15)}
bps = breakpoints(xs, o, stop, t, Lb[10], A2[10]); cuts = [Dd(repr(Lb[10]))] + bps + [Dd(repr(A2[10]))]
pts = [Lb[10], A2[10]] + [float((a + c) / 2) for a, c in zip(cuts, cuts[1:])]
for bb in bps:
    kc = round(float(bb) / U); pts += [float(bb)] + [(kc + d) * U for d in range(-2, 3)] + [(kc + d + 0.5) * U for d in range(-2, 2)]
common = set(range(15)); codes = {}
for p in pts:
    st = steps(p); wit = {ph for ph, (a, c) in st.items() if a != "R6" and c != "R6"}; common &= wit
    for ph in range(15): codes.setdefault(ph, set()).add(st[ph])
detail["witness_points_evaluated"] = len(pts); detail["alignments_witnessing_at_every_point"] = sorted(common)
detail["step_codes_for_those_alignments"] = {ph: sorted(codes[ph]) for ph in sorted(common)}
detail["L_range"] = [Lb[10], A2[10]]
report["pub_T11_detail"] = detail
print(json.dumps(detail, indent=1))
json.dump(report, open("@SCRATCHPAD@/audit_points_v8.json", "x"), indent=1, default=str)
