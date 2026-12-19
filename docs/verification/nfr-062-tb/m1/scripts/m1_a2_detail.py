"""M1 / A2: per-field effect of counting the restart-12 step at T + 60 (exact decimals [DEC]; offline; read-only on the evidence).

For each run and scenario range (AC, VM-3, VW) of restart 12, the range is cut at every T- and S-anchored breakpoint (with the
T + 60 step's edges included), and the frozen evaluator is run at every piece midpoint and at both range ends, twice:
END as recorded (step not counted; historical) and END := T_12 + 75 (step counted). For every output field
(D60, limit-2 verdict, worst, within, outage_healthy, relapse) it records how many representatives change, the distribution of
the change, and the pieces (bounds) where any field changes. The evaluator, rule code and inputs are those of m1_a1_a2_dec.py
(class Run exec'd from that file unchanged). Writes one new JSON (mode x).
Usage: python3 -I -B m1_a2_detail.py --evidence DIR --dec PATH/m1_a1_a2_dec.py --out NEW.json"""
import argparse, collections, json
from decimal import Decimal as D
ap = argparse.ArgumentParser()
for k in ("--evidence", "--dec", "--out"): ap.add_argument(k, required=True)
a = ap.parse_args()
src = open(a.dec).read(); g = {"__name__": "m1dec"}
exec("import argparse, contextlib, datetime as dt, io, json, os, re, sys, time\nfrom decimal import Decimal as D\nMS, HALF = D('0.001'), D('0.0005')\n", g)
g["EV"] = a.evidence.rstrip("/") + "/"
exec(src[src.index("RUNS = {"):src.index("def analyse(")], g)
Run = g["Run"]
FIELDS = ("D60", "limit2", "worst", "within", "outage_healthy", "relapse")
out = {}
for name in ("pub", "base", "bounded"):
    R = Run(name, True); i = len(R.trD); o_, S, T = R.trD[-1]; out[name] = {"END_minus_T12": str(D(R.END) - T)}
    for sc, (lo, hi) in {"AC": (D(-160), R.A2[-1]), "VM-3": (R.A3[-1], R.A2[-1]), "VW": (R.L, R.U)}.items():
        eT, eS = R.edges(i, True); cuts = [lo] + R.bps(eT | eS, lo, hi) + [hi]
        reps = [((p + q) / 2, p, q) for p, q in zip(cuts, cuts[1:])] + [(lo, lo, lo), (hi, hi, hi)]
        nchg = collections.Counter(); dist = collections.defaultdict(collections.Counter); pieces = []
        nc_vals, c_vals = set(), set()
        for x, p, q in reps:
            r0, r1 = R.classify(i, x), R.classify(i, x, end=T + 75); nc_vals.add(r0); c_vals.add(r1)
            if r0 != r1: pieces.append((p, q))
            for f, u, v in zip(FIELDS, r0, r1):
                if u != v: nchg[f] += 1; dist[f][str(v - u) if isinstance(u, int) else f"{u}->{v}"] += 1
        out[name][sc] = {"range": [str(lo), str(hi)], "n_representatives": len(reps), "n_representatives_changed": len(pieces),
                         "n_changed_by_field": {f: nchg[f] for f in FIELDS},
                         "change_distribution_by_field": {f: dict(sorted(dist[f].items())) for f in FIELDS if dist[f]},
                         "affected_extent": [str(min(p for p, q in pieces)), str(max(q for p, q in pieces))] if pieces else None,
                         "D60_set_not_counted": sorted({v[0] for v in nc_vals}), "D60_set_counted": sorted({v[0] for v in c_vals}),
                         "worst_set_not_counted": sorted({v[2] for v in nc_vals}), "worst_set_counted": sorted({v[2] for v in c_vals}),
                         "relapse_max_not_counted": max(v[5] for v in nc_vals), "relapse_max_counted": max(v[5] for v in c_vals)}
        print(name, sc, len(reps), len(pieces), flush=True)
with open(a.out, "x") as f: json.dump(out, f, indent=1, sort_keys=True)
print("written")
