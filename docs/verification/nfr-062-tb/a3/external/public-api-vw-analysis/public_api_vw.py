"""Public-API run: the VW band and results when B0 (V - H constant) is not assumed. Offline, read-only, standard library only.

Two evaluators: the committed one (class Fast of a3_impact.py and, through it, M1's Run class, which execs the frozen rules) and an edge-based one
written here, compared with each other and with the frozen rules. All times in integer ms unless stated.
Model. a = step of V - M (VM wall against monotonic) at an event, b = step of h = H - M; V - H changes by c = a - b. theta_i = V - H at restart request i.
E1, E2 follow request 2 and E3 follows request 8, so for those restarts only samples after the event move (by -a). Later restarts see a changed theta only.
D = largest difference of V - H between any two instants of the run (B0 is D = 0); it covers steps, drift and any mixture, without choosing a cause.
Usage: python3 -I -B public_api_vw.py --repo ~/Desktop/devpulse --out NEW.json"""
import argparse, bisect, hashlib, itertools, json, os, random, statistics, sys
from decimal import Decimal as Dec
from fractions import Fraction as Fr
ap = argparse.ArgumentParser(); ap.add_argument("--repo", required=True); ap.add_argument("--out", required=True); a_ = ap.parse_args()
RP = os.path.expanduser(a_.repo).rstrip("/") + "/"; T_ = RP + "docs/verification/nfr-062-tb/"; A3 = T_ + "a3/"; EV = RP + "docs/requirements/evidence/nfr-062-ac14-restart"
for p, h in ((A3 + "scripts/a3_impact.py", "3924fc2e7b7318dc57c59549c1c469335e0eaa361fd6507385f40fb4eb724266"), (A3 + "results/a3_impact.json", "9a03fe87f889fa4f45b30d2e3c89ef4e22c994bc9682ded59d4b9e79482b34cb")):
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != h: sys.exit("HASH MISMATCH " + os.path.basename(p))
sys.argv = ["lib", "--evidence", EV, "--m1", T_ + "m1", "--events", A3 + "results/a3_clock_events.json", "--out", os.devnull]
G = {"__name__": "a3lib"}; exec(compile(open(A3 + "scripts/a3_impact.py").read(), "a3_impact.py", "exec"), G)      # verifies evidence, M1 and event inputs; defines functions only
f = G["Fast"]("pub"); R = f.R; X = f.X; TR = f.tr; ceil_ms = G["ceil_ms"]; ms = lambda d: Fr(d) * 1000; up = lambda q: -(-q.numerator // q.denominator)
A1, A2, A3L = ([ms(v) for v in L] for L in (R.A1, R.A2, R.A3)); L0, U0 = ms(R.L), ms(R.U); OUT = [o * 1000 for o, _, _ in R.trD]; DN = [v - o for v, o in zip(A3L, OUT)]      # DN = c_done - T
GI = [g for g, _ in f.ev]; OBS = [j for _, j in f.ev]; NM = ("E1", "E2", "E3"); PAD = 10; SL = 2       # PAD: spread around each observed step, as in A3; SL: rounding of S and T
out = {"events": {n: {"gap": [X[g], X[g + 1]], "observed_step": j, "tested": [j - PAD, j + PAD], "after_restart_request": max(i for i in range(1, 13) if TR[i - 1][1] < X[g]),
       "before_next_stop": X[g + 1] < TR[max(i for i in range(1, 13) if TR[i - 1][1] < X[g])][0]} for n, g, j in zip(NM, GI, OBS)}}
# ---- edge-based evaluator: step code as a piecewise-constant function of the step's start on the sample clock
def codes(y):
    c = sorted({q for t in y for q in (t + 1, t + 20001, t - 14999)}); return c, [f.code(*(bisect.bisect_left(y, e + o) for o in (-20000, 0, 15000))) for e in c]
def at(C, e): return C[1][bisect.bisect_right(C[0], e) - 1]
def tpart(C, i, th, drop=0):         # drop: number of last steps lost because the loop ends early
    T = TR[i - 1][1]; bad = []; rel = nev = 0; w = False
    for ph in range(15):
        cs = [at(C, T + th + ph * 1000 + k * 15000) for k in range(5) if ph * 1000 + k * 15000 + 15000 <= 75000 - 1000 * drop + (1000 * drop > 0) * 999]
        ok = False; n = 0
        for c in cs:
            if c == "R6": ok = True
            elif ok: rel += 1
            else: n += 1
        bad.append(n); nev += not ok; w |= len(cs) > 1 and cs[0] != "R6" and cs[1] != "R6"
    v = tuple("PASS" if max(bad) <= l and not nev and not rel else "FAIL" for l in (1, 2)); return (*v, max(bad), sum(x <= 1 for x in bad), rel), w
def healthy(C, i, lo, hi, blo, bhi): # can an outage step be healthy for some theta in [lo, hi] and some displacement of S in [blo, bhi]?
    S, T = TR[i - 1]
    for m in range(400):
        fit = T - S - 27000 - 1000 * m; top = min(bhi, fit)
        if top < blo: return False
        e = S + 12000 + 1000 * m; j = bisect.bisect_right(C[0], e + lo + blo) - 1
        while j < len(C[0]) and C[0][j] <= e + hi + top:
            if C[1][j] == "R6": return True
            j += 1
    return False
def frame(i, a):                     # a = steps at E1, E2, E3; stamps in the clock frame of request i
    T = TR[i - 1][1]; return [x + sum(s for g, s in zip(GI, a) if x <= X[g] and T > X[g]) - sum(s for g, s in zip(GI, a) if x > X[g] and T < X[g]) for x in X]
def grid(i):                         # every deviation from an exact 10 s scrape grid read as a change of V - M: steps, drift and jitter together
    T = TR[i - 1][1]; k0 = bisect.bisect(X, T); r = round(statistics.median(x - 10000 * k for k, x in enumerate(X[k0 - 5:k0 + 5], k0 - 5))); return [r + 10000 * k for k in range(len(X))]
CB = {}
def cd(i, key):
    if (i, key) not in CB: CB[i, key] = codes(grid(i) if key == "grid" else frame(i, key))
    return CB[i, key]
TP = {}
def tp(i, key, th, drop=0):
    k = (i, key, th, drop)
    if k not in TP: TP[k] = tpart(cd(i, key), i, th, drop)
    return TP[k]
Z = (0, 0, 0)
# ---- 1. baseline
base = {}; lo, hi = up(L0), up(U0)
for i in range(1, 13):
    vs = {f.full(i, t)[0] for t in range(lo, hi + 1)}; mine = {(*r[:4], 0, r[4]) for t in range(lo, hi + 1) for r in [tp(i, Z, t)[0]]}; assert not healthy(cd(i, Z), i, lo, hi, 0, 0)
    p = json.load(open(A3 + "results/a3_impact.json"))["baseline"][f"pub:{i}:VW"]
    base[i] = {"equals_M1": vs == G["m1set"]("pub", i, "VW", False), "second_evaluator_equal": mine == vs, "equals_published_A3": [sorted({v[k] for v in vs}) for k in (0, 2, 3, 4, 5)] == [p[k] for k in ("D60", "worst", "within", "outage_healthy", "relapse")],
               "D60": sorted({v[0] for v in vs}), "worst": sorted({v[2] for v in vs}), "within": sorted({v[3] for v in vs}), "witness_everywhere": all(f.full(i, t)[2] for t in range(lo, hi + 1))}
src = min([(v, "A1", i + 1) for i, v in enumerate(A1)] + [(v, "A2", i + 1) for i, v in enumerate(A2)])
out["baseline"] = {"band_ms": [float(L0), float(U0)], "upper_endpoint_from": src[1:], "restarts": base, "all_equal": all(v["equals_M1"] and v["second_evaluator_equal"] and v["equals_published_A3"] for v in base.values())}
if not out["baseline"]["all_equal"] or (float(L0), float(U0)) != (-1009.0, 102.0): sys.exit("BASELINE NOT REPRODUCED")
REF = {i: {tp(i, Z, t)[0] for t in range(lo, hi + 1)} for i in range(1, 13)}
# ---- 2. evaluator checks: frozen rules verbatim (with steps and moved S), and A3's V-only reading
rnd = random.Random("public"); bad = n = 0; keep = R.S0
for i in [2, 8, 11] * 14 + list(range(1, 13)) * 3:
    a = tuple(rnd.randint(j - 60, j + 60) for j in OBS); th, b = rnd.randint(-2000, 260), rnd.randint(-900, 900); mv = dict(zip(X, frame(i, a))); C = codes(frame(i, a))
    R.S0 = {h: [(Dec(mv[int(x * 1000)]) / 1000, v) for x, v in keep[h]] for h in keep}; z = R._classify(i, Dec(th) / 1000, Dec(b) / 1000, None); t = tpart(C, i, th)[0]; n += 1
    bad += (z[2], z[3], z[5]) != t[2:] or (z[4] > 0) != healthy(C, i, th, th, b, b) or (z[4] == 0 and z[:2] != t[:2])
R.S0 = keep
for i in (2, 8):
    for _ in range(60): a = tuple(j + rnd.randint(-PAD, PAD) for j in OBS); th = rnd.randint(-1100, 180); z = f.full(i, th, dict(zip(GI, a)), "V-only")[0]; n += 1; bad += (*z[:4], z[5]) != tp(i, a, th)[0] or z[4] != 0
out["evaluator_check"] = {"comparisons": n, "mismatches": bad}; assert bad == 0
# ---- 3. scenarios. d = change of V - H since the start at each instant S1, T1, ..., as [min, max]
def instants(d): return [(d(TR[i - 1][0]), A1[i - 1]) for i in range(1, 13)] + [(d(TR[i - 1][1]), A2[i - 1]) for i in range(1, 13)]
def steps(c): return lambda t: (sum(c[k][0] for k in range(3) if t > X[GI[k]]), sum(c[k][1] for k in range(3) if t > X[GI[k]]))
def diff(u, v): return u[1] - v[0] if u != v else 0           # largest d_i - d_j
def bands(d): J = instants(d); return {i: [L0 + d(TR[i - 1][1])[0], min([A2[i - 1]] + [Uj + diff(d(TR[i - 1][1]), dj) for dj, Uj in J])] for i in range(1, 13)}
med = lambda t: statistics.median(x - X[0] - 10000 * k for k, x in list(enumerate(X))[max(0, bisect.bisect(X, t) - 5):bisect.bisect(X, t) + 5]); p0 = med(X[0]); raw = [x - X[0] - 10000 * k for k, x in enumerate(X)]
out["phase"] = {"raw_min_max": [min(raw), max(raw)], "at_T": {i: med(TR[i - 1][1]) - p0 for i in range(1, 13)}}
def phase(m): return lambda t: (Fr(med(t) - p0) - m, Fr(med(t) - p0) + m)
z0 = (0, 0); rg = lambda k: (OBS[k] - PAD, OBS[k] + PAD); SC = {}
def add(name, c, keys, status, d=None): SC[name] = (d or steps(c), keys, status, c)
alla = lambda ks: [tuple(v) for v in itertools.product(*[([OBS[k] - PAD, OBS[k], OBS[k] + PAD] if k in ks else [0]) for k in range(3)])]
add("P0 published: no correction, B0", (z0,) * 3, [Z], "reference; also covers a jump of the VM monotonic clock")
add("P1 host step equals VM step at each event, B0", (z0,) * 3, alla((0, 1, 2)), "hypothetical; weakened by the small net host change")
for k in range(3): add(f"P{k + 2} VM step only, at {NM[k]} only", tuple(rg(j) if j == k else z0 for j in range(3)), alla((k,)), "hypothetical isolation of one event")
add("P5 VM step only, at E1, E2 and E3", tuple(rg(k) for k in range(3)), alla((0, 1, 2)), "consistent with the evidence, not established")
add("P6 V - H follows the measured scrape phase, steps and drift", None, ["grid", *alla((0, 1, 2))], "consistent with the evidence, not established", phase(9))
for K in (50, 100): add(f"P7 as P5, plus an unknown host change of up to {K} ms at each event", tuple((rg(k)[0] - K, rg(k)[1] + K) for k in range(3)), alla((0, 1, 2)), "purely hypothetical")
GRP = {"before E1 (restarts 1-2)": (1, 2), "between E2 and E3 (restarts 3-8)": range(3, 9), "after E3 (restarts 9-12)": range(9, 13)}; out["scenarios"] = {}
for name, (d, keys, status, c) in SC.items():
    B = bands(d); e = {"status": status, "c_ms": c, "V_minus_H_at_request_ms": {g: [float(min(B[i][0] for i in r)), float(max(min(B[i][1], A2[i - 1]) for i in r))] for g, r in GRP.items()}, "restarts": {}}
    if c is not None and any(x != z0 for x in c):    # exact band at the observed step sizes, group by group
        o = steps(tuple((OBS[k],) * 2 if x != z0 else z0 for k, x in enumerate(c))); JO = instants(o)
        e["band_at_observed_steps_ms"] = {g: [float(L0 + o(TR[r[0] - 1][1])[0]), float(min(Uj + o(TR[r[0] - 1][1])[0] - dj[0] for dj, Uj in JO))] for g, r in GRP.items()} if not name.startswith("P7") else None
    for i in range(1, 13):
        l, h = up(B[i][0]) - SL, min(up(B[i][1]) + SL, up(A2[i - 1]) + 1)
        assert not any(healthy(cd(i, k), i, l, h, -5, 5) for k in keys)      # no healthy outage step; no event lies in any outage, so S moves only with the slow drift
        rs = {tp(i, k, t)[0] for k in keys for t in range(l, h + 1)}
        e["restarts"][i] = {"range_ms": [l, h], "D60": sorted({r[0] for r in rs}), "worst": sorted({r[2] for r in rs}), "within": sorted({r[3] for r in rs}), "relapse": sorted({r[4] for r in rs}), "new_counts": sorted(list(r) for r in rs - REF[i])}
    e["pass"] = [i for i in range(1, 13) if e["restarts"][i]["D60"] == ["PASS"]]; e["fail"] = [i for i in range(1, 13) if e["restarts"][i]["D60"] == ["FAIL"]]; e["both"] = [i for i in range(1, 13) if len(e["restarts"][i]["D60"]) > 1]
    e["restarts_with_new_counts"] = {i: v["new_counts"] for i, v in e["restarts"].items() if v["new_counts"]}; out["scenarios"][name] = e
# ---- 4. no B0, no choice of cause: smallest D at which anything changes. theta_i in [L - D, min(A2_i, U + D)], S moved by up to D (+5 ms), next stop by up to D
DM = 2000; KEYS = {i: ([Z, "grid"] + ([k for k in itertools.product((0, 6, 16, 26), (0, 10, 20), (0,)) if any(k)] if i == 2 else [(0, 0, s) for s in (3, 13, 23)] if i == 8 else [])) for i in range(1, 13)}
def scan(i, low, high):              # low(D), high(D): range of theta
    first = {}; T = TR[i - 1][1]; margin = (TR[i][0] if i < 12 else f.END) - T - 75000; a2 = up(A2[i - 1]) + 1; seen = {}
    def note(kind, D, why):
        if kind not in first or D < first[kind][0]: first[kind] = [D, why]
    for D in range(DM + 1):
        l, h = low(D), min(high(D), a2); drops = [0] + [j for j in range(1, 4) if D + 5 > margin + 1000 * (j - 1)]
        for dr in drops:
            pl, ph_ = seen.get(dr, (h + 1, h)); new = list(range(l, min(pl, h + 1))) + list(range(max(ph_ + 1, l), h + 1)); seen[dr] = (l, h)
            for t in new:
                for k in KEYS[i]:
                    r = tp(i, k, t, dr)[0]; why = f"offset {t} ms" + (", loop end moved" if dr else "")
                    if r[0] != sorted(REF[i])[0][0]: note("verdict", D, why)
                    if r not in REF[i]: note("count", D, why)
        if "verdict" in first and "count" in first: break
    g = lambda D: any(healthy(cd(i, k), i, low(D), min(high(D), a2), -D - 5, D + 5) for k in KEYS[i])
    if g(DM):
        p, q = 0, DM
        while p < q: m = (p + q) // 2; p, q = (p, m) if g(m) else (m + 1, q)
        note("count", p, "healthy outage step")
        if sorted(REF[i])[0][0] == "PASS": note("verdict", p, "healthy outage step")
    return first
out["free_V_minus_H"] = {"D_searched_ms": DM, "loop_end_margin_ms": {i: (TR[i][0] if i < 12 else f.END) - TR[i - 1][1] - 75000 for i in range(1, 13)}, "no_extra_assumption": {i: scan(i, lambda D: up(L0) - SL - D, lambda D: up(U0) + SL + D) for i in range(1, 13)}}
out["free_V_minus_H"]["with_sleep_assumption"] = {i: scan(i, lambda D, i=i: max(up(L0) - SL - D, up(A3L[i - 1]) - SL), lambda D: up(U0) + SL + D) for i in range(1, 13)}
# ---- 5. bounds that need no constancy of V - H at all
own = {i: {"A2_upper": float(A2[i - 1]), "lower_if_V_never_ran_backward": float(DN[i - 1]), "lower_with_sleep_assumption": float(A3L[i - 1])} for i in range(1, 13)}; first_fail = {}
for i in range(1, 13):
    if i == 11: continue
    t = up(A2[i - 1]); stop = up(DN[i - 1])
    while t >= stop and tpart(cd(i, Z), i, t)[0][0] == "PASS": t -= 1
    first_fail[i] = t if t >= stop else None
C = [cd(11, Z), cd(11, "grid")]; T = TR[10][1]; l, h = up(DN[10]) - SL, up(A2[10]) + 1
wit = all(at(c, T + t) != "R6" and at(c, T + 15000 + t) != "R6" for c in C for t in range(l, h + 1))
rng = {tp(11, k, t)[0] for k in (Z, "grid") for t in range(up(A3L[10]) - SL, h + 1)}
out["own_bounds"] = {"restarts": own, "highest_offset_at_which_a_passing_restart_fails_ms": first_fail,
    "restart11": {"offsets_tested_ms": [l, h], "both_first_steps_of_alignment_0_unhealthy_at_every_offset": wit, "D60": "FAIL" if wit else "not uniform", "with_sleep_range_within": sorted({r[3] for r in rng}), "last_event_before_T11_s": (T - X[GI[2] + 1]) / 1000}}
# ---- 6. the frozen rules, verbatim, at the offsets where a result changes, and along restart 11's whole range
chk = lambda i, t: R._classify(i, Dec(t) / 1000, Dec(0), None); out["frozen_rule_checks"] = {f"restart {i} at {t} ms": list(chk(i, t)) for i, t in ((5, -1169), (5, -1170), (3, -2887), (3, -2888))}
for lab, key in (("scrapes as recorded", Z), ("scrapes on an exact 10 s grid", "grid")):      # where restart 11's count first leaves the published 12-13
    t = next(t for t in range(hi, up(A2[10]) + 1) if tp(11, key, t)[0][3] == 14); y = grid(11) if key == "grid" else X; mv = dict(zip(X, y)); keep = R.S0
    R.S0 = {h_: [(Dec(mv[int(x * 1000)]) / 1000, v) for x, v in keep[h_]] for h_ in keep}; q = [R._classify(11, Dec(v) / 1000, Dec(0), None) for v in (t - 1, t)]; R.S0 = keep
    assert q[0][3] == 13 and q[1][3] == 14; out["frozen_rule_checks"][f"restart 11, {lab}: 13 at {t - 1} ms, 14 at {t} ms"] = [list(v) for v in q]
pts = [l, h, *(rnd.randint(l, h) for _ in range(150))]; out["frozen_rule_checks"]["restart 11, offsets checked / failing"] = [len(pts), sum(chk(11, t)[0] == "FAIL" for t in pts)]
t_ = json.load(open(A3 + "results/a3_impact.json"))["tolerance_ms"]; out["A3_tolerance_ms_for_comparison"] = {i: t_[f"pub:{i}:VW widened (M1 4.3)"]["eta_ms"] for i in range(1, 13)}
out["largest_difference_between_requests_with_sleep_assumption_ms"] = float(max(A2) - min(A3L))
with open(os.path.expanduser(a_.out), "x") as fo: json.dump(out, fo, indent=1, default=float); fo.write("\n")
for k in ("events", "baseline", "evaluator_check", "phase"): print(k, json.dumps(out[k], default=float))
for k, v in out["scenarios"].items(): print("scenario", k, json.dumps({x: y for x, y in v.items() if x != "restarts"}, default=float), "| restart 11", json.dumps(v["restarts"][11]))
for k in ("no_extra_assumption", "with_sleep_assumption"):
    for i, v in out["free_V_minus_H"][k].items(): print("free V-H,", k, "restart", i, json.dumps(v))
print("loop end margins", json.dumps(out["free_V_minus_H"]["loop_end_margin_ms"])); print("own bounds", json.dumps(out["own_bounds"]))
for k in ("frozen_rule_checks", "A3_tolerance_ms_for_comparison", "largest_difference_between_requests_with_sleep_assumption_ms"): print(k, json.dumps(out[k]))
