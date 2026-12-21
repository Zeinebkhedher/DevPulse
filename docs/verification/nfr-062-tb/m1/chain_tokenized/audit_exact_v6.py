"""Exact (not grid) per-trial classification over offset ranges, read-only.
Why exact: in ac14_eval.py, ev(s) depends on theta only through window membership a <= x - theta < b, with x a sample
timestamp (1 ms resolution) and a, b window edges = T + integer or stop + integer (T, stop: 1 ms resolution). All other
eval2 quantities use theta-free anchors (nxt, t + 75, stop + 12 ...). So the classification is constant on every piece
(beta_i, beta_i+1] between consecutive breakpoints beta = x - e (all on the 1 ms lattice). Evaluating one interior point
per piece, plus the range end points, covers EVERY real theta in the range (in exact arithmetic; at a breakpoint itself,
float rounding in the archived code could in principle pick either neighbour, so breakpoint values are reported as such).
Rule code: the ev() head and the eval2 loop are exec'd verbatim; the only text change restricts the eval2 trial loop to one
trial (`enumerate(trials, 1)` -> a one-element list), which leaves every per-trial computation unchanged. Each run is
cross-checked against offset_sweep.run() (full verbatim pipeline) at random offsets.
Scenarios per trial: OBS = [-160 s, A2] (tested range; mathematically (-inf, A2]); VM = [A3, A2]; VW = common run band."""
import io, json, re, sys, random, contextlib
from decimal import Decimal as Dd, Decimal as D
import datetime as dt
sys.path.insert(0, "@SCRATCHPAD@")
import offset_sweep as O
EV = "@EVIDENCE@/"
RUNS = {"pub": ("public-api-sdk-1.46.1/collector.log", "public-api-sdk-1.46.1/trials_pub.log"),
        "base": ("sdk-1.29.0-private-internals/container_logs/base_collector.log", "sdk-1.29.0-private-internals/trials_base.log"),
        "bounded": ("sdk-1.29.0-private-internals/container_logs/bounded_collector.log", "sdk-1.29.0-private-internals/trials_bounded.log")}
def ts(s):
    b, f = s.rstrip("Z").split("."); return D(int(dt.datetime.strptime(b, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())) + D("0." + f)

V5 = json.load(open("@SCRATCHPAD@/audit_recheck_v5.json"))
LOOP = "for i, (out, stop, t) in enumerate(trials, 1):"
assert O.E2T.count(LOOP) == 1
E2ONE = O.E2T.replace(LOOP, "for i, (out, stop, t) in [(ONLY, trials[ONLY - 1])]:")
def parse(line):
    return {"D60_or_le2": re.search(r"(PASS|FAIL)\s*$", line).group(1), "worst": int(re.search(r"steps \d+-(\d+)", line).group(1)),
            "within": int(re.search(r"within limit\s+(\d+)/15", line).group(1)), "outage_healthy": int(re.search(r"healthy (\d+) \|", line).group(1)),
            "relapse": int(re.search(r"relapses (\d+)", line).group(1))}
def make(run):
    raw = json.load(open(O.RAW[run])); g = O.ns(raw, 0.0); S0 = {h: list(v) for h, v in g["S"].items()}
    xs = sorted({Dd(repr(x)) for v in S0.values() for x, _ in v})
    trials = g["trials"]
    def classify(i, theta):
        o_, stop_, t_ = trials[i - 1]          # keep only samples that can fall in trial i's windows for theta in [-160, +1]
        g["S"] = {h: [(x - theta, v) for x, v in S0[h] if stop_ - 170 <= x <= t_ + 77] for h in S0}   # same arithmetic as O.ns
        res = {}
        for lim in (1, 2):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf): exec(E2ONE, {"g": g, "limit": lim, "float": float, "ONLY": i})
            line = [l for l in buf.getvalue().splitlines() if re.match(rf"\s*trial\s+{i}:", l)][0]
            res[lim] = parse(line)
        return (res[1]["D60_or_le2"], res[2]["D60_or_le2"], res[1]["worst"], res[1]["within"], res[1]["outage_healthy"], res[1]["relapse"])
    return raw, g, S0, xs, trials, classify
def breakpoints(xs, out, stop, t, lo, hi):
    T, Sp = Dd(repr(t)), Dd(repr(stop)); xs = [x for x in xs if Sp - 170 <= x <= T + 77]
    edges = {T + j for j in range(-25, 96)} | {Sp + j for j in range(-10, int(T - Sp) + 3)}
    lo_d, hi_d = Dd(repr(lo)), Dd(repr(hi))
    return sorted({x - e for x in xs for e in edges if lo_d < x - e < hi_d})
out_all = {}
for run in ("pub", "base", "bounded"):
    raw, g, S0, xs, trials, classify = make(run)
    # fidelity cross-check vs the full verbatim pipeline
    rnd = random.Random(7); mism = 0
    for _ in range(12):
        th = round(rnd.uniform(-3, 0.3), 4); i = rnd.randint(1, 12); full = O.run(raw, th)
        l1 = re.search(rf"trial\s+{i}:.*", full["eval2_L1"]).group(0); l2 = re.search(rf"trial\s+{i}:.*", full["eval2_L2"]).group(0)
        ref = (parse(l1)["D60_or_le2"], parse(l2)["D60_or_le2"], parse(l1)["worst"], parse(l1)["within"], parse(l1)["outage_healthy"], parse(l1)["relapse"])
        mism += ref != classify(i, th)
    rb = V5[run]; run_out = {"fidelity_mismatches_of_12": mism, "trials": {}}
    cl, tl = RUNS[run]; ev_ = {"sig": [], "done": [], "start": []}
    for l in open(EV + cl):
        q = l.split()
        for kk, n in (("Received signal from OS", "sig"), ("Shutdown complete.", "done"), ("Starting otelcol...", "start")):
            if kk in l: ev_[n].append((ts(q[0]), ts(q[1])))
    MS = Dd("0.001"); L = open(EV + tl).read(); up = int(re.search(r"UP=(\d+)", L).group(1))
    trD = [(int(a), Dd(b), Dd(c)) for a, b, c in re.findall(r"outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", L)]
    A2s = [float(min(ev_["start"][k + 1][0], ev_["start"][k + 1][1] + MS) - T) for k, (o, S, T) in enumerate(trD)]
    A1s = [float(min(ev_["sig"][k][0], ev_["sig"][k][1] + MS) - S) for k, (o, S, T) in enumerate(trD)]
    A3s = [float(ev_["done"][k][1] - (T - o)) for k, (o, S, T) in enumerate(trD)]
    vw_lo = float(ev_["start"][0][1] - (up + 1)); vw_hi = min(min(a, b) for a, b in zip(A1s, A2s))
    assert abs(vw_lo - rb["vw_lower_from_UP"]) < 1e-9
    run_out["VW_common_band"] = [vw_lo, vw_hi]
    for k, (o, stop, t) in enumerate(trials):
        i = k + 1; A2, A3 = A2s[k], A3s[k]
        tr = {}
        for sc, (lo, hi) in (("OBS", (-160.0, A2)), ("VM", (A3, A2)), ("VW", (vw_lo, vw_hi))):
            bps = breakpoints(xs, o, stop, t, lo, hi)
            pts = [lo, hi] + [float((a + b) / 2) for a, b in zip([Dd(repr(lo))] + bps, bps + [Dd(repr(hi))])]
            pieces = []
            for p, a, b in zip(pts[2:], [Dd(repr(lo))] + bps, bps + [Dd(repr(hi))]):
                pieces.append((str(a), str(b), classify(i, p)))
            ends = {"lo": classify(i, lo), "hi": classify(i, hi)}
            vals = sorted({c for _, _, c in pieces} | set(ends.values()))
            trans = [(pieces[j][1], pieces[j][2], pieces[j + 1][2]) for j in range(len(pieces) - 1) if pieces[j][2][0] != pieces[j + 1][2][0]]
            tr[sc] = {"range": [lo, hi], "n_breakpoints": len(bps), "values": vals, "D60_transitions": trans}
        run_out["trials"][i] = tr
        print(run, i, {sc: (len(v["values"]), v["n_breakpoints"]) for sc, v in tr.items()}, flush=True)
    out_all[run] = run_out
json.dump(out_all, open("@SCRATCHPAD@/audit_exact_v6.json", "x"), indent=1, default=str)
print("done")
