"""v8c (read-only): restart-11 consistency audit.
(1) Every float/decimal disagreement recorded by v8 (audit_points_v8.json 'floatbeta_not_below') for restart 11 in any run: exact decimal
    beta, float(beta) (repr and exact binary value), value below / at float(beta) / above, the neighbouring breakpoints (theta interval
    immediately below and above), and whether the v8b selection (below vs above) equals (below vs at float(beta)).
(2) Independent re-evaluation with the FULL archived pipeline offset_sweep.run() (verbatim ac14_eval head + ac14_eval2 loops +
    review_readings), not the fast evaluator: restart 11 at theta = 0, at float(beta) for every disputed beta, and at the adjacent
    representable doubles math.nextafter(float(beta), -inf / +inf). Reports the eval2 limit-1 line (D60), the limit-2 line, and the
    codes of the steps T+ph, T+ph+15 for every alignment that witnesses (both non-healthy), using the verbatim ev()."""
import json, re, sys, math, io, contextlib, random
from fractions import Fraction as F
from decimal import Decimal as Dd, Decimal as D
import datetime as dt
sys.path.insert(0, "@SCRATCHPAD@")
import offset_sweep as O
src6 = open("@SCRATCHPAD@/audit_exact_v6.py").read()
exec(src6[src6.index("EV = "):src6.index("out_all = {}")])
src8 = open("@SCRATCHPAD@/audit_points_v8.py").read()
exec(src8[src8.index("U = 2.0 ** -22"):src8.index("report = {}")])
V8 = json.load(open("@SCRATCHPAD@/audit_points_v8.json"))
out = {}
for run in ("pub", "base", "bounded"):
    dis = [d for d in V8[run]["floatbeta_not_below"] if d[2] == 11]
    if not dis: out[run] = {"disagreements": []}; continue
    raw = json.load(open(O.RAW[run])); g = O.ns(raw, 0.0); ev = g["ev"]; trials = g["trials"]; o, stop, t = trials[10]
    xs = sorted({Dd(repr(x)) for v in g["S"].values() for x, _ in v})
    A1, A2, A3, Lb, vw_lo = bounds(run); vw_hi = min(min(a, b) for a, b in zip(A1, A2))
    ranges = {("C", "OBS"): (-160.0, A2[10]), ("C", "VM"): (A3[10], A2[10]), ("C", "VW"): (vw_lo, vw_hi),
              ("W", "OBS"): (-160.0, A2[10]), ("W", "L"): (Lb[10], A2[10]), ("W", "A3"): (A3[10], A2[10])}
    def full(theta):
        r = O.run(raw, theta)
        l1 = re.search(r"trial\s+11:.*", r["eval2_L1"]).group(0); l2 = re.search(r"trial\s+11:.*", r["eval2_L2"]).group(0)
        g2 = O.ns(raw, theta); st = {ph: (g2["ev"](t + ph), g2["ev"](t + ph + 15)) for ph in range(15)}
        wit = {ph: c for ph, c in st.items() if c[0] != "R6" and c[1] != "R6"}
        return {"D60": re.search(r"(PASS|FAIL)\s*$", l1).group(1), "le2": re.search(r"(PASS|FAIL)\s*$", l2).group(1),
                "eval2_L1_line": l1.strip(), "witness_alignments": {str(k): v for k, v in wit.items()}, "ph0_steps": st[0]}
    rows = []
    for kind, sc, i, b, below, above, atf in dis:
        lo, hi = ranges[(kind, sc)]; bps = breakpoints(xs, o, stop, t, lo, hi); bd = Dd(b); j = bps.index(bd)
        prev_b = str(bps[j - 1]) if j > 0 else f"range start {lo!r}"; next_b = str(bps[j + 1]) if j + 1 < len(bps) else f"range end {hi!r}"
        fb = float(bd); dn, upn = math.nextafter(fb, -math.inf), math.nextafter(fb, math.inf)
        pts = {"nextafter_down": dn, "float_beta": fb, "nextafter_up": upn}
        ev_pts = {k: full(v) for k, v in pts.items()}
        rows.append({"kind": kind, "scenario": sc, "beta_decimal": b, "float_beta_repr": repr(fb), "float_beta_exact": str(F(fb)),
                     "float_beta_minus_beta_s": float(F(fb) - F(b)), "below_value": below, "at_float_beta": atf, "above_value": above,
                     "v8b_selection_equivalent": atf == above, "interval_below": [prev_b, b], "interval_above": [b, next_b],
                     "full_pipeline": {k: {"theta": repr(pts[k]), **v} for k, v in ev_pts.items()}})
    out[run] = {"disagreements": rows, "theta0": full(0.0)}
    print(f"{run} restart 11: {len(rows)} disagreements; theta=0: {out[run]['theta0']['D60']} witness {out[run]['theta0']['witness_alignments']}", flush=True)
    for r in rows:
        fp = r["full_pipeline"]
        print(f"  {r['kind']} {r['scenario']:3s} beta {r['beta_decimal']:>9s} below {r['interval_below'][0]}..{r['beta_decimal']}: {r['below_value'][:40]} | "
              f"at float {r['at_float_beta'][:40]} | D60 down/at/up {fp['nextafter_down']['D60']}/{fp['float_beta']['D60']}/{fp['nextafter_up']['D60']} | "
              f"witness ph down/at/up {sorted(fp['nextafter_down']['witness_alignments'])}/{sorted(fp['float_beta']['witness_alignments'])}/{sorted(fp['nextafter_up']['witness_alignments'])}", flush=True)
json.dump(out, open("@SCRATCHPAD@/audit_points_v8c.json", "x"), indent=1, default=str)
print("written")
