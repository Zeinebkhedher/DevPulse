"""Per-trial detail using ac14_eval.py's own ev() unchanged (its body is exec'd up to the report loop).
Recovery time per alignment = end of first healthy (R6) step - restart request; worst over 15 alignments."""
import sys, re
src = open("ac14_eval.py").read(); src = src[:src.index("worst_all, fails, rows")]
g = {"__name__": "x"}; sys.argv = ["x"] + sys.argv[1:]; exec(src, g)
S, ev, trials, D, end, up = g["S"], g["ev"], g["trials"], g["D"], g["end"], g["up"]
# scrape completeness outside outages
outs = [(s, t + 15) for _, s, t in trials]
for h, p in S.items():
    ts = [x for x, _ in p if up + 30 <= x < end]
    gaps = [(a, b) for a, b in zip(ts, ts[1:]) if b - a > 15 and not any(s - 15 <= a and b <= t + 30 for s, t in outs)]
    print(f"  {h}: {len(ts)} samples; gaps >15 s outside outages: {len(gaps)}")
allrec = []
for i, (out, stop, t) in enumerate(trials, 1):
    h2 = [(x, v) for x, v in S["H2"] if x >= t]
    inc = next((x - t for (x0, v0), (x, v) in zip(h2, h2[1:]) if v > v0), None)
    recs, steps = [], []
    for ph in range(D):
        s, bad = t + ph, 0
        while ev(s) != "R6": bad += 1; s += D
        recs.append(s + D - t); steps.append(bad)
    allrec += recs
    print(f"  trial {i:2d}: outage {out:3d}s | first H2 increase scraped +{inc:5.1f}s | recovery (end of 1st healthy step) "
          f"min {min(recs):4.1f}s / max {max(recs):4.1f}s | non-healthy steps per alignment {sorted(set(steps))} (max {max(steps)})")
print(f"  ALL: worst recovery {max(allrec):.1f}s after restart request; AC14 bound = 2 non-healthy steps + 1 healthy step = 45 s from step start")
