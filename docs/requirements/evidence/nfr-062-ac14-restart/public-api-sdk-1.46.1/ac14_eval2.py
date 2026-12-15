"""AC14 evaluation with FR-117 rules taken unchanged from ac14_eval.py (its ev() is exec'd verbatim).
Usage: ac14_eval2.py <limit> --prom <url> <trials log>   |   ac14_eval2.py <limit> --json <raw_samples.json>
limit = max non-healthy steps before the first healthy step (Option B: 1). Steps start at/after the restart request,
at all 15 alignments. Outage check: every step lying entirely in [stop+12 s, restart request). Relapse: any non-healthy
step after the first healthy one, for steps ending by min(next stop, restart+75 s)."""
import io, json, sys
limit, mode, arg = int(sys.argv[1]), sys.argv[2], sys.argv[3:]
src = open("ac14_eval.py").read(); head = src[:src.index("worst_all, fails, rows")]
if mode == "--json":
    raw = json.load(open(arg[0])); L = raw["log"]
    head = head.replace("S = {h: raw(s) for h, s in SEL.items()}", "S = {h: _agg(_raw[h]) for h in SEL}")
    def _agg(res):
        pts = {}
        for s in res:
            for ts, v in s["values"]: pts[float(ts)] = pts.get(float(ts), 0.0) + float(v)
        return sorted(pts.items())
    g = {"__name__": "x", "_agg": _agg, "_raw": raw["series"], "open": lambda *a, **k: io.StringIO(L)}; sys.argv = ["x", "-", "-"]
else:
    g = {"__name__": "x"}; sys.argv = ["x", arg[0], arg[1]]
exec(head, g)
S, ev, trials, D, end = g["S"], g["ev"], g["trials"], g["D"], g["end"]
fails, worst_steps, worst_rec = 0, 0, 0.0
for i, (out, stop, t) in enumerate(trials, 1):
    nxt = trials[i][1] if i < len(trials) else end
    steps, recs, relapse, never = [], [], 0, 0
    for ph in range(D):
        s, bad, ok, first = t + ph, 0, False, None
        while s + D <= min(nxt, t + 75):
            r = ev(s)
            if r == "R6":
                if not ok: first = s
                ok = True
            elif ok: relapse += 1
            else: bad += 1
            s += D
        never += not ok; steps.append(bad); recs.append(first + D - t if ok else float("inf"))
    outage = [stop + 12 + ph + k * D for ph in range(D) for k in range(20) if stop + 12 + ph + k * D + D <= t]
    out_healthy = sum(ev(s) == "R6" for s in outage)
    h2 = next((x - t for x, _ in S["H2"] if x >= t), float("nan"))
    ok_n = sum(b <= limit for b in steps)
    passed = ok_n == D and never == 0 and relapse == 0 and out_healthy == 0
    fails += not passed; worst_steps = max(worst_steps, max(steps)); worst_rec = max(worst_rec, max(recs))
    print(f"  trial {i:2d}: outage {out:3d}s | first H2 +{h2:5.1f}s | recovery {min(recs):4.1f}-{max(recs):4.1f}s | "
          f"non-healthy steps {min(steps)}-{max(steps)} | alignments within limit {ok_n:2d}/{D} | outage steps {len(outage)}, healthy {out_healthy} | "
          f"relapses {relapse} | no-recovery {never} | {'PASS' if passed else 'FAIL'}")
print(f"  limit {limit}: worst non-healthy steps {worst_steps}, worst recovery {worst_rec:.1f}s after restart request, trials failing {fails}/{len(trials)}")
