"""v7 (read-only, exact over each range): T-anchored D60 failure witness.
W_i(theta) := exists alignment ph in 0..14 with ev(T+ph) != R6 and ev(T+ph+15) != R6   (verbatim ev from ac14_eval.py).
If W holds, eval2's D60 (limit 1) FAILS for any placement of the stop-anchored outage windows and of the loop end nxt:
  - both steps counted -> bad >= 2 > limit; fewer counted (loop end earlier) -> that alignment never recovers -> never > 0;
  - loop end later -> bad for that alignment can only stay >= 2; outage-healthy steps can only add failures.
W uses only windows anchored at T (edges T-20 .. T+45), so it depends on theta_i = V(t_T) - T and on V advancing at the
monotonic rate after T, and on NOTHING recorded at S, R or the next stop.
Ranges per trial: L = [c_done - T, A2] (V non-decreasing + causality); A3 = [c_done - (T - OUT), A2]; OBS = [-160, A2]."""
import json, re, sys
from decimal import Decimal as Dd, Decimal as D
import datetime as dt
sys.path.insert(0, "@SCRATCHPAD@")
import offset_sweep as O
src = open("@SCRATCHPAD@/audit_exact_v6.py").read()
exec(src[src.index("EV = "):src.index("V5 = json.load(")])          # EV, RUNS, ts (identical helpers)
out = {}
for run in ("pub", "base", "bounded"):
    raw = json.load(open(O.RAW[run])); g = O.ns(raw, 0.0); S0 = {h: list(v) for h, v in g["S"].items()}
    xs_all = sorted({Dd(repr(x)) for v in S0.values() for x, _ in v}); trials = g["trials"]; ev = g["ev"]
    cl, tl = RUNS[run]; E = {"done": [], "start": []}
    for l in open(EV + cl):
        q = l.split()
        if "Shutdown complete." in l: E["done"].append((ts(q[0]), ts(q[1])))
        if "Starting otelcol..." in l: E["start"].append((ts(q[0]), ts(q[1])))
    L = open(EV + tl).read()
    trD = [(int(a), D(b), D(c)) for a, b, c in re.findall(r"outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", L)]
    res = {}
    for k, (o, Sd, Td) in enumerate(trD):
        i = k + 1; t = trials[k][2]
        A2 = float(min(E["start"][k + 1][0], E["start"][k + 1][1] + D("0.001")) - Td)
        Lb = float(E["done"][k][1] - Td); A3 = float(E["done"][k][1] - (Td - o))
        def W(theta):
            g["S"] = {h: [(x - theta, v) for x, v in S0[h] if t - 190 <= x <= t + 61] for h in S0}
            return any(ev(t + ph) != "R6" and ev(t + ph + 15) != "R6" for ph in range(15))
        T = Dd(repr(t)); edges = {T + j for j in range(-21, 47)}
        xs = [x for x in xs_all if T - 190 <= x <= T + 61]
        r = {}
        for name, lo in (("OBS", -160.0), ("L", Lb), ("A3", A3)):
            lo_d, hi_d = Dd(repr(lo)), Dd(repr(A2))
            bps = sorted({x - e for x in xs for e in edges if lo_d < x - e < hi_d})
            cuts = [lo_d] + bps + [hi_d]
            vals = {W(lo), W(A2)}; false_pieces = []
            for a, b in zip(cuts, cuts[1:]):
                w = W(float((a + b) / 2)); vals.add(w)
                if not w: false_pieces.append([str(a), str(b)])
            r[name] = {"range": [lo, A2], "n_breakpoints": len(bps), "witness_values": sorted(vals),
                       "no_witness_pieces": false_pieces[:5] + (["..."] if len(false_pieces) > 5 else []),
                       "highest_no_witness": false_pieces[-1][1] if false_pieces else None}
        res[i] = r
    out[run] = res
    for name in ("OBS", "L", "A3"):
        always = [i for i, r in res.items() if r[name]["witness_values"] == [True]]
        print(f"{run} {name}: T-anchored failure witness at every offset for restarts {always}", flush=True)
    for i, r in res.items():
        if run == "pub" and i == 11 or r["L"]["witness_values"] != [True] and r["A3"]["witness_values"] == [True]:
            print(f"   {run} T{i}: L {r['L']['range'][0]:+.3f}..{r['L']['range'][1]:+.4f} witness {r['L']['witness_values']} "
                  f"(highest offset without witness {r['L']['highest_no_witness']}); OBS highest without witness {r['OBS']['highest_no_witness']}")
json.dump(out, open("@SCRATCHPAD@/audit_exact_v7.json", "x"), indent=1)
