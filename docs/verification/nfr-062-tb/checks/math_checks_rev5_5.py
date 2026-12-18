"""rev5.5 independent mathematical checks (documentation review only).
Reads committed evidence [A] read-only; exact Decimal arithmetic throughout; writes nothing (stdout only).
Does NOT run the archived evaluator, Docker, TB or any experiment.
Checks: R2 (which of d / c+1ms binds in A1, A2; V-W band endpoints), R3 (rounding exposure of S-anchored quantities),
R5 (rev3 event-matching rule applied to the historical logs), R8 (exact c_done - T), L6 (input representation)."""
import json, re, datetime as dt, pathlib
from decimal import Decimal as Dm
# Published copy: the evidence path is derived from this file's location in the repository (originally an absolute local path).
EV = str(pathlib.Path(__file__).resolve().parents[2].parent / "requirements" / "evidence" / "nfr-062-ac14-restart") + "/"
RUNS = {"public-API": (EV + "public-api-sdk-1.46.1/trials_pub.log", EV + "public-api-sdk-1.46.1/collector.log", EV + "public-api-sdk-1.46.1/raw_samples_pub.json"),
        "base": (EV + "sdk-1.29.0-private-internals/trials_base.log", EV + "sdk-1.29.0-private-internals/container_logs/base_collector.log", EV + "sdk-1.29.0-private-internals/raw_samples_base.json"),
        "bounded": (EV + "sdk-1.29.0-private-internals/trials_bounded.log", EV + "sdk-1.29.0-private-internals/container_logs/bounded_collector.log", EV + "sdk-1.29.0-private-internals/raw_samples_bounded.json")}
MS, D, TOL = Dm("0.001"), Dm(15), Dm(2)   # TOL: search tolerance (s) for locating log events around host anchors; reported, not assumed
def epoch(s):   # RFC3339 'YYYY-MM-DDTHH:MM:SS.fffZ' -> exact Decimal seconds
    a, frac = s.rstrip("Z").split(".")
    return Dm(int(dt.datetime.fromisoformat(a).replace(tzinfo=dt.timezone.utc).timestamp())) + Dm("0." + frac)
LINE = re.compile(r"^(\S+Z) (\S+Z)\t\w+\t\S+\t(.*?)\t(\{.*)$")
def events(path):
    out = []
    for l in open(path):
        m = LINE.match(l.rstrip("\n"))
        if not m: continue
        msg = m.group(3); iid = re.search(r'"service.instance.id": "([^"]+)"', m.group(4))
        out.append((epoch(m.group(1)), epoch(m.group(2)), msg, iid.group(1) if iid else None))
    return out
def dist_int(x): f = x - int(x); return min(f, 1 - f) if f >= 0 else min(-f, 1 + f)

print("== L6 input representation")
series = {}
for run, (tl, cl, rs) in RUNS.items():
    raw = json.loads(open(rs).read(), parse_float=Dm)   # exact decimals as written in the file
    ts_ok, nonint, nvals, types = True, 0, 0, set()
    agg = {}
    for h, res in raw["series"].items():
        pts = {}
        for s in res:
            for ts, v in s["values"]:
                types.add((type(ts).__name__, type(v).__name__)); nvals += 1
                if Dm(ts) != Dm(ts).quantize(MS): ts_ok = False
                if Dm(v) != Dm(v).to_integral_value(): nonint += 1
                pts[Dm(ts)] = pts.get(Dm(ts), Dm(0)) + Dm(v)
        agg[h] = sorted(pts.items())
    series[run] = agg
    print(f"{run}: {nvals} sample values; (ts, value) JSON types {sorted(types)}; all ts on 1 ms grid: {ts_ok}; non-integer values: {nonint};"
          f" log embedded equals trials log file: {raw['log'] == open(tl).read()}")

print("\n== per-restart quantities (exact; seconds)")
VW = {}
for run, (tl, cl, rs) in RUNS.items():
    L = open(tl).read(); UP = Dm(re.search(r"UP=(\d+)", L).group(1)); END = Dm(re.search(r"END=(\d+)", L).group(1))
    tr = [(Dm(o), Dm(s), Dm(t)) for o, s, t in re.findall(r"TRIAL outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", L)]
    ev = events(cl)
    first_start = next(e for e in ev if e[2] == "Starting otelcol...")
    lower = first_start[1] - (UP + 1)
    uppers, amb = [], []
    print(f"-- {run}: UP={UP} END={END}; first 'Starting otelcol...' c={first_start[1]} -> V-W lower endpoint c_start,0 - (UP+1) = {lower}")
    for i, (out, S, T) in enumerate(tr, 1):
        nxt = tr[i][1] if i < len(tr) else END
        sig = [e for e in ev if e[2] == "Received signal from OS" and S - TOL <= e[0] <= T + TOL]
        done = [e for e in ev if e[2] == "Shutdown complete." and S - TOL <= e[0] <= T + TOL]
        start = [e for e in ev if e[2] == "Starting otelcol..." and T - TOL <= e[0] <= nxt + TOL]
        grpc = [e for e in ev if e[2] == "Starting GRPC server" and T - TOL <= e[0] <= nxt + TOL]
        ok = len(sig) == len(done) == len(start) == len(grpc) == 1 and sig[0][3] == done[0][3] and start[0][3] == grpc[0][3] and sig[0][3] != start[0][3]
        if not ok: amb.append(i); print(f"  restart {i:2d}: EVENT MATCH AMBIGUOUS sig {len(sig)} done {len(done)} start {len(start)} grpc {len(grpc)}"); continue
        (ds, cs, _, _), (dd, cd, _, _), (dst, cst, _, _) = sig[0], done[0], start[0]
        A1, A1b = min(ds, cs + MS) - S, ("d" if ds < cs + MS else "c+1ms")
        A2, A2b = min(dst, cst + MS) - T, ("d" if dst < cst + MS else "c+1ms")
        cdT, A3 = cd - T, cd - (T - out)
        uppers.append((min(A1, A2), i, "A1" if A1 <= A2 else "A2", A1b if A1 <= A2 else A2b))
        # R3: S-anchored exposure. Outage step s = S+12+ph+kD is used iff ph+kD <= T-S-27; loop end: steps T+ph+kD counted iff ph+kD+15 <= min(nxt-T, 75)
        g_out = dist_int(T - S - 27); lim = nxt - T
        g_nxt = dist_int(lim) if lim < 75 else None
        # S-anchored breakpoints beta = x - e, e in {s-20, s, s+15} for every outage step s actually used, x every sample stamp (H1..H4)
        steps = [S + 12 + ph + k * D for ph in range(15) for k in range(20) if S + 12 + ph + k * D + D <= T]
        edges = sorted({e for s in steps for e in (s - 20, s, s + D)})
        xs = sorted({x for h in series[run] for x, _ in series[run][h]})
        def near(lo, hi, m):   # S-anchored breakpoints within [lo - m, hi + m]
            return sum(1 for x in xs for e in edges if lo - m <= x - e <= hi + m)
        vm3 = near(A3, A2, MS)
        print(f"  restart {i:2d}: c_done-T {cdT} | A3 {A3} | A1 {A1} ({A1b} binds) | A2 {A2} ({A2b} binds) | "
              f"T-S-27 to nearest integer {g_out} | nxt-T {lim}{'' if g_nxt is None else f' (< 75; to nearest integer {g_nxt})'} | "
              f"S-anchored breakpoints in VM-3 range +-1 ms: {vm3}")
        VW.setdefault(run, []).append((i, edges, xs))
    up = min(uppers)
    print(f"  V-W upper endpoint min_i min(A1_i, A2_i) = {up[0]} (restart {up[1]}, {up[2]}, {up[3]} binds); band [{lower}, {up[0]}]; ambiguous matches: {amb or 'none'}")
    lo_b, hi_b = lower, up[0]
    for i, edges, xs in VW[run]:
        n = sum(1 for x in xs for e in edges if lo_b - MS / 2 <= x - e <= hi_b + MS / 2)
        if n: print(f"    V-W: restart {i}: {n} S-anchored breakpoints within the band +-0.5 ms")
    print(f"    V-W: last restart END - T = {END - tr[-1][2]} (END truncated: real loop end in [END, END+1))")
