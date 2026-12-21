"""M1 / A1: numerical check that a rounding of T is equivalent to a substitution of S (exact decimals [DEC]; offline; read-only).

Claim (AC, VM-3; theta_i := V(t_T) - T_i against the recorded T_i). If the recorded T_i were T_i + tau, the same physical
configuration has theta'_i = theta_i - tau; every sample maps to x - theta'_i = x - theta_i + tau and is compared with
T-anchored edges T_i + tau + c (unchanged relation) and with S-anchored edges S_i + c (equivalent to S_i - tau with theta_i).
So   evaluator(T_i + tau, phi - tau) == evaluator(T_i, phi, S_i -> S_i - tau),
as long as the loop end nxt (= S_{i+1} or END) does not bind within |tau| and the outage-step set does not change (both
checked by m1_a1_a2_dec.py: margins >= 0.180 s). This script tests the identity with the frozen evaluator itself (T really
modified in the trial list), at (a) every A1 pair that the first pass found changed (compared with the stored perturbed
result), and (b) 120 seeded random lattice points per restart, 4 values of tau each.
Usage: python3 -I -B m1_a1_tcheck.py --evidence DIR --dec PATH/m1_a1_a2_dec.py --a1 PATH/m1_a1_a2_dec.json --out NEW.json"""
import argparse, json, random, time
from decimal import Decimal as D
ap = argparse.ArgumentParser()
for k in ("--evidence", "--dec", "--a1", "--out"): ap.add_argument(k, required=True)
a = ap.parse_args()
src = open(a.dec).read(); g = {"__name__": "m1dec"}
exec("import argparse, contextlib, datetime as dt, io, json, os, re, sys, time\nfrom decimal import Decimal as D\nMS, HALF = D('0.001'), D('0.0005')\n", g)
g["EV"] = a.evidence.rstrip("/") + "/"
exec(src[src.index("RUNS = {"):src.index("def analyse(")], g)
Run, MS = g["Run"], g["MS"]
A1 = json.load(open(a.a1))["A1"]
def with_T(R, i, phi, tau):
    """Frozen evaluator with the recorded T_i replaced by T_i + tau (not memoized)."""
    t0 = R.trials0; o, s, t = t0[i - 1]; tr = list(t0); tr[i - 1] = (o, s, t + tau); R.trials0 = tr
    try: return R._classify(i, phi, D(0), None)
    finally: R.trials0 = t0
rng = random.Random(20261218); out = {"identity_failures": [], "n_checked": 0, "n_checked_stored_pairs": 0}; t0 = time.time()
for name in ("pub", "base", "bounded"):
    R = Run(name, True)
    for i in range(1, len(R.trD) + 1):
        for key in ("AC",):
            for rep, eps, ref, per in A1[name][str(i)][key]["pairs_changed"]:     # stored: classify(i, rep, eps) == per
                tau = -D(eps); got = with_T(R, i, D(rep) - tau, tau); out["n_checked"] += 1; out["n_checked_stored_pairs"] += 1
                if list(got) != per: out["identity_failures"].append([name, i, rep, eps, "stored", per, list(got)])
        lo, hi = D(-160), R.A2[i - 1]
        for _ in range(120):
            phi = (lo + (hi - lo) * D(rng.random())).quantize(MS)
            for tau in (D("0.0005"), D("-0.0005"), MS, -MS):
                if not (lo <= phi - tau <= hi): continue
                a_, b_ = with_T(R, i, phi - tau, tau), R.classify(i, phi, -tau); out["n_checked"] += 1
                if a_ != b_: out["identity_failures"].append([name, i, str(phi), str(tau), "random", list(b_), list(a_)])
        print(name, i, out["n_checked"], len(out["identity_failures"]), f"{time.time() - t0:.0f}s", flush=True)
with open(a.out, "x") as f: json.dump(out, f, indent=1)
print("checked", out["n_checked"], "stored pairs", out["n_checked_stored_pairs"], "failures", len(out["identity_failures"]))
