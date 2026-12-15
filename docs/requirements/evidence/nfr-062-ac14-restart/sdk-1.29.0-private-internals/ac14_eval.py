"""AC14 evaluation per restart trial, frozen FR-117 rules (experiment only). Usage: ac14_eval.py <prom_url> <trials log>"""
import json, re, sys, urllib.parse, urllib.request
url, log = sys.argv[1], sys.argv[2]; D = 15
L = open(log).read(); up = int(re.search(r"UP=(\d+)", L).group(1)); end = int(re.search(r"END=(\d+)", L).group(1))
trials = [(int(o), float(s), float(t)) for o, s, t in re.findall(r"TRIAL outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", L)]
SEL = {"H1": 'up{job="otel-collector"}', "H2": 'otelcol_receiver_accepted_metric_points_total{receiver="otlp"}',
       "H3": 'otelcol_exporter_send_failed_metric_points_total{exporter="otlphttp/prom"}', "H4": 'otelcol_receiver_refused_metric_points_total{receiver="otlp"}'}
def raw(sel):
    r = json.load(urllib.request.urlopen(f"{url}/api/v1/query?" + urllib.parse.urlencode({"query": f"{sel}[{end - up + 120}s]", "time": end + 5})))["data"]["result"]
    pts = {}
    for s in r:
        for ts, v in s["values"]: pts[float(ts)] = pts.get(float(ts), 0.0) + float(v)
    return sorted(pts.items())
S = {h: raw(s) for h, s in SEL.items()}
win = lambda p, a, b: [(t, v) for t, v in p if a <= t < b]
def ev(s):
    h1 = win(S["H1"], s, s + D)
    if len(h1) < 1 or any(v == 0 for _, v in h1): return "R2"
    for h, rule, bad in (("H2", "R3", lambda x: x == 0), ("H3", "R4", lambda x: x > 0), ("H4", "R5", lambda x: x > 0)):
        b, st = win(S[h], s - 20, s), win(S[h], s, s + D)
        if not b or not st: return rule
        inc, prev = 0.0, b[-1][1]
        for _, v in st: inc += v - prev if v >= prev else v; prev = v
        if bad(inc): return rule
    return "R6"
worst_all, fails, rows = 0, 0, []
for i, (out, stop, t) in enumerate(trials, 1):
    nxt = trials[i][1] if i < len(trials) else end
    first_up = next((x - t for x, v in S["H1"] if x >= t and v == 1), None)
    first_h2 = next((x - t for x, _ in S["H2"] if x >= t), None)
    outage_healthy = sum(1 for ph in range(D) for k in range(20) if stop + 12 + ph + k * D + D <= t and ev(stop + 12 + ph + k * D) == "R6")
    worst, relapse, never = 0, 0, 0
    for ph in range(D):
        s, bad, ok = t + ph, 0, False
        while s + D <= min(nxt, t + 75):
            r = ev(s)
            if r == "R6": ok = True
            elif ok: relapse += 1
            else: bad += 1
            s += D
        if not ok: never += 1
        worst = max(worst, bad)
    passed = worst <= 2 and never == 0 and relapse == 0 and outage_healthy == 0
    fails += not passed; worst_all = max(worst_all, worst)
    rows.append(f"  trial {i:2d}: outage {out:3d}s | first up=1 +{first_up:5.1f}s | first H2 +{first_h2:5.1f}s | worst non-healthy steps {worst} | "
                f"no-recovery phases {never} | relapses {relapse} | healthy during outage {outage_healthy} | {'PASS' if passed else 'FAIL'}")
print(f"{len(trials)} trials x {D} alignments"); print("\n".join(rows))
print(f"WORST non-healthy steps after restart request: {worst_all} (AC14 limit 2) | trials failing: {fails}/{len(trials)}")
