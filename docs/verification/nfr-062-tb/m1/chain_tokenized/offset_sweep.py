"""Read-only sensitivity of every archived AC14 result to the host->VM offset theta.
The FR-117 rule core (ac14_eval.py head) and the evaluation loops of ac14_eval2.py and review_readings.py are exec'd
VERBATIM from the hash-verified scratchpad copy. The only change is the injected sample series: every Prometheus (VM-clock)
timestamp x is mapped to the host clock as x - theta, which is equivalent to moving the host anchors (UP, S, T, END) by +theta."""
import io, json, re, sys, contextlib
C = "@SCRATCHPAD@/evcopy/"
SRC = open(C + "public-api-sdk-1.46.1/ac14_eval.py").read(); HEAD = SRC[:SRC.index("worst_all, fails, rows")]
E2 = open(C + "public-api-sdk-1.46.1/ac14_eval2.py").read(); E2T = E2[E2.index("exec(head, g)\n") + len("exec(head, g)\n"):]
RR = open(C + "public-api-sdk-1.46.1/review_readings.py").read(); RRT = RR[RR.index("exec(head, g)") + len("exec(head, g)"):]
RAW = {"pub": C + "public-api-sdk-1.46.1/raw_samples_pub.json", "base": C + "sdk-1.29.0-private-internals/raw_samples_base.json",
       "bounded": C + "sdk-1.29.0-private-internals/raw_samples_bounded.json"}
def ns(raw, theta):
    series = {h: [{"metric": s["metric"], "values": [[float(t) - theta, v] for t, v in s["values"]]} for s in res] for h, res in raw["series"].items()}
    def _agg(res):
        pts = {}
        for s in res:
            for ts, v in s["values"]: pts[float(ts)] = pts.get(float(ts), 0.0) + float(v)
        return sorted(pts.items())
    head = HEAD.replace("S = {h: raw(s) for h, s in SEL.items()}", "S = {h: _agg(_raw[h]) for h in SEL}")
    g = {"__name__": "x", "_agg": _agg, "_raw": series, "open": lambda *a, **k: io.StringIO(raw["log"])}
    argv = sys.argv; sys.argv = ["x", "-", "-"]; exec(head, g); sys.argv = argv
    return g
def run(raw, theta):
    g = ns(raw, theta); out = {}
    for lim in (1, 2):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): exec(E2T, {"g": g, "limit": lim, "float": float})
        out[f"eval2_L{lim}"] = buf.getvalue()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf): exec(RRT, {"g": g})
    out["readings"] = buf.getvalue()
    return out
def verdicts(o):
    """Classification content only: per-trial step counts / alignments / PASS-FAIL / outage-healthy / relapse, without the
    continuous timing figures (first H2, recovery seconds) that shift by theta by construction."""
    strip = lambda s: re.sub(r"first H2 \+\s*[\d.]+s \| recovery [\d.]+-[\d.]+s \| ", "", re.sub(r"worst recovery [\d.]+s", "", s))
    return {k: strip(v) for k, v in o.items()}
if __name__ == "__main__":
    theta_b = json.load(open("@SCRATCHPAD@/theta.json"))
    for run_name, path in RAW.items():
        raw = json.load(open(path)); base = run(raw, 0.0); vb = verdicts(base)
        # 1) fidelity: theta=0 reproduces the archived scripts' outputs (checked against the direct runs separately)
        # 2) reconstructed interval, 1 ms grid
        lo, hi = theta_b["pub" if run_name == "pub" else "base"] if run_name != "bounded" else theta_b["bounded"]
        if run_name != "pub":   # base and bounded ran in parallel on the same VM: intersect both bounds
            lo, hi = max(theta_b["base"][0], theta_b["bounded"][0]), min(theta_b["base"][1], theta_b["bounded"][1])
        grid = [round(lo + i * 0.001, 3) for i in range(int(round((hi - lo) / 0.001)) + 1)]
        changed = [th for th in grid if verdicts(run(raw, th)) != vb]
        print(f"== {run_name}: reconstructed theta in [{lo:+.3f}, {hi:+.3f}] -> {len(grid)} offsets tested at 1 ms, classification changes at {len(changed)}")
        # 3) distance to the nearest change, both directions, 5 ms steps up to 5 s
        for sgn in (+1, -1):
            k, hit = 1, None
            while k * 0.005 <= 5.0:
                th = round(sgn * k * 0.005, 3); o = run(raw, th)
                if verdicts(o) != vb: hit = (th, o); break
                k += 1
            if hit:
                th, o = hit
                diff = [(k2, a, b) for k2 in vb for a, b in zip(vb[k2].splitlines(), verdicts(o)[k2].splitlines()) if a != b]
                print(f"   first change at theta = {th:+.3f} s:")
                for k2, a, b in diff[:6]: print(f"     [{k2}] was: {a.strip()[:150]}\n     {'':{len(k2)+2}} now: {b.strip()[:150]}")
            else: print(f"   no change for theta up to {sgn*5:+.1f} s")
