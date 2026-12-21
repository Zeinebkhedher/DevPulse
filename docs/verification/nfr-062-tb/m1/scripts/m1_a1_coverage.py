"""M1 / A1 coverage completion (exact decimals [DEC]; offline; read-only on the evidence; writes one new JSON).

Why this exists. The first A1 pass (m1_a1_a2_dec.py) assumed |dT - dS| <= 1 ms. The recorded S and T are f'{time.time():.3f}' of a
double: the written value is within 0.5 ms of the double, but the double itself differs from the clock reading by a conversion error
eta (about 2.5e-7 s for CPython 3.9's ns -> double conversion; not verified here). So |eps| = |dT - dS| < 1 ms + 2 eta, and phi_S may
reach the phi_T cell's neighbours at lattice distance 2 (through slivers of width 2 eta at the cell edges). This pass is robust for ANY
eta < 0.5 ms: it evaluates every reachable pair (phi_T cell k, phi_S cell k + d) with d in {-2, -1, +1, +2} across every S-anchored
breakpoint b, i.e. for d > 0 the phi_T cell tops t with t <= b < t + d ms, for d < 0 those with t + d ms <= b < t.
VW: phi_T = theta_run - dT_i with theta_run in [L, U + 0.5 ms + eta] and |dT_i| < 0.5 ms + eta, so phi_T in [L - 1 ms, min(U + 2 ms, A2_i)]
is a superset (robust for eta < 0.5 ms); its unperturbed value set is also evaluated piecewise. AC and VM-3 ranges are exact against
the recorded T_i (theta_i := V(t_T) - T_i; A2_i, A3_i, c_done - T_i are referenced to the recorded T_i), so they are not widened.
The evaluator, the rule code and the inputs are those of m1_a1_a2_dec.py (its class Run is exec'd from that file unchanged).
Usage: python3 -I -B m1_a1_coverage.py --evidence DIR --dec PATH/m1_a1_a2_dec.py --out NEW.json"""
import argparse, json, time
from decimal import Decimal as D
ap = argparse.ArgumentParser(); ap.add_argument("--evidence", required=True); ap.add_argument("--dec", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
src = open(a.dec).read()
g = {"__name__": "m1dec"}
exec("import argparse, contextlib, datetime as dt, io, json, os, re, sys, time\nfrom decimal import Decimal as D\nMS, HALF = D('0.001'), D('0.0005')\n", g)
g["EV"] = a.evidence.rstrip("/") + "/"
exec(src[src.index("RUNS = {"):src.index("def analyse(")], g)     # RUNS, HEAD, E2ONE, ts, parse, class Run, lattice_up: unchanged
Run, MS = g["Run"], g["MS"]
def pieces(R, i, lo, hi, end, c60):
    eT, eS = R.edges(i, c60); cuts = [lo] + R.bps(eT | eS, lo, hi) + [hi]
    vals = {R.classify(i, (p + q) / 2, end=end) for p, q in zip(cuts, cuts[1:])} | {R.classify(i, lo, end=end), R.classify(i, hi, end=end)}
    return vals
def cover(R, i, lo, hi, elo, ehi, end, c60):
    eT, eS = R.edges(i, c60)
    sb = R.bps(eS, elo - 3 * MS, ehi + 3 * MS, closed=True)
    reported = pieces(R, i, lo, hi, end, c60); ext = pieces(R, i, elo, ehi, end, c60) if (elo, ehi) != (lo, hi) else reported
    pairs, changed, flips, allv = set(), [], [], set(ext)
    for b in sb:
        for d, tops in ((1, (b,)), (2, (b - MS, b)), (-1, (b + MS,)), (-2, (b + MS, b + 2 * MS))):
            for t in tops:
                if not (t >= elo and t - MS < ehi): continue          # phi_T cell (t - 1 ms, t] must meet the phi_T range
                if (t, d) in pairs: continue
                pairs.add((t, d)); ref = R.classify(i, t, end=end); per = R.classify(i, t, d * MS, end=end); allv |= {ref, per}
                if per != ref: changed.append([str(t), d, list(ref), list(per)])
                if per[0] != ref[0]: flips.append([str(t), d, ref[0], per[0]])
    return {"range": [str(lo), str(hi)], "phi_T_range": [str(elo), str(ehi)], "n_S_breakpoints": len(sb), "n_pairs": len(pairs),
            "n_pairs_by_d": {str(k): sum(1 for _, dd in pairs if dd == k) for k in (-2, -1, 1, 2)}, "n_changed": len(changed),
            "n_changed_by_d": {str(k): sum(1 for c in changed if c[1] == k) for k in (-2, -1, 1, 2)}, "D60_flips": flips,
            "values_reported": sorted(map(list, reported)), "values_new_vs_reported": sorted(map(list, allv - reported)),
            "pairs_changed": changed}
t0 = time.time(); out = {"meta": {"eta_robustness": "any eta < 0.5 ms", "d": [-2, -1, 1, 2]}, "A1": {}}
for name in ("pub", "base", "bounded"):
    R = Run(name, True); n = len(R.trD); out["A1"][name] = {}
    for i in range(1, n + 1):
        A2i, A3i = R.A2[i - 1], R.A3[i - 1]
        sc = {"AC": (D(-160), A2i, D(-160), A2i), "VM-3": (A3i, A2i, A3i, A2i), "VW": (R.L, R.U, R.L - MS, min(R.U + 2 * MS, A2i))}
        ends = [(None, False, "")] + ([(R.trD[-1][2] + 75, True, " | END := T12 + 75")] if i == n else [])
        out["A1"][name][i] = {k + lab: cover(R, i, lo, hi, elo, ehi, end, c60) for k, (lo, hi, elo, ehi) in sc.items() for end, c60, lab in ends}
        print(name, i, f"{time.time() - t0:.0f}s", flush=True)
with open(a.out, "x") as f: json.dump(out, f, indent=1, sort_keys=True)
print("written", f"{time.time() - t0:.0f}s")
