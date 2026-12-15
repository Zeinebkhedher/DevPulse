import sys
src = open("ac14_eval.py").read(); src = src[:src.index("worst_all, fails, rows")]
g = {"__name__": "x"}; sys.argv = ["x"] + sys.argv[1:]; exec(src, g)
S, ev, trials, D, end, up = g["S"], g["ev"], g["trials"], g["D"], g["end"], g["up"]
ts = [x for x, _ in S["H2"] if up + 30 <= x < end]
print("  H2 gaps >15 s:", [(round(a - up), round(b - a, 1)) for a, b in zip(ts, ts[1:]) if b - a > 15])
print("  restart requests (s after UP):", [round(t - up) for _, _, t in trials])
for i, (out, stop, t) in enumerate(trials, 1):
    f = next(x for x, _ in S["H2"] if x >= t) - t
    # phase-0 worst case: steps [t,t+15),[t+15,t+30) may be non-healthy; [t+30,t+45) needs an H2 reference in [t+10,t+30)
    print(f"  trial {i:2d}: first post-restart H2 scrape +{f:5.1f}s -> slack to the 30 s threshold {30 - f:+6.1f}s")
