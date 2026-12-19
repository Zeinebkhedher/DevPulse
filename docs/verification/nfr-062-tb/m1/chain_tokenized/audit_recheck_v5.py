"""Historical audit re-check v5 (read-only). R was never recorded; no archived monotonic reading exists.
Per-trial theta bands under three scenarios (theta = VM - host wall; sample x maps to host x - theta):
  OBS : upper bound A2 only (needs: shared VM clock; no host wall step in the ~0.15-0.3 s between T and Collector start, or V-M);
        NO lower bound (none is supported by archived observations without a clock model) -> theta in [-80 s, A2]
  VM  : Assumption V-M (VM clock steady vs host monotonic over the outage; macOS sleep(OUT) >= OUT on that clock; host awake):
        lower A3 = c_done - (T - outage); upper A2. A1 dropped (needs |h_S - h_T| across the outage, never measured)
  VW  : Assumption V-W (VM clock = host wall + constant theta over the whole run): upper min(A1, A2); lower from UP only:
        start0 <= UP + 1 + theta  ->  theta >= c_start0 - (UP + 1)   (A3 unusable: needs the unrecorded wall clock at R)
Also: H1 sample continuity during outages (VM running => host not asleep)."""
import json, re, sys, datetime as dt
from decimal import Decimal as D
sys.path.insert(0, "@SCRATCHPAD@")
import offset_sweep as O, aggregate as A
EV = "@EVIDENCE@/"
RUNS = {"pub": ("public-api-sdk-1.46.1/collector.log", "public-api-sdk-1.46.1/trials_pub.log"),
        "base": ("sdk-1.29.0-private-internals/container_logs/base_collector.log", "sdk-1.29.0-private-internals/trials_base.log"),
        "bounded": ("sdk-1.29.0-private-internals/container_logs/bounded_collector.log", "sdk-1.29.0-private-internals/trials_bounded.log")}
def ts(s):
    b, f = s.rstrip("Z").split("."); return D(int(dt.datetime.strptime(b, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())) + D("0." + f)
MS = D("0.001")
GRID = sorted({round(-80 + 0.1 * i, 3) for i in range(781)} | {round(-2 + 0.002 * i, 3) for i in range(1151)})
def trial_key(o, i):
    l1 = re.search(rf"trial\s+{i}:.*", o["eval2_L1"]).group(0); l2 = re.search(rf"trial\s+{i}:.*", o["eval2_L2"]).group(0)
    al = re.search(rf"trial\s+{i}: non-healthy steps by alignment (\[.*?\])", o["readings"]).group(1)
    return {"D60": re.search(r"(PASS|FAIL)", l1).group(1), "le2": re.search(r"(PASS|FAIL)", l2).group(1),
            "worst": int(re.search(r"steps \d+-(\d+)", l1).group(1)), "within": int(re.search(r"within limit\s+(\d+)/15", l1).group(1)),
            "outage_healthy": int(re.search(r"healthy (\d+) \|", l1).group(1)), "relapse": int(re.search(r"relapses (\d+)", l1).group(1)), "cells": al}
out = {}
for run, (cl, tl) in RUNS.items():
    L = open(EV + tl).read(); up = int(re.search(r"UP=(\d+)", L).group(1))
    tr = [(int(o), D(s), D(t)) for o, s, t in re.findall(r"outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", L)]
    ev = {"sig": [], "done": [], "start": []}
    for l in open(EV + cl):
        p = l.split()
        for k, n in (("Received signal from OS", "sig"), ("Shutdown complete.", "done"), ("Starting otelcol...", "start")):
            if k in l: ev[n].append((ts(p[0]), ts(p[1])))
    raw = json.load(open(O.RAW[run]))
    h1 = sorted(float(t) for s in raw["series"]["H1"] for t, _ in s["values"])
    gaps = max(b - a for a, b in zip(h1, h1[1:]))
    vw_lo = float(ev["start"][0][1] - (up + 1))
    bands = {}
    for k, (o, S, T) in enumerate(tr):
        A2 = float(min(ev["start"][k + 1][0], ev["start"][k + 1][1] + MS) - T)
        A1 = float(min(ev["sig"][k][0], ev["sig"][k][1] + MS) - S)
        A3 = float(ev["done"][k][1] - (T - o))
        bands[k + 1] = {"OBS": (-80.0, A2), "VM": (A3, A2), "VW": (vw_lo, min(A1, A2)), "lifecycle_VM_nonempty": A3 <= A2,
                        "lifecycle_VW_nonempty": vw_lo <= min(A1, A2)}
    res = {th: O.run(raw, th) for th in GRID}
    agg = {th: A.summary(o) for th, o in res.items()}
    rep = {"h1_max_gap_s": gaps, "vw_lower_from_UP": vw_lo, "trials": {}, "run": {}}
    base0 = res[0.0]
    for sc in ("OBS", "VM", "VW"):
        # run level: theta common to all trials only under VW; for OBS/VM use per-trial bands -> report per-trial sets,
        # and the run-level "at least one D60 failure for every admissible theta vector" via per-trial possibility sets
        per = {}
        for i, b in bands.items():
            lo, hi = b[sc]; ths = [th for th in GRID if lo <= th <= hi] + [round(hi, 3)]
            for th in ths:
                if th not in res: res[th] = O.run(raw, th)
            keys = [trial_key(res[th], i) for th in ths]
            ref = trial_key(base0, i)
            per[i] = {"band": [round(lo, 3), round(hi, 3)], "reported": {k: v for k, v in ref.items() if k != "cells"},
                      "possible_D60": sorted({x["D60"] for x in keys}), "possible_le2": sorted({x["le2"] for x in keys}),
                      "possible_worst": sorted({x["worst"] for x in keys}), "possible_within": sorted({x["within"] for x in keys}),
                      "possible_outage_healthy": sorted({x["outage_healthy"] for x in keys}), "possible_relapse": sorted({x["relapse"] for x in keys}),
                      "cells_uncertain": len({x["cells"] for x in keys}) > 1}
        rep["trials"][sc] = per
        if sc == "VW":   # common theta across the run
            lo, hi = vw_lo, min(b["VW"][1] for b in bands.values())
            ths = [th for th in GRID if lo <= th <= hi]
            rep["run"]["VW_common_theta_band"] = [round(lo, 3), round(hi, 3)]
            rep["run"]["VW_possible_D60_fail_sets"] = sorted({tuple(agg[th]["L1_fail"]) for th in ths})
            rep["run"]["VW_possible_worst"] = sorted({agg[th]["L1_worst"] for th in ths})
            rep["run"]["VW_possible_readings_AB"] = sorted({tuple(agg[th]["readings_AB"]) for th in ths})
    rep["lifecycle_nonempty"] = {sc: all(b[f"lifecycle_{sc}_nonempty"] for b in bands.values()) for sc in ("VM", "VW")}
    out[run] = rep
    print(f"done {run}", flush=True)
json.dump(out, open("@SCRATCHPAD@/audit_recheck_v5.json", "x"), indent=1)
