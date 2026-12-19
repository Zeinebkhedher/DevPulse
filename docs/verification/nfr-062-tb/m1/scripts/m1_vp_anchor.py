"""M1 / A1: classify each of the 34 verdict-changing points of rev5.5 section 7.7 as T-anchored or S-anchored (exact; offline).

A point beta is T-anchored if beta = x - e for some sample stamp x and some T-anchored window edge e of that restart
(T + ph + 15 k + {-20, 0, +15}), and S-anchored if e is an outage-window edge (S + 12 + ph + 15 k + {-20, 0, +15}); edge sets and
sample stamps as in m1_a1_a2_dec.py (class Run exec'd from that file unchanged). Only S-anchored points can move under the
rounding of S and T (A1). Input: the regenerated, hash-matched audit_points_v8b_verdict_points.txt. Writes a NEW TSV (mode x).
Usage: python3 -I -B m1_vp_anchor.py --evidence DIR --dec PATH/m1_a1_a2_dec.py --points PATH/audit_points_v8b_verdict_points.txt --out NEW.tsv"""
import argparse, re
from decimal import Decimal as D
ap = argparse.ArgumentParser()
for k in ("--evidence", "--dec", "--points", "--out"): ap.add_argument(k, required=True)
a = ap.parse_args()
src = open(a.dec).read(); g = {"__name__": "m1dec"}
exec("import argparse, contextlib, datetime as dt, io, json, os, re, sys, time\nfrom decimal import Decimal as D\nMS, HALF = D('0.001'), D('0.0005')\n", g)
g["EV"] = a.evidence.rstrip("/") + "/"
exec(src[src.index("RUNS = {"):src.index("def analyse(")], g)
runs = {n: g["Run"](n, True) for n in ("pub", "base", "bounded")}; RN = {"pub": "public-API", "base": "base", "bounded": "bounded"}
rows = ["run\trestart\tkind\tscenario\tbeta\tT_anchored\tS_anchored"]; n = {"T": 0, "S": 0, "both": 0, "none": 0}
for line in open(a.points):
    m = re.search(r"(pub|base|bounded)\s+restart\s+(\d+) (C|W) (\w+)\s+beta =\s+(\S+) s", line)
    if not m: continue
    run, i, kind, sc, b = m.groups(); i = int(i); b = D(b); R = runs[run]; eT, eS = R.edges(i)
    inT = any(x - e == b for x in R.xs for e in eT); inS = any(x - e == b for x in R.xs for e in eS)
    n["both" if inT and inS else "T" if inT else "S" if inS else "none"] += 1
    rows.append(f"{RN[run]}\t{i}\t{kind}\t{sc}\t{b}\t{'yes' if inT else 'no'}\t{'yes' if inS else 'no'}")
assert len(rows) == 35, len(rows) - 1
with open(a.out, "x") as f: f.write("\n".join(rows) + "\n")
print(f"34 points: T-anchored only {n['T']}, S-anchored only {n['S']}, both {n['both']}, neither {n['none']}")
