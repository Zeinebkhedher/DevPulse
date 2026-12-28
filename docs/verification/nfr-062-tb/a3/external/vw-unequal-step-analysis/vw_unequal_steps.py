"""VW results of base/bounded restart 5, and the VW band after F1, when host and VM clock steps differ (offline, read-only, standard library).

Reuses, unchanged and hash-checked, the committed evaluator of a3_impact.py (class Fast) and, through it, M1's Run class, which execs the frozen rules.
Model. a = VM step at F1 (V - M changes by a); b = h(t_T) - h(t_S), the total host change between the recorded S and T of restart 5 (step and drift
together). theta = V - H at t_T. In the frame of t_T a sample stamped before F1 is moved by +a and S by +b. c = a - b is the change of V - H (B0: c = 0).
a = b is A3's "H+V" reading and b = 0 its "V-only" reading. All integer ms, rounded outward. A result is
(D60 at limit 1, D60 at limit 2, worst, alignments within limit, outage-healthy, relapses), recovery ms, witness.
Usage: python3 -I -B vw_unequal_steps.py --repo ~/Desktop/devpulse --out NEW.json"""
import argparse, hashlib, json, math, multiprocessing, os, random, sys
from decimal import Decimal as D
ap = argparse.ArgumentParser(); ap.add_argument("--repo", required=True); ap.add_argument("--out", required=True); a_ = ap.parse_args()
RP = os.path.expanduser(a_.repo).rstrip("/") + "/"; T_ = RP + "docs/verification/nfr-062-tb/"; A3 = T_ + "a3/"; EV = RP + "docs/requirements/evidence/nfr-062-ac14-restart"
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
PIN = {A3 + "SHA256SUMS": "03b439a3148a079fb54aac3de0112f95ebdc72c0a7e1481640f8bb8e8fecbf30", T_ + "PROTOCOL_TB_rev5_5_PROPOSED.md": "a7d4716a563d938ec8be2645fffeba0d14e254a22f10788d86a4a21362009641"}
for p, h in PIN.items():
    if sha(p) != h: sys.exit("HASH MISMATCH " + os.path.basename(p))
sums = {l[66:]: l[:64] for l in open(A3 + "SHA256SUMS").read().splitlines()}
for q in ("scripts/a3_impact.py", "results/a3_impact.json", "results/a3_clock_events.json"):
    if sha(A3 + q) != sums[q]: sys.exit("HASH MISMATCH " + q)
ARGV = sys.argv; sys.argv = ["lib", "--evidence", EV, "--m1", T_ + "m1", "--events", A3 + "results/a3_clock_events.json", "--out", os.devnull]
G = {"__name__": "a3lib"}; exec(compile(open(A3 + "scripts/a3_impact.py").read(), "a3_impact.py", "exec"), G)      # verifies evidence and M1 inputs itself; defines functions only
sys.argv = ARGV      # worker processes re-read these arguments
Fast, m1set, ranges, ceil_ms = G["Fast"], G["m1set"], G["ranges"], G["ceil_ms"]
A_OBS = range(-68, -45)      # A3's sweep of the observed VM step: -58 and -56 ms, +/- 10 ms
B_MAX = 1000; SLACK = 2      # ms: host change searched; allowance for the 0.5 ms rounding of S and T
def frame(f, a): gi = f.ev[0][0]; y = [x + a if k <= gi else x for k, x in enumerate(f.X)]; assert all(p < q for p, q in zip(y, y[1:])); return y
def evaluate(f, th, a, b): S, T = f.tr[4]; y = frame(f, a); return f.result(5, f.tpart(5, th, y, f.nxt(5)), f.spart(5, th, y, S + b))
def ivals(v):                # integer list -> closed runs
    r = []
    for x in sorted(v):
        if r and x == r[-1][1] + 1: r[-1][1] = x
        else: r.append([x, x])
    return r
def show(s): return sorted([list(r[0]), r[1], r[2]] for r in s)
def job(n):
    f = Fast(n); R = f.R; o = {}; S, T = f.tr[4]; gi = f.ev[0][0]; ms = lambda d: float(d * 1000)
    # 1. exact reconstruction
    base = {}
    for i in range(1, 13):
        lo, hi = ranges(f, i)["VW"]; d = [f.full(i, p) for p in range(lo, hi + 1)]; base[i] = {"equals_M1": {x[0] for x in d} == m1set(n, i, "VW", False), "results": show(set(d))}
    U = [(ms(v), k, i + 1) for k, L in (("A1", R.A1), ("A2", R.A2)) for i, v in enumerate(L)]
    o["reconstruction"] = {"band_ms": [ms(R.L), ms(R.U)], "upper_endpoint_from": min(U)[1:], "restarts_equal_to_M1": sum(v["equals_M1"] for v in base.values()), "restarts": base}
    o["F1"] = {"scrape_gap": [f.X[gi], f.X[gi + 1]], "S5": S, "T5": T, "S5_before_and_T5_after": S < f.X[gi] and T > f.X[gi + 1]}
    # 2. evaluator check for unequal steps against the archived evaluator, and against A3's two readings
    rnd = random.Random("unequal" + n); bad = 0; keep = R.S0
    for _ in range(60):
        th, a, b = rnd.randint(-400, 260), rnd.randint(-1000, 1000), rnd.randint(-1000, 1000); mv = dict(zip(f.X, frame(f, a)))
        R.S0 = {h: [(D(mv[int(x * 1000)]) / 1000, v) for x, v in keep[h]] for h in keep}; bad += evaluate(f, th, a, b)[0] != R._classify(5, D(th) / 1000, D(b) / 1000, None)
    R.S0 = keep
    for _ in range(60):
        th, a = rnd.randint(-250, 150), rnd.choice(A_OBS); bad += evaluate(f, th, a, a) != f.full(5, th, {gi: a}, "H+V"); bad += evaluate(f, th, a, 0) != f.full(5, th, {gi: a}, "V-only")
    o["evaluator_check"] = {"comparisons": 180, "mismatches": bad}; assert bad == 0
    # 3. bounds on V - H before (restarts 1-4 and stop 5) and after F1 (restart request 5 to restart 11); F2 follows T11. Needs V - H constant within each part
    a0 = min(A_OBS); lowS = {"pre": [ms(R.A3[i]) for i in range(4)], "post": [ms(R.A3[4]) + a0] + [ms(R.A3[i]) for i in range(5, 11)]}
    up = {"pre": [ms(R.A1[i]) for i in range(5)] + [ms(R.A2[i]) for i in range(4)], "post": [ms(R.A2[i]) for i in range(4, 11)] + [ms(R.A1[i]) for i in range(5, 11)]}
    o["bounds"] = {"L_ms": ms(R.L), "pre_upper": min(up["pre"]), "post_upper": min(up["post"]), "pre_lower_sleep": max(lowS["pre"]), "post_lower_sleep": max(lowS["post"])}
    # 4. restart 5: every theta, every observed-size VM step, every host change within +/- B_MAX
    lo = min(ranges(f, 5)["VW superset"][0], ceil_ms(R.A3[4]) + a0) - SLACK; hi = ceil_ms(R.A2[4]) + SLACK; tp, oh, ys = {}, {}, {a: frame(f, a) for a in [0, *A_OBS]}
    def sp(a, u, b):         # the outage count depends on theta + b and on how many whole steps fit before T
        k = (a, u, (T - S - b - 27000) // 1000)
        if k not in oh: oh[k] = f.spart(5, u - b, ys[a], S + b)
        return oh[k]
    for a in ys:
        for th in range(lo, hi + 1): tp[a, th] = f.tpart(5, th, ys[a], f.nxt(5))
    VWB = (ceil_ms(R.L) - SLACK, ceil_ms(R.U) + SLACK); badb = {"VW band": set(), "all": set()}; wide = {"VW band": set(), "all": set()}
    steps = {b: (T - S - b - 27000) // 1000 for b in range(-B_MAX, B_MAX + 1)}
    for a in A_OBS:
        for fl in set(steps.values()):
            bs = [b for b in steps if steps[b] == fl]; hot = [u for u in range(lo + bs[0], hi + bs[-1] + 1) if sp(a, u, bs[0])]      # theta + b values with a healthy outage step
            for k, (p, q) in (("VW band", VWB), ("all", (lo, hi))): badb[k] |= {b for b in bs if any(p <= u - b <= q for u in hot)}
    for _ in range(300):     # the shortcut above against direct evaluation
        a, b, th = rnd.choice(A_OBS), rnd.randint(-B_MAX, B_MAX), rnd.randint(lo, hi); assert f.result(5, tp[a, th], sp(a, th + b, b)) == evaluate(f, th, a, b)
    far = {}                 # positive control: the first host change, however unrealistic, that does make an outage step healthy (VM step -58 ms, VW band)
    for sg in (-1, 1):
        far["negative" if sg < 0 else "positive"] = next((sg * m for m in range(B_MAX, 30001) if any(sp(-58, th + sg * m, sg * m) for th in range(VWB[0], VWB[1] + 1))), None)
    o["first_host_change_that_changes_the_verdict_ms"] = far
    for (a, th), t in tp.items():
        if a == 0: continue
        r = f.result(5, t, 0); wide["all"].add(r); (VWB[0] <= th <= VWB[1]) and wide["VW band"].add(r)
    o["restart5"] = {"theta_ms": {"VW band": VWB, "all": [lo, hi]}, "VM_step_ms": [min(A_OBS), max(A_OBS)], "host_change_searched_ms": [-B_MAX, B_MAX], "combinations": len(A_OBS) * (hi - lo + 1) * (2 * B_MAX + 1),
        "results_if_no_outage_step_is_healthy": {k: show(v) for k, v in wide.items()}, "host_changes_with_a_healthy_outage_step": {k: ivals(v) for k, v in badb.items()}}
    sc = {"S0 no step (published VW)": [(0, 0)], "S1 equal steps (A3 H+V)": [(a, a) for a in A_OBS], "S2 VM step only (A3 V-only)": [(a, 0) for a in A_OBS],
          "S3 host -38 +/- 30": [(a, b) for a in A_OBS for b in range(-68, -7)], "S4 host -55 +/- 22": [(a, b) for a in A_OBS for b in range(-77, -32)], "S5 host -84 to -137": [(a, b) for a in A_OBS for b in range(-137, -83)], "S6 host -110 (whole net change)": [(a, b) for a in A_OBS for b in (-111, -110)]}
    # each scenario: the V - H range before and after F1 that the VW bounds give for its values of c, and the results of all restarts on it
    lowL, upre, upost = ceil_ms(R.L) - SLACK, math.ceil(min(up["pre"])) + SLACK, math.ceil(min(up["post"])) + SLACK; o["scenarios"] = {}; memo = {}
    bnd = o["bounds"]; sleep = [bnd["post_lower_sleep"] - bnd["pre_upper"], bnd["post_upper"] - max(bnd["L_ms"], bnd["pre_lower_sleep"])]; ALLB = [(a, b) for a in A_OBS for b in range(-330, 190)]
    sc["S7 every c the logs allow, with the sleep assumption"] = [(a, b) for a, b in ALLB if sleep[0] - SLACK <= a - b <= sleep[1] + SLACK]
    pub = {i: {r[0] for r in (tuple(map(lambda z: tuple(z) if isinstance(z, list) else z, q)) for q in base[i]["results"])} for i in base}
    for k, v in sc.items():
        cs = [a - b for a, b in v]; c0, c1 = min(cs), max(cs); one = c0 == c1 == 0; s7 = k.startswith("S7")
        pre = [lowL if not s7 else math.floor(max(bnd["L_ms"], bnd["pre_lower_sleep"])) - SLACK, min(upre, upost - c0)]; post = [lowL + c0 if not s7 else math.floor(bnd["post_lower_sleep"]) - SLACK, min(upost, upre + c1)]; res = {}
        for i in range(1, 13):
            if i == 5: rs = {f.result(5, tp[a, th], sp(a, th + b, b)) for a, b in v for th in range(max(post[0], lo), min(post[1], hi) + 1)}; assert post[0] >= lo
            else:
                rs = set()
                for th in range((pre if i < 5 else post)[0], min((pre if i < 5 else post)[1], ceil_ms(R.A2[i - 1])) + 1):
                    if (i, th) not in memo: memo[i, th] = {f.full(i, th, eps=e) for e in (-1, 0, 1)}      # eps: rounding of S
                    rs |= memo[i, th]
            res[i] = {"verdicts": sorted({r[0][0] for r in rs}), "counts_outside_published_VW": sorted(list(r) for r in {r[0] for r in rs} - pub[i]), "results": show(rs)}
        o["scenarios"][k] = {"c_ms": [c0, c1], "pairs_ab": len(v), "V_minus_H_before_F1_ms": pre, "V_minus_H_after_F1_ms": post, "restart5": res[5]["results"], "restarts_that_pass": [i for i in res if res[i]["verdicts"] == ["PASS"]], "restarts_with_both_verdicts": [i for i in res if len(res[i]["verdicts"]) > 1],
            "restarts_with_new_counts": {i: res[i]["counts_outside_published_VW"] for i in res if res[i]["counts_outside_published_VW"]}, "all_restarts": res}
    # 5. restarts 6-12: published VW result set, and the offsets around the band on which nothing / no verdict changes
    aft = {}
    for i in range(6, 13):
        l, h = ranges(f, i)["VW"]; vm = ranges(f, i)["VM-3"]; A2 = vm[1]; ref = {f.full(i, p) for p in range(l, h + 1)}; v0 = {r[0][0] for r in ref}; e = {"VW_results": show(ref)}
        for name, test in (("same_verdict_ms", lambda r: {r[0][0]} == v0), ("same_counts_ms", lambda r: r[0] in {x[0] for x in ref})):
            p, q = l, h
            while p > -2000 and test(f.full(i, p - 1)): p -= 1
            while q < A2 and test(f.full(i, q + 1)): q += 1
            e[name] = [p, q]; e[name + "_ends_at"] = ["search limit" if p == -2000 else "change", "A2 (causal limit)" if q == A2 else "change"]
        e["own_range_[A3,A2]_ms"] = list(vm); own = {f.full(i, p) for p in range(vm[0] - SLACK, vm[1] + 1)}; e["own_range_results"] = show(own); aft[i] = e
    # 6. restart 11: F2 lies after its restart request, so the host step does not enter; VM step at F2 as observed, +/- 10 ms
    g2, j2 = f.ev[1]; l11, h11 = ranges(f, 11)["VW superset"][0], ranges(f, 11)["VM-3"][1]; w = set(); assert f.nxt(11) - f.tr[10][1] > 75000 + 500
    for j in range(j2 - 10, j2 + 11): w |= {f.full(11, th, {g2: j}, "V-only") for th in range(l11, h11 + 1)}
    o["restart11_with_F2"] = {"theta_ms": [l11, h11], "VM_step_ms": [j2 - 10, j2 + 10], "next_stop_minus_T_ms": f.nxt(11) - f.tr[10][1], "results": show(w)}
    o["after_F1"] = aft; return n, o
if __name__ == "__main__":
    with multiprocessing.get_context("spawn").Pool(2) as pool: out = dict(pool.map(job, ("base", "bounded")))
    B = {n: out[n]["bounds"] for n in out}; mk = lambda x: {"pre": [x["L_ms"], x["pre_upper"]], "pre_with_sleep": [max(x["L_ms"], x["pre_lower_sleep"]), x["pre_upper"]], "post_with_sleep": [x["post_lower_sleep"], x["post_upper"]],
        "c_max_without_sleep_assumption": x["post_upper"] - x["L_ms"], "c_with_sleep": [x["post_lower_sleep"] - x["pre_upper"], x["post_upper"] - max(x["L_ms"], x["pre_lower_sleep"])]}
    J = {k: (max if "lower" in k or k == "L_ms" else min)(v[k] for v in B.values()) for k in B["base"]}      # both stacks ran at the same time on one host and one VM
    out["V_minus_H_bounds"] = {**{n: mk(B[n]) for n in B}, "joint": mk(J)}
    for v in out["V_minus_H_bounds"].values(): v["host_change_b_with_sleep_ms"] = [min(A_OBS) - v["c_with_sleep"][1], max(A_OBS) - v["c_with_sleep"][0]]
    with open(os.path.expanduser(a_.out), "x") as fo: json.dump(out, fo, indent=1); fo.write("\n")
    for n in ("base", "bounded"):
        o = out[n]; print(f"== {n}")
        for k in ("F1", "evaluator_check", "bounds", "restart5", "first_host_change_that_changes_the_verdict_ms", "restart11_with_F2"): print(k, json.dumps(o[k]))
        print("reconstruction", json.dumps({k: v for k, v in o["reconstruction"].items() if k != "restarts"})); print("VW restart 5", json.dumps(o["reconstruction"]["restarts"][5]))
        for k, v in o["scenarios"].items(): print("scenario", k, json.dumps({x: y for x, y in v.items() if x != "all_restarts"}))
        for i, v in o["after_F1"].items(): print("after F1, restart", i, json.dumps(v))
    print("V_minus_H_bounds", json.dumps(out["V_minus_H_bounds"], indent=1))
