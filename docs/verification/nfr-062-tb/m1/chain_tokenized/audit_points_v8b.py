"""v8b (read-only supplement to v8).
(a) Float reproduction: v8 runs the archived code in CPython floats, so IEEE-754 round-half-even is the real behaviour. This checks v8's
    analytic reduction against exact rational arithmetic: for every sample x_f and every tested theta, x_f - theta == float(Fraction(x_f) -
    Fraction(theta)) (correct rounding), == x_f - u*k with k = round(theta/u) off ties, and at ties the result is the even neighbour.
    Also every window edge the evaluator computes (t + ph, s += D, s - 20, s + D, stop + 12 + ph + k*D, t + 75) is exact.
(b) Decimal-vs-float disagreements from v8, split into those that change a verdict (D60 / witness) and those that change only a count.
(c) Restart 11 witness steps: archived samples and codes at theta = 0, the codes over the whole L range, and the loop end.
(d) T-anchored witness evaluated pointwise on every VW band (breakpoints, float neighbours, ties, interval midpoints)."""
import json, re, sys, random, io, contextlib
from fractions import Fraction as F
from decimal import Decimal as Dd, Decimal as D
import datetime as dt
sys.path.insert(0, "@SCRATCHPAD@")
import offset_sweep as O
src6 = open("@SCRATCHPAD@/audit_exact_v6.py").read()
exec(src6[src6.index("EV = "):src6.index("out_all = {}")])
src8 = open("@SCRATCHPAD@/audit_points_v8.py").read()
exec(src8[src8.index("U = 2.0 ** -22"):src8.index("report = {}")])          # U, bounds() verbatim
V8 = json.load(open("@SCRATCHPAD@/audit_points_v8.json"))
out = {"a": {}, "b": {}, "c": {}, "d": {}}
rnd = random.Random(20261217)
for run in ("pub", "base", "bounded"):
    raw, g, S0, xs, trials, classify = make(run); ev = g["ev"]
    xf = sorted({x for v in S0.values() for x, _ in v})
    # (a1) subtraction vs exact rational rounding and the round(theta/u) reduction
    thetas = [rnd.uniform(-160, 0.3) for _ in range(300)]
    ks = [round(rnd.uniform(-160, 0.3) / U) for _ in range(100)]
    ties = [(k + 0.5) * U for k in ks]; grids = [k * U for k in ks]
    n = bad_round = bad_red = bad_tie = 0
    for th in thetas + grids + ties:
        for x in xf:
            n += 1; r = x - th
            if r != float(F(x) - F(th)): bad_round += 1
            q = F(th) / F(U)
            if q.denominator != 2:
                if r != x - round(th / U) * U: bad_red += 1
            else:
                lo, hi = x - (q - F(1, 2)) * F(U), x - (q + F(1, 2)) * F(U)    # the two grid neighbours of x - th
                even = lo if (F(lo) / F(U)).numerator % 2 == 0 else hi
                if r != float(even): bad_tie += 1
    # (a2) edge exactness exactly as the evaluator computes them
    bad_edge = 0; n_edge = 0
    for o, stop, t in trials:
        for ph in range(15):
            s = t + ph; sF = F(t) + ph
            while True:
                for e, eF in ((s, sF), (s - 20, sF - 20), (s + 15, sF + 15)):
                    n_edge += 1; bad_edge += F(e) != eF
                if sF > F(t) + 75: break
                s += 15; sF += 15
            for k in range(20):
                e = stop + 12 + ph + k * 15; n_edge += 1; bad_edge += F(e) != F(stop) + 12 + ph + k * 15
        n_edge += 1; bad_edge += F(t + 75) != F(t) + 75
    out["a"][run] = {"subtractions_checked": n, "not_correctly_rounded": bad_round, "reduction_mismatches_off_tie": bad_red,
                     "tie_not_even": bad_tie, "edges_checked": n_edge, "edges_not_exact": bad_edge}
    # (b) v8 disagreements split by verdict relevance
    dis = V8[run]["floatbeta_not_below"]
    verdict = [d_ for d_ in dis if (d_[0] == "C" and eval(d_[4])[0] != eval(d_[5])[0]) or (d_[0] == "W" and d_[4] != d_[5])]
    out["b"][run] = {"disagreements": len(dis), "changing_D60_or_witness": verdict,
                     "count_only": len(dis) - len(verdict)}
    # (d) witness on the VW band, pointwise
    A1, A2, A3, Lb, vw_lo = bounds(run); vw_hi = min(min(a, b) for a, b in zip(A1, A2))
    def W(i, theta):
        o_, stop_, t_ = trials[i - 1]
        g["S"] = {h: [(x - theta, v) for x, v in S0[h] if t_ - 190 <= x <= t_ + 61] for h in S0}
        return any(ev(t_ + ph) != "R6" and ev(t_ + ph + 15) != "R6" for ph in range(15))
    wv = {}
    for k_, (o, stop, t) in enumerate(trials):
        i = k_ + 1; bps = breakpoints(xs, o, stop, t, vw_lo, vw_hi)
        cuts = [Dd(repr(vw_lo))] + bps + [Dd(repr(vw_hi))]
        pts = [vw_lo, vw_hi] + [float((a + b) / 2) for a, b in zip(cuts, cuts[1:])]
        for bb in bps:
            kc = round(float(bb) / U); pts += [float(bb)] + [(kc + d) * U for d in range(-2, 3)] + [(kc + d + 0.5) * U for d in range(-2, 2)]
        vals = {W(i, p) for p in pts}
        wv[i] = sorted(vals)
    out["d"][run] = {"band": [vw_lo, vw_hi], "witness_at_every_point": [i for i, v in wv.items() if v == [True]],
                     "witness_somewhere_only": [i for i, v in wv.items() if v == [False, True]],
                     "no_witness": [i for i, v in wv.items() if v == [False]]}
    print(run, out["a"][run], "| disagreements", len(dis), "verdict-relevant", len(verdict), "| VW witness", out["d"][run], flush=True)
    if run == "pub":
        o, stop, t = trials[10]; nxt = trials[11][1]
        g["S"] = {h: list(v) for h, v in S0.items()}
        win = lambda p, a, b: [(x, v) for x, v in p if a <= x < b]
        c = {"T": repr(t), "nxt": repr(nxt), "nxt_minus_T": nxt - t, "loop_end": f"min(nxt, T + 75) = {min(nxt, t + 75)!r}"}
        for s in (t, t + 15):
            c[f"step T+{s - t:.0f}"] = {"code_theta0": ev(s), "H1_in_[s,s+15)": win(S0["H1"], s, s + 15),
                                        "H2_ref_[s-20,s)": win(S0["H2"], s - 20, s), "H2_step_[s,s+15)": win(S0["H2"], s, s + 15)}
        out["c"] = c
        print(json.dumps(c, indent=1), flush=True)
json.dump(out, open("@SCRATCHPAD@/audit_points_v8b.json", "x"), indent=1, default=str)
print("written")
