"""A3 step 2: can the observed clock shifts change a reported A1, A2 or VW result? (offline, standard library, read-only)

Evaluator. An integer-millisecond re-implementation of the frozen rules (ac14_eval.py ev(); ac14_eval2.py loop, limit 1 and 2; the
T-anchored witness W of v8b (d)). Every stamp, S and T is an integer number of ms (asserted), so a result is constant on each offset cell
(k-1, k] ms and offsets are evaluated at integer k. It is compared with the ARCHIVED evaluator (class Run of m1_a1_a2_dec.py, which execs
the frozen files), without shifts and with shifted samples, before any result is used.

Shift model. An event is a step J of the VM stamps against real elapsed time, between two consecutive scrapes. Each sample is moved into the
clock frame that holds at t_T: samples after the event (T before it) get x - J, samples before it (T after it) get x + J. Two readings:
  V-only : only the VM clock stepped (h constant, so H-C holds; B0 fails). S and nxt need no correction.
  H+V    : the host wall clock stepped too (B0 holds; H-C fails). S and nxt, read on the other side of the event, are moved as well.
A result evaluated this way is what real elapsed time gives; the reported result ignores the event. J is swept over the observed value
+/- PAD ms (scrape jitter is at most 8 ms). This is a sensitivity analysis under a model; it does not decide which reading is true.

Parts: (1) cross-check; (2) baseline value sets against M1's published sets; (3) observed events; (4) amplitude sweep of each event, +/-1000 ms;
(5) tolerance: the largest eta (ms) such that ANY displacement field d(t), |d| <= eta relative to t_T, leaves the D60 verdict unchanged.
When an anchor (S, T or nxt) falls inside an event gap at some offset, the step can lie on either side of it; both sides are evaluated.
(5) is conservative (each step may use any admissible combination of edge-crossing samples; S-anchored windows use 2 eta);
it is also tested with random displacement fields at the reported eta.
Usage: python3 -I -B a3_impact.py --evidence DIR --dec M1/scripts/m1_a1_a2_dec.py --m1 M1/results/a1a2/m1_a1_a2_dec.json.gz --events a3_clock_events.json --out NEW.json [--jobs 8]"""
import argparse, bisect, gzip, itertools, json, multiprocessing, random, time
from decimal import Decimal as D
ap = argparse.ArgumentParser()
for k in ("--evidence", "--dec", "--m1", "--events", "--out"): ap.add_argument(k, required=True)
ap.add_argument("--jobs", type=int, default=8); a = ap.parse_args(); PAD = 10; WIDE = 100
src = open(a.dec).read(); g = {"__name__": "m1dec"}
exec("import argparse, contextlib, datetime as dt, io, json, os, re, sys, time\nfrom decimal import Decimal as D\nMS, HALF = D('0.001'), D('0.0005')\n", g)
g["EV"] = a.evidence.rstrip("/") + "/"; exec(src[src.index("RUNS = {"):src.index("def analyse(")], g); Run = g["Run"]
M1 = json.loads(gzip.open(a.m1).read())["A1"]; EVJ = json.load(open(a.events))["runs"]
def im(x):
    v = D(x) * 1000; assert v == int(v), x; return int(v)
def ceil_ms(x): return int((D(x) * 1000).to_integral_value(rounding="ROUND_CEILING"))
class Fast:
    def __init__(self, n):
        self.R = R = Run(n, True); self.n = n; self.X = [im(x) for x, _ in R.S0["H1"]]; self.v1 = [v for _, v in R.S0["H1"]]
        self.val = {}
        for h in ("H2", "H3", "H4"):
            m = {im(x): v for x, v in R.S0[h]}; assert set(m) <= set(self.X); self.val[h] = [m.get(x) for x in self.X]
        self.tr = [(im(S), im(T)) for _, S, T in R.trD]; self.END = R.END * 1000; self.codes = {}
        self.ev = [(e["gap_index"], e["gap_shift_ms"]) for e in EVJ[n]["events"]]
    def code(self, p, q, r):    # b = samples p..q-1 ([s-20, s)); st = samples q..r-1 ([s, s+15))
        key = (p, q, r)
        if key in self.codes: return self.codes[key]
        self.codes[key] = c = self._code(p, q, r); return c
    def _code(self, p, q, r):
        if q >= r or any(v == 0 for v in self.v1[q:r]): return "R2"
        for h, rule in (("H2", "R3"), ("H3", "R4"), ("H4", "R5")):
            b = [v for v in self.val[h][p:q] if v is not None]; s = [v for v in self.val[h][q:r] if v is not None]
            if not b or not s: return rule
            inc, prev = 0, b[-1]
            for v in s: inc += v - prev if v >= prev else v; prev = v
            if (inc == 0) if h == "H2" else (inc > 0): return rule
        return "R6"
    def frame(self, tv, J, amb=None):     # tv = VM stamp of t_T (ms); J = {gap index: shift}; returns stamps in the clock frame of t_T
        y = list(self.X)
        for gi, j in J.items():
            if j == 0: continue
            sd = self.side(tv, gi) or amb
            if sd == -1:
                for k in range(gi + 1, len(y)): y[k] -= j
            elif sd == 1:
                for k in range(gi + 1): y[k] += j
            else: raise ValueError("anchor inside an event gap")
        assert all(p < q for p, q in zip(y, y[1:])); return y
    def side(self, tv, gi): return -1 if tv <= self.X[gi] else 1 if tv >= self.X[gi + 1] else 0
    def tpart(self, i, phi, y, nxt):
        S, T = self.tr[i - 1]; lim = min(nxt, T + 75000); bads, rel, never, rec, wit = [], 0, 0, 0, []
        for ph in range(15):
            s, bad, ok, cs = T + ph * 1000, 0, False, []
            while s + 15000 <= lim:
                e = s + phi; c = self.code(bisect.bisect_left(y, e - 20000), bisect.bisect_left(y, e), bisect.bisect_left(y, e + 15000)); cs.append(c)
                if c == "R6":
                    if not ok: rec = max(rec, s + 15000 - T)
                    ok = True
                elif ok: rel += 1
                else: bad += 1
                s += 15000
            never += not ok; bads.append(bad)
            if len(cs) > 1 and cs[0] != "R6" and cs[1] != "R6": wit.append(ph)
        return bads, rel, never, (rec if not never else -1), tuple(wit)
    def spart(self, i, phi, y, S):
        T = self.tr[i - 1][1]; oh = 0
        for ph in range(15):
            for k in range(20):
                s = S + 12000 + ph * 1000 + k * 15000
                if s + 15000 > T: break
                e = s + phi; oh += self.code(bisect.bisect_left(y, e - 20000), bisect.bisect_left(y, e), bisect.bisect_left(y, e + 15000)) == "R6"
        return oh
    def result(self, i, tp, oh):
        b, rel, never, rec, w = tp; v = lambda lim: "PASS" if sum(x <= lim for x in b) == 15 and never == 0 and rel == 0 and oh == 0 else "FAIL"
        return (v(1), v(2), max(b), sum(x <= 1 for x in b), oh, rel), rec, bool(w)
    def nxt(self, i, c60=False): return self.tr[i][0] if i < 12 else (self.tr[11][1] + 75000 if c60 else self.END)
    def anchors(self, i, phi, J, reading, c60=False, amb=None):
        S, T = self.tr[i - 1]; nx = self.nxt(i, c60)
        if reading == "H+V":
            S0, n0 = S, nx
            for gi, j in J.items():
                st, ss, sn = (self.side(v + phi, gi) or amb for v in (T, S0, n0))
                if None in (st, ss, sn): raise ValueError("anchor inside an event gap")
                S += j * (st > 0 and ss < 0); nx -= j * (st < 0 and sn > 0)
        return S, nx
    def full(self, i, phi, J=None, reading="V-only", eps=0, c60=False, amb=None):
        J = J or {}; y = self.frame(self.tr[i - 1][1] + phi, J, amb); S, nx = self.anchors(i, phi, J, reading, c60, amb)
        return self.result(i, self.tpart(i, phi, y, nx), self.spart(i, phi, y, S + eps))
NAMES = ("pub", "base", "bounded"); _F = {}
def fast(n):
    if n not in _F: _F[n] = Fast(n)
    return _F[n]
def ends(i): return (False, True) if i == 12 else (False,)
def tag(c60): return " | END := T12 + 75" if c60 else ""
def ranges(f, i):
    R = f.R; A2 = R.A2[i - 1]; L, U = R.L, R.U
    return {"VW": (ceil_ms(L), ceil_ms(U)), "VW widened (M1 4.3)": (ceil_ms(L) - 1, min(ceil_ms(U) + 2, ceil_ms(A2))),
            "VW superset": (ceil_ms(L) - WIDE, min(ceil_ms(U) + WIDE, ceil_ms(A2))), "VM-3": (ceil_ms(R.A3[i - 1]), ceil_ms(A2))}
def reach(f, i, phi):          # event gaps that touch the restart's evaluated real interval [S - 8, T + 75] at offset phi
    S, T = f.tr[i - 1]; return [(gi, j) for gi, j in f.ev if f.X[gi] < T + 75000 + phi and f.X[gi + 1] > S - 8000 + phi]
def compare(ref, sets, r):     # ref: baseline at the same phi; sets: reported value set of the range
    return {"pointwise": r != ref, "D60": r[0][0] != ref[0][0], "witness": r[2] != ref[2], "new_value": r[0] not in sets}
def m1set(n, i, key, c60): return {tuple(v) for v in M1[n][str(i)][key + tag(c60)]["values_unperturbed"]}

def t_cross(n):                # (1) against the archived evaluator
    f = fast(n); rnd = random.Random("A3" + n); chk = {"unshifted": 0, "shifted": 0, "mismatches": 0}
    for i in range(1, 13):
        hi = ceil_ms(f.R.A2[i - 1]); T = f.tr[i - 1][1]
        for phi in [0, hi] + [rnd.randint(-1100, hi) for _ in range(3)] + [rnd.randint(-160000, hi) for _ in range(5)]:
            chk["unshifted"] += 1; chk["mismatches"] += f.full(i, phi)[0] != f.R.classify(i, D(phi) / 1000)
        for _ in range(10):
            gi = min(max(bisect.bisect_left(f.X, T + rnd.randint(-60000, 60000)), 1), len(f.X) - 2); phi = rnd.randint(-1100, hi)
            J = {gi: rnd.randint(-1500, 1500)}; rd = rnd.choice(("V-only", "H+V")); amb = rnd.choice((-1, 1))
            r = f.full(i, phi, J, rd, amb=amb)[0]; y = f.frame(T + phi, J, amb); S, nx = f.anchors(i, phi, J, rd, amb=amb)
            if i < 12 and nx < T + 75000: continue       # the archived wrapper takes nxt from the trial list; not substituted here
            keep = f.R.S0; mv = dict(zip(f.X, y)); f.R.S0 = {h: [(D(mv[im(x)]) / 1000, v) for x, v in keep[h]] for h in keep}
            end = None if i < 12 else D(nx) / 1000
            chk["shifted"] += 1; chk["mismatches"] += r != f.R._classify(i, D(phi) / 1000, D(S - f.tr[i - 1][0]) / 1000, end); f.R.S0 = keep
    return chk
def t_base(n):                 # (2) baseline value sets against M1
    f = fast(n); bl, bad = {}, []
    for i in range(1, 13):
        for c60 in ends(i):
            for sc, (lo, hi) in ranges(f, i).items():
                d = [f.full(i, phi, c60=c60) for phi in range(lo, hi + 1)]; vs = {r[0] for r in d}
                bl[f"{n}:{i}:{sc}{tag(c60)}"] = {"range_ms": [lo, hi], "D60": sorted({v[0] for v in vs}), "worst": sorted({v[2] for v in vs}), "within": sorted({v[3] for v in vs}),
                    "outage_healthy": sorted({v[4] for v in vs}), "relapse": sorted({v[5] for v in vs}), "witness": sorted({r[2] for r in d}), "max_recovery_ms": max(r[1] for r in d)}
                if sc in ("VW", "VM-3") and m1set(n, i, sc, c60) != vs: bad.append([n, i, sc])
    return bl, bad
def t_obs(n, i, sc, rd):       # (3) observed events, J = observed +/- PAD, VW superset (contains VW and M1's widened range) and VM-3
    f = fast(n); lo, hi = ranges(f, i)[sc]; T = f.tr[i - 1][1]; sets = m1set(n, i, "VW" if sc.startswith("VW") else sc, False)
    if sc == "VM-3" and i == 5 and n != "pub": lo -= 58 + PAD     # the event lies in [t_done, t_T], where A3 assumes V-M: its lower bound moves by J
    c = {"evaluated": 0, "pointwise": 0, "D60": 0, "witness": 0, "new_value": 0}; new, recs = set(), set()
    for phi in range(lo, hi + 1):
        es = reach(f, i, phi)
        if not es: continue
        ref = f.full(i, phi); pre = any(f.side(T + phi, gi) != -1 for gi, _ in es); s0 = {}
        for js in itertools.product(*[range(j - PAD, j + PAD + 1) for _, j in es]):
            J = {gi: j for (gi, _), j in zip(es, js)}; y = f.frame(T + phi, J); S, nx = f.anchors(i, phi, J, rd); tp = f.tpart(i, phi, y, nx)
            for eps in (-2, -1, 0, 1, 2):          # A1 rounding of S on top of the event
                if pre: oh = f.spart(i, phi, y, S + eps)
                else:                                # event after t_T: the outage windows end by T, so they do not depend on J
                    if eps not in s0: s0[eps] = f.spart(i, phi, y, S + eps)
                    oh = s0[eps]
                r = f.result(i, tp, oh); q = compare(ref, sets, r); c["evaluated"] += 1; recs.add(r[1])
                for k in q: c[k] += q[k]
                if q["new_value"]: new.add(r[0])
    return {**c, "range_ms": [lo, hi], "new_values": sorted(new), "max_recovery_ms": max(recs)} if c["evaluated"] else None
def t_ac(n, i, c60, rd):       # (3b) observed events, AC range [-160 s, A2]; J = observed and observed +/- PAD (all events of the run together)
    f = fast(n); S, T = f.tr[i - 1]; lo, hi = -160000, ceil_ms(f.R.A2[i - 1]); m1 = m1set(n, i, "AC", c60); md = {v[0] for v in m1}
    E = {T + ph * 1000 + k * 15000 + o for ph in range(15) for k in range(5) for o in (-20000, 0, 15000)}
    E |= {S + 12000 + ph * 1000 + k * 15000 + o for ph in range(15) for k in range(20) if S + 27000 + ph * 1000 + k * 15000 <= T for o in (-20000, 0, 15000)}
    bb = {b for b in (x - e for x in f.X for e in E) if lo - 200 <= b <= hi + 200}; wit0, wit1 = set(), set()
    c = {"evaluated": 0, "pointwise": 0, "D60": 0, "limit2": 0, "witness": 0, "new_value": 0}; new, nd = {}, []
    for dj in (-PAD, 0, PAD):
        bp = set(bb)
        for _, j in f.ev: bp |= {b + j + dj for b in bb} | {b - j - dj for b in bb}
        for phi in sorted({lo, hi} | {b + o for b in bp for o in (0, 1) if lo <= b + o <= hi}):
            es = reach(f, i, phi)
            if not es: continue
            J = {gi: j + dj for gi, j in es}; ref = f.full(i, phi, c60=c60)
            amb = any(f.side(v + phi, gi) == 0 for gi in J for v in (S, T, f.nxt(i, c60)))
            for am in ((-1, 1) if amb else (None,)):
                r = f.full(i, phi, J, rd, c60=c60, amb=am); q = compare(ref, m1, r); c["evaluated"] += 1; c["limit2"] += r[0][1] != ref[0][1]; wit0.add(ref[2]); wit1.add(r[2])
                for k in q: c[k] += q[k]
                if q["new_value"]: new.setdefault(r[0], phi)
                if r[0][0] not in md: nd.append(phi)
    return {**c, "new_values": sorted([list(v), p] for v, p in new.items()), "D60_outcomes_not_reported": len(nd), "D60_outcomes_not_reported_at_ms": [min(nd), max(nd)] if nd else None,
            "reported_D60": sorted(md), "witness_values_reported_vs_shifted": [sorted(wit0), sorted(wit1)]} if c["evaluated"] else None
def t_amp(n, i, gi, rd, sg):   # (4) one event, |J| = 1..1000 ms, VW widened; smallest |J| with a change
    f = fast(n); lo, hi = ranges(f, i)["VW widened (M1 4.3)"]; T = f.tr[i - 1][1]; sets = m1set(n, i, "VW", False); first = {"D60": None, "witness": None, "new_value": None}
    P = [(phi, f.full(i, phi)) for phi in range(lo, hi + 1) if gi in [q for q, _ in reach(f, i, phi)]]; after = all(f.side(T + phi, gi) == -1 for phi, _ in P)
    ys = f.X; oh0 = {phi: f.spart(i, phi, ys, f.tr[i - 1][0]) for phi, _ in P}
    for m in range(1, 1001):
        J = {gi: sg * m}; y = f.frame(T + P[0][0], J); assert after or all(f.side(T + p[0], gi) == 1 for p in P)
        for phi, ref in P:
            S, nx = f.anchors(i, phi, J, rd); r = f.result(i, f.tpart(i, phi, y, nx), oh0[phi] if after else f.spart(i, phi, y, S)); q = compare(ref, sets, r)
            for k in first:
                if q[k] and first[k] is None: first[k] = sg * m
        if None not in first.values(): break
    return first
# ---- (5) tolerance to an arbitrary displacement field
def codeset(f, e, eta):
    P = [range(bisect.bisect_left(f.X, e + o - eta), bisect.bisect_right(f.X, e + o + eta) + 1) for o in (-20000, 0, 15000)]
    return {f.code(p, q, r) == "R6" for p in P[0] for q in P[1] for r in P[2]}
def robust(f, i, phi, eta, c60):   # returns the set of D60 verdicts that some admissible combination could give (superset)
    S, T = f.tr[i - 1]; nx = f.nxt(i, c60); margin = nx - (T + 75000); can, must = True, True
    if abs(margin) < 2 * eta and not c60 and i < 12: return {"PASS", "FAIL"}
    lim = min(nx, T + 75000)
    for ph in range(15):
        st = []; s = T + ph * 1000
        while s + 15000 <= lim: st.append(codeset(f, s + phi, eta)); s += 15000
        o = [(lambda q: True in q and q.index(True) <= 1 and all(q[q.index(True):]))(q) for q in itertools.product(*st)]; can &= any(o); must &= all(o)
    for ph in range(15):
        for k in range(20):
            s = S + 12000 + ph * 1000 + k * 15000
            if s + 15000 > T + 2 * eta: break
            c = codeset(f, s + phi, 2 * eta); must &= c == {False}
            if s + 15000 <= T - 2 * eta: can &= False in c
    return ({"PASS"} if can else set()) | ({"FAIL"} if not must else set())
def t_tol(n, i, c60, sc):
    f = fast(n); lo, hi = ranges(f, i)[sc]; ref = {phi: f.full(i, phi, c60=c60)[0][0] for phi in range(lo, hi + 1)}
    if len(set(ref.values())) > 1: return {"verdict": "both", "eta_ms": 0}
    p, q = -1, 2001            # admissible sets grow with eta, so the property is monotone and bisection is exact
    while q - p > 1:
        m = (p + q) // 2
        if all(robust(f, i, phi, m, c60) == {v} for phi, v in ref.items()): p = m
        else: q = m
    return {"verdict": ref[lo], "eta_ms": p}
def t_mc(n, i, c60, sc):       # falsification test of (5): random displacement fields at the reported eta must not change the verdict
    f = fast(n); lo, hi = ranges(f, i)[sc]; eta = t_tol(n, i, c60, sc)["eta_ms"]; S, T = f.tr[i - 1]; rnd = random.Random(f"A3mc{n}{i}{c60}{sc}"); bad = 0
    for q in range(1500):
        phi = rnd.randint(lo, hi); kind = q % 3; e = eta
        if kind == 0: d = [rnd.randint(-e, e) for _ in f.X]                                      # independent per scrape
        elif kind == 1: d = [rnd.choice((-e, e)) for _ in f.X]                                   # extreme values
        else: g0 = rnd.randrange(len(f.X)); u, v = rnd.choice((-e, 0, e)), rnd.choice((-e, 0, e)); d = [u if k < g0 else v for k in range(len(f.X))]   # one step
        y = [x + z for x, z in zip(f.X, d)]; ds = rnd.randint(-e, e); r = f.result(i, f.tpart(i, phi, y, f.nxt(i, c60)), f.spart(i, phi, y, S + ds)); bad += r[0][0] != f.full(i, phi, c60=c60)[0][0]
    return {"fields": 1500, "verdict_changes": bad}
def call(t): return globals()[t[0]](*t[1:])
if __name__ == "__main__":
    t0 = time.time(); F = {n: fast(n) for n in NAMES}; RD = ("V-only", "H+V"); tasks = [("t_cross", n) for n in NAMES] + [("t_base", n) for n in NAMES]
    hit = [(n, i) for n in NAMES for i in range(1, 13) if any(reach(F[n], i, p) for p in ranges(F[n], i)["VW superset"])]
    tasks += [("t_amp", n, i, gi, rd, sg) for n, i in hit for gi in sorted({q for p in ranges(F[n], i)["VW widened (M1 4.3)"] for q, _ in reach(F[n], i, p)}) for rd in RD for sg in (-1, 1)]
    tasks += [("t_obs", n, i, sc, rd) for n in NAMES for i in range(1, 13) for sc in ("VW superset", "VM-3") for rd in RD]
    tasks += [("t_ac", n, i, c, rd) for n in NAMES for i in range(1, 13) for c in ends(i) for rd in RD]
    tasks += [("t_tol", n, i, c, sc) for n in NAMES for i in range(1, 13) for c in ends(i) for sc in ("VW widened (M1 4.3)", "VM-3")]
    tasks += [("t_mc",) + t[1:] for t in tasks if t[0] == "t_tol"]
    with multiprocessing.get_context("spawn").Pool(a.jobs) as pool: res = dict(zip(tasks, pool.map(call, tasks, chunksize=1)))
    out = {"PAD_ms": PAD, "WIDE_ms": WIDE, "crosscheck": {}, "baseline": {}, "observed_events": {}, "observed_events_AC": {}, "amplitude": {}, "tolerance_ms": {}, "tolerance_random_test": {}}
    for t, r in res.items():
        if t[0] == "t_cross": out["crosscheck"][t[1]] = r; assert r["mismatches"] == 0; print("cross-check", t[1], r)
        elif t[0] == "t_base": out["baseline"].update(r[0]); assert not r[1]; print("baseline equals M1", t[1])
        elif r is None: continue
        elif t[0] == "t_obs": out["observed_events"][":".join(map(str, t[1:]))] = r; print("observed", *t[1:], r)
        elif t[0] == "t_ac": out["observed_events_AC"][f"{t[1]}:{t[2]}:AC{tag(t[3])}:{t[4]}"] = r; print("AC", *t[1:], r)
        elif t[0] == "t_amp": out["amplitude"][f"{t[1]}:{t[2]}:gap {t[3]}:{t[4]}:{'negative' if t[5] < 0 else 'positive'}"] = r; print("amplitude", *t[1:], r)
        elif t[0] == "t_mc": out["tolerance_random_test"][f"{t[1]}:{t[2]}:{t[4]}{tag(t[3])}"] = r; assert r["verdict_changes"] == 0
        else: out["tolerance_ms"][f"{t[1]}:{t[2]}:{t[4]}{tag(t[3])}"] = r; print("tolerance", *t[1:], r)
    print("random test", len(out["tolerance_random_test"]), "ranges,", sum(r["fields"] for r in out["tolerance_random_test"].values()), "fields, verdict changes 0")
    with open(a.out, "x") as fo: json.dump(out, fo, indent=1, sort_keys=True); fo.write("\n")
    import sys; print(f"{len(tasks)} tasks, {time.time() - t0:.0f} s", file=sys.stderr)
