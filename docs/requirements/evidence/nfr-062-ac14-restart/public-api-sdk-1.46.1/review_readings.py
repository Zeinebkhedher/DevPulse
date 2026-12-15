"""Read-only: re-evaluates archived samples with ac14_eval.py's unchanged ev() under two readings of 'healthy within 2 steps'."""
import json, re, sys
raw = json.load(open(sys.argv[1])); L = raw["log"]
src = open("ac14_eval.py").read()
head = src[:src.index("worst_all, fails, rows")]
head = head.replace("S = {h: raw(s) for h, s in SEL.items()}", "S = {h: agg(raw_json[h]) for h in SEL}")
def agg(res):
    pts = {}
    for s in res:
        for ts, v in s["values"]: pts[float(ts)] = pts.get(float(ts), 0.0) + float(v)
    return sorted(pts.items())
open("/dev/null")
g = {"__name__": "x", "agg": agg, "raw_json": raw["series"], "open": lambda *a, **k: __import__("io").StringIO(L)}
sys.argv = ["x", "unused", "log"]; exec(head, g)
ev, trials, D = g["ev"], g["trials"], g["D"]
tot_a = tot_b = 0
for i, (out, stop, t) in enumerate(trials, 1):
    counts = []
    for ph in range(D):
        s, bad = t + ph, 0
        while ev(s) != "R6": bad += 1; s += D
        counts.append(bad)
    a = sum(c <= 2 for c in counts); b = sum(c <= 1 for c in counts)
    tot_a += a == D; tot_b += b == D
    print(f"  trial {i:2d}: non-healthy steps by alignment {counts} | reading A (<=2) {a}/15 | reading B (<=1) {b}/15")
print(f"  trials passing at all 15 alignments: reading A {tot_a}/12, reading B {tot_b}/12")
