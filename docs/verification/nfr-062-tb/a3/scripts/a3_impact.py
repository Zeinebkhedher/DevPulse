"""A3 step 2 (corrected): can the observed clock shifts change a reported A1, A2 or VW result? (offline, standard library, read-only)

Inputs. Before anything is calculated, every input is checked: the evidence MANIFEST.tsv and M1's SHA256SUMS against pinned SHA-256 values, the
11 evidence files used against MANIFEST.tsv, the two M1 files against M1's SHA256SUMS, and the event list against its pinned SHA-256.
Any mismatch stops the script (exit 1).

Evaluator. An integer-millisecond re-implementation of the frozen rules (ac14_eval.py ev(); ac14_eval2.py loop, limit 1 and 2; the
T-anchored witness W of v8b (d)). Every stamp, S and T is an integer number of ms (asserted), so a result is constant on each offset cell
(k-1, k] ms and offsets are evaluated at integer k. It is compared with the ARCHIVED evaluator (class Run of m1_a1_a2_dec.py, which execs
the frozen files), without shifts and with shifted samples; any mismatch stops the script before results are written.

Shift model. An event is a step J of the VM stamps against real elapsed time, between two consecutive scrapes. Each sample is moved into the
clock frame that holds at t_T: samples after the event (T before it) get x - J, samples before it (T after it) get x + J. Two readings:
  V-only : only the VM clock stepped (h constant, so H-C holds; B0 fails). S and nxt need no correction.
  H+V    : the host wall clock stepped too (B0 holds; H-C fails). S and nxt, read on the other side of the event, are moved as well.
A result evaluated this way is what real elapsed time gives; the reported result ignores the event. J is swept over the observed value
+/- PAD ms (scrape jitter is at most 8 ms). This is a sensitivity analysis under a model; it does not decide which reading is true.

Piecewise sweep. All window edges are an anchor plus whole seconds, so along the offset phi a result can change only right after
phi = (stamp - anchor) mod 1000 ms. Parts 3 and 4 evaluate one phi per piece and count every 1 ms cell of the piece; part 1 checks this against
cell-by-cell evaluation.

Parts: (1) cross-checks; (2) baseline value sets against M1's published sets (VW, VM-3 and AC) and published witness sets; (3) observed events in VW and
VM-3; (3b) in AC; (4) amplitude sweep of each event, +/-1000 ms; (5) tolerance: an eta (ms) such that ANY displacement field d(t), |d| <= eta
relative to t_T, leaves the D60 verdict unchanged. The field moves the samples, S and the loop end (next stop, or END with its truncation).
(5) is a guaranteed lower bound of the true tolerance: each step may use any admissible combination of edge-crossing samples, S-anchored windows
use 2 eta, and the search stops at 2000 ms. (6) random displacement fields at eta (must change nothing) and at 2 eta (shows that the test can
detect a change).

Corrections to the first version (../superseded/a3_impact.py): AC offsets include every combined shift of several events (E1 + E2); the tolerance
displaces the loop end, also for restart 12, instead of giving up when the next stop is near; VM-3 of base and bounded restart 5 uses the
widened range throughout; the amplitude sweep counts all changes; inputs are verified.
Usage: python3 -I -B a3_impact.py --evidence DIR --m1 M1DIR --events a3_clock_events.json --out NEW.json [--jobs 8]"""
import argparse, bisect, gzip, hashlib, itertools, json, multiprocessing, os, random, sys, time
from decimal import Decimal as D
ap = argparse.ArgumentParser()
for k in ("--evidence", "--m1", "--events", "--out"): ap.add_argument(k, required=True)
ap.add_argument("--jobs", type=int, default=8); a = ap.parse_args(); PAD = 10; WIDE = 100; CAP = 2000
EV = a.evidence.rstrip("/") + "/"; M1D = a.m1.rstrip("/") + "/"; PUB, HIS = "public-api-sdk-1.46.1/", "sdk-1.29.0-private-internals/"
PINNED = {EV + "MANIFEST.tsv": "565511be7dc0aacdd77af2d3183bf4b7761352430ef1a0be130f5ad0125db4d1", M1D + "SHA256SUMS": "e03d25d557a84d394969e6d2860850aeab60d56dafbe9f4b5dc2956e80d65946",
          a.events: "3cd25ccf2c6c6643dfc7215809a3cb0e295d7939f33d9f9781a267e567f4ae5a"}
FILES = [PUB + x for x in ("raw_samples_pub.json", "collector.log", "trials_pub.log", "ac14_eval.py", "ac14_eval2.py")] + [
         HIS + x for v in ("base", "bounded") for x in (f"raw_samples_{v}.json", f"container_logs/{v}_collector.log", f"trials_{v}.log")]
DEC, DECJ, VWJ = "scripts/m1_a1_a2_dec.py", "results/a1a2/m1_a1_a2_dec.json.gz", "results/a1a2/vw_witness_check.json"
def verify():                  # runs before any calculation, also in every worker process
    def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
    seen = {}
    def need(name, path, want):
        seen[name] = sha(path)
        if seen[name] != want: sys.exit("INPUT HASH MISMATCH: " + name)
    for p, h in PINNED.items(): need(("evidence/" if p.startswith(EV) else "m1/" if p.startswith(M1D) else "a3/results/") + os.path.basename(p), p, h)
    man = {l.split("\t")[0]: l.split("\t")[2] for l in open(EV + "MANIFEST.tsv").read().splitlines()[1:]}
    m1 = {l[66:]: l[:64] for l in open(M1D + "SHA256SUMS").read().splitlines()}
    for p in FILES: need("evidence/" + p, EV + p, man[p])
    for p in (DEC, DECJ, VWJ): need("m1/" + p, M1D + p, m1[p])
    return seen
INPUTS = verify()
src = open(M1D + DEC).read(); g = {"__name__": "m1dec"}
exec("import argparse, contextlib, datetime as dt, io, json, os, re, sys, time\nfrom decimal import Decimal as D\nMS, HALF = D('0.001'), D('0.0005')\n", g)
g["EV"] = EV; exec(src[src.index("RUNS = {"):src.index("def analyse(")], g); Run = g["Run"]
M1 = json.loads(gzip.open(M1D + DECJ).read())["A1"]; EVJ = json.load(open(a.events))["runs"]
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
def vm3w(f, i):                # VM-3 range as used in parts 3, 5 and 6: for base and bounded restart 5 the -58 ms event lies in [t_done, t_T], where A3
    lo, hi = ranges(f, i)["VM-3"]; return (lo - 58 - PAD if i == 5 and f.n != "pub" else lo), hi    # assumes V-M, so its lower bound moves by J
def reach(f, i, phi):          # event gaps that touch the restart's evaluated real interval [S - 8, T + 75] at offset phi
    S, T = f.tr[i - 1]; return [(gi, j) for gi, j in f.ev if f.X[gi] < T + 75000 + phi and f.X[gi + 1] > S - 8000 + phi]
KEYS = ("pointwise", "D60", "limit2", "witness", "new_value")
def compare(ref, sets, r):     # ref: baseline at the same phi; sets: reported value set of the range
    return {"pointwise": r != ref, "D60": r[0][0] != ref[0][0], "limit2": r[0][1] != ref[0][1], "witness": r[2] != ref[2], "new_value": r[0] not in sets}
def m1set(n, i, key, c60): return {tuple(v) for v in M1[n][str(i)][key + tag(c60)]["values_unperturbed"]}

def starts(f, i, lo, hi, stamps, S_list):   # first cell of every piece of [lo, hi] on which T- and S-anchored results are constant
    T = f.tr[i - 1][1]; S0 = min(S_list); w0, w1 = S0 - 10000 + lo - 2000, T + 92000 + hi + 2000; res = set()
    for y in stamps:
        for v in y[bisect.bisect_left(y, w0):bisect.bisect_right(y, w1)]: res |= {(v - b) % 1000 for b in [T] + S_list}
    return sorted({lo} | {p + 1 for r in res for p in range(lo + (r - lo) % 1000, hi, 1000)})
def cells(st, hi): return [(p, (st[k + 1] if k + 1 < len(st) else hi + 1) - p) for k, p in enumerate(st)]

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
    chk["piecewise_cells"] = chk["piecewise_mismatches"] = 0       # pieces against cell-by-cell evaluation, one random shift per restart and reading
    for i in range(1, 13):
        lo, hi = ranges(f, i)["VW superset"]; T = f.tr[i - 1][1]; near = [g_ for g_ in range(len(f.X) - 1) if T - 60000 < f.X[g_] < T + 80000 and all(f.side(v + p, g_) for v in (f.tr[i - 1][0], T, f.nxt(i)) for p in (lo, hi))]
        for rd in ("V-only", "H+V"):
            J = {rnd.choice(near): rnd.randint(-1000, 1000)}; y = f.frame(T + lo, J); S, nx = f.anchors(i, lo, J, rd)
            for p, w in cells(starts(f, i, lo, hi, [y], [S]), hi):
                r = f.full(i, p, J, rd)
                for q in range(p, p + w): chk["piecewise_cells"] += 1; chk["piecewise_mismatches"] += f.full(i, q, J, rd) != r
    return chk
def ac_points(f, i, shifts):   # AC offsets: both cells next to every breakpoint, for every given displacement, plus the ends and every change of side or reach
    S, T = f.tr[i - 1]; lo, hi = -160000, ceil_ms(f.R.A2[i - 1])
    E = {T + ph * 1000 + k * 15000 + o for ph in range(15) for k in range(5) for o in (-20000, 0, 15000)}
    E |= {S + 12000 + ph * 1000 + k * 15000 + o for ph in range(15) for k in range(20) if S + 27000 + ph * 1000 + k * 15000 <= T for o in (-20000, 0, 15000)}
    m = max(map(abs, shifts)) + 1; bb = {b for b in (x - e for x in f.X for e in E) if lo - m <= b <= hi + m}; pts = {b + s_ + o for b in bb for s_ in shifts for o in (0, 1)}
    if shifts != [0]: pts |= {f.X[g_] - v + o for gi, _ in f.ev for g_ in (gi, gi + 1) for v in (S, T, f.nxt(i), S - 8000, T + 75000) for o in (-1, 0, 1)}
    return sorted({lo, hi} | {p for p in pts if lo <= p <= hi})
def t_base(n):                 # (2) baseline value sets against M1
    f = fast(n); bl, bad = {}, []
    for i in range(1, 13):
        for c60 in ends(i):
            for sc, (lo, hi) in ranges(f, i).items():
                d = [f.full(i, phi, c60=c60) for phi in range(lo, hi + 1)]; vs = {r[0] for r in d}
                bl[f"{n}:{i}:{sc}{tag(c60)}"] = {"range_ms": [lo, hi], "D60": sorted({v[0] for v in vs}), "worst": sorted({v[2] for v in vs}), "within": sorted({v[3] for v in vs}),
                    "outage_healthy": sorted({v[4] for v in vs}), "relapse": sorted({v[5] for v in vs}), "witness": sorted({r[2] for r in d}), "max_recovery_ms": max(r[1] for r in d)}
                if sc in ("VW", "VM-3") and m1set(n, i, sc, c60) != vs: bad.append([n, i, sc])
            pts = ac_points(f, i, [0]); vs = {f.full(i, p, c60=c60)[0] for p in pts}; bl[f"{n}:{i}:AC{tag(c60)}"] = {"range_ms": [pts[0], pts[-1]], "offsets": len(pts), "value_combinations": len(vs), "D60": sorted({v[0] for v in vs})}
            if m1set(n, i, "AC", c60) != vs: bad.append([n, i, "AC"])
    return bl, bad
def t_obs(n, i, sc):           # (3) observed events, J = observed +/- PAD, both readings; VW superset (contains VW and M1's widened range) and VM-3
    f = fast(n); lo, hi = vm3w(f, i) if sc == "VM-3" else ranges(f, i)[sc]; S0, T = f.tr[i - 1]; sets = m1set(n, i, "VW" if sc.startswith("VW") else sc, False); EPS = (-2, -1, 0, 1, 2)
    out = {rd: {"evaluated": 0, **dict.fromkeys(KEYS, 0)} for rd in ("V-only", "H+V")}; new = {rd: set() for rd in out}; recs = {rd: set() for rd in out}; refm = {}
    sig = lambda p: (tuple(reach(f, i, p)), tuple(f.side(v + p, gi) for gi, _ in reach(f, i, p) for v in (S0, T, f.nxt(i)))); groups = [list(g_) for _, g_ in itertools.groupby(range(lo, hi + 1), sig)]
    for G in groups:                               # offsets with the same events in reach and the same sides
        es = reach(f, i, G[0])
        if not es: continue
        for js in itertools.product(*[range(j - PAD, j + PAD + 1) for _, j in es]):
            J = {gi: j for (gi, _), j in zip(es, js)}; y = f.frame(T + G[0], J); anc = {rd: f.anchors(i, G[0], J, rd) for rd in out}
            for p, w in cells(starts(f, i, G[0], G[-1], [f.X, y], sorted({S0} | {S + e for S, _ in anc.values() for e in EPS})), G[-1]):
                if p not in refm: refm[p] = f.full(i, p)
                memo = {}
                for rd, (S, nx) in anc.items():
                    for eps in EPS:                # A1 rounding of S on top of the event
                        key = (S + eps, min(nx, T + 75000))
                        if key not in memo: memo[key] = f.result(i, f.tpart(i, p, y, nx), f.spart(i, p, y, S + eps))
                        r = memo[key]; q = compare(refm[p], sets, r); out[rd]["evaluated"] += w; recs[rd].add(r[1])
                        for k in KEYS: out[rd][k] += w * q[k]
                        if q["new_value"]: new[rd].add(r[0])
    return {rd: {**c, "range_ms": [lo, hi], "new_values": sorted(new[rd]), "max_recovery_ms": max(recs[rd])} for rd, c in out.items() if c["evaluated"]}
def t_ac(n, i, c60, rd):       # (3b) observed events, AC range [-160 s, A2]; J = observed and observed +/- PAD (all events of the run together)
    f = fast(n); S, T = f.tr[i - 1]; m1 = m1set(n, i, "AC", c60); md = {v[0] for v in m1}; wit0, wit1 = set(), set()
    c = {"evaluated": 0, **dict.fromkeys(KEYS, 0)}; new, nd = {}, []
    for dj in (-PAD, 0, PAD):
        js = [j + dj for _, j in f.ev]; sh = sorted({0} | {s_ * sum(q) for r in range(1, len(js) + 1) for q in itertools.combinations(js, r) for s_ in (1, -1)})   # single and combined shifts
        for phi in ac_points(f, i, sh):
            es = reach(f, i, phi)
            if not es: continue
            J = {gi: j + dj for gi, j in es}; ref = f.full(i, phi, c60=c60); amb = [gi for gi in J if any(f.side(v + phi, gi) == 0 for v in (S, T, f.nxt(i, c60)))]; assert len(amb) < 2
            for am in ((-1, 1) if amb else (None,)):
                r = f.full(i, phi, J, rd, c60=c60, amb=am); q = compare(ref, m1, r); c["evaluated"] += 1; wit0.add(ref[2]); wit1.add(r[2])
                for k in KEYS: c[k] += q[k]
                if q["new_value"]: new.setdefault(r[0], []).append(phi)
                if r[0][0] not in md: nd.append(phi)
    return {**c, "new_values": sorted([list(v), min(p), max(p)] for v, p in new.items()), "D60_outcomes_not_reported": len(nd), "D60_outcomes_not_reported_at_ms": [min(nd), max(nd)] if nd else None,
            "reported_D60": sorted(md), "witness_values_reported_vs_shifted": [sorted(wit0), sorted(wit1)]} if c["evaluated"] else None
def t_amp(n, i, gi, sg):       # (4) one event, |J| = 1..1000 ms, VW widened, both readings: all changes, and the smallest |J| with each kind of change
    f = fast(n); lo, hi = ranges(f, i)["VW widened (M1 4.3)"]; S0, T = f.tr[i - 1]; sets = m1set(n, i, "VW", False); refm = {}
    out = {rd: {"evaluated": 0, **dict.fromkeys(KEYS, 0), "first_ms": dict.fromkeys(KEYS)} for rd in ("V-only", "H+V")}
    P = [p for p in range(lo, hi + 1) if gi in [q for q, _ in reach(f, i, p)]]; assert P == list(range(P[0], P[-1] + 1))
    for v in (S0, T, f.nxt(i)): assert f.side(v + P[0], gi) == f.side(v + P[-1], gi) != 0
    for m in range(1, 1001):
        J = {gi: sg * m}; y = f.frame(T + P[0], J); anc = {rd: f.anchors(i, P[0], J, rd) for rd in out}
        for p, w in cells(starts(f, i, P[0], P[-1], [f.X, y], sorted({S0} | {S for S, _ in anc.values()})), P[-1]):
            if p not in refm: refm[p] = f.full(i, p)
            memo = {}
            for rd, (S, nx) in anc.items():
                key = (S, min(nx, T + 75000))
                if key not in memo: memo[key] = f.result(i, f.tpart(i, p, y, nx), f.spart(i, p, y, S))
                q = compare(refm[p], sets, memo[key]); c = out[rd]; c["evaluated"] += w
                for k in KEYS:
                    c[k] += w * q[k]
                    if q[k] and c["first_ms"][k] is None: c["first_ms"][k] = sg * m
    return out
# ---- (5) tolerance to an arbitrary displacement field
def codeset(f, e, eta):        # can the step at edge e be healthy / non-healthy for some admissible set of samples?
    P = [range(bisect.bisect_left(f.X, e + o - eta), bisect.bisect_right(f.X, e + o + eta) + 1) for o in (-20000, 0, 15000)]
    return {f.code(p, q, r) == "R6" for p in P[0] for q in P[1] for r in P[2]}
def robust(f, i, phi, eta):    # D60 verdicts that some admissible combination could give (superset), over every loop end within eta
    S, T = f.tr[i - 1]; nx = f.nxt(i); n0, n1 = nx - eta, nx + eta + (999 if i == 12 else 0)      # END is truncated to whole seconds
    lims = {min(v, T + 75000) for v in [n0, n1] + [T + k * 1000 for k in range(76) if n0 <= T + k * 1000 <= n1]}    # steps end at T + whole seconds
    must_out = can_out = True; res, cs = set(), {}
    for ph in range(15):
        for k in range(20):
            s = S + 12000 + ph * 1000 + k * 15000
            if s + 15000 > T + 2 * eta: break
            c = codeset(f, s + phi, 2 * eta); must_out &= c == {False}
            if s + 15000 <= T - 2 * eta: can_out &= False in c
    for lim in lims:
        can = must = True
        for ph in range(15):
            st = []; s = T + ph * 1000
            while s + 15000 <= lim:
                if s not in cs: cs[s] = codeset(f, s + phi, eta)
                st.append(cs[s]); s += 15000
            o = [True in q and q.index(True) <= 1 and all(q[q.index(True):]) for q in itertools.product(*st)]; can &= any(o); must &= all(o)
        if can and can_out: res.add("PASS")
        if not (must and must_out): res.add("FAIL")
    return res
TOL = ("VW widened (M1 4.3)", "VM-3")
def t_tol(n, i, sc):
    f = fast(n); lo, hi = vm3w(f, i) if sc == "VM-3" else ranges(f, i)[sc]; ref = {phi: f.full(i, phi)[0][0] for phi in range(lo, hi + 1)}
    if len(set(ref.values())) > 1: return {"verdict": "both", "eta_ms": 0, "range_ms": [lo, hi], "at_search_limit": False}
    p, q = -1, CAP + 1         # admissible sets grow with eta, so the property is monotone and bisection is exact
    while q - p > 1:
        m = (p + q) // 2
        if all(robust(f, i, phi, m) == {v} for phi, v in ref.items()): p = m
        else: q = m
    return {"verdict": ref[lo], "eta_ms": p, "range_ms": [lo, hi], "at_search_limit": p == CAP}
def t_mc(n, i, sc, eta, N, kind0):   # (6) random fields: samples, S and the loop end each displaced by up to eta
    f = fast(n); lo, hi = vm3w(f, i) if sc == "VM-3" else ranges(f, i)[sc]; S, T = f.tr[i - 1]; rnd = random.Random(f"A3mc{kind0}{n}{i}{sc}"); bad = 0
    k0, k1 = bisect.bisect_left(f.X, S - 60000), bisect.bisect_left(f.X, T + 140000)
    for q in range(N):
        phi = rnd.randint(lo, hi); d = [0] * len(f.X); kind = q % 3; g0 = rnd.randrange(k0, k1); u, v = rnd.choice([z for z in itertools.product((-eta, 0, eta), repeat=2) if any(z) or not eta])
        for k in range(k0, k1): d[k] = rnd.randint(-eta, eta) if kind == 0 else rnd.choice((-eta, eta)) if kind == 1 else (u if k < g0 else v)      # per scrape / extreme / one step
        y = [x + z for x, z in zip(f.X, d)]; nx = f.nxt(i) + rnd.randint(-eta, eta) + (rnd.randint(0, 999) if i == 12 else 0)
        bad += f.result(i, f.tpart(i, phi, y, nx), f.spart(i, phi, y, S + rnd.randint(-eta, eta)))[0][0] != f.full(i, phi)[0][0]
    return {"eta_ms": eta, "fields": N, "verdict_changes": bad}
def call(t): return globals()[t[0]](*t[1:])
def total(rows, keys): return {k: sum(r[k] for r in rows) for k in keys}
if __name__ == "__main__":
    t0 = time.time(); print("inputs verified before calculation:", len(INPUTS), "files"); F = {n: fast(n) for n in NAMES}; RD = ("V-only", "H+V"); R36 = [(n, i) for n in NAMES for i in range(1, 13)]
    hit = [(n, i) for n, i in R36 if any(reach(F[n], i, p) for p in ranges(F[n], i)["VW superset"])]
    tasks = [("t_amp", n, i, gi, sg) for n, i in hit for gi in sorted({q for p in ranges(F[n], i)["VW widened (M1 4.3)"] for q, _ in reach(F[n], i, p)}) for sg in (-1, 1)]
    tasks += [("t_obs", n, i, sc) for n, i in hit for sc in ("VW superset", "VM-3")] + [("t_cross", n) for n in NAMES] + [("t_base", n) for n in NAMES]
    tasks += [("t_ac", n, i, c, rd) for n, i in R36 for c in ends(i) for rd in RD] + [("t_tol", n, i, sc) for n, i in R36 for sc in TOL]
    with multiprocessing.get_context("spawn").Pool(a.jobs) as pool:
        res = dict(zip(tasks, pool.map(call, tasks, chunksize=1))); tol = {t[1:]: r["eta_ms"] for t, r in res.items() if t[0] == "t_tol"}
        mc = [("t_mc", *k, e, 1500, "at") for k, e in tol.items()] + [("t_mc", *k, 2 * e, 500, "power") for k, e in tol.items() if 0 < e < CAP]; res.update(zip(mc, pool.map(call, mc, chunksize=1)))
    out = {"PAD_ms": PAD, "WIDE_ms": WIDE, "tolerance_search_limit_ms": CAP, "inputs_sha256": INPUTS, "crosscheck": {}, "baseline": {}, "observed_events": {}, "observed_events_AC": {}, "amplitude": {}, "tolerance_ms": {},
           "random_fields_at_eta": {}, "random_fields_at_2eta": {}}
    def put(sec, key, r): out[sec][key] = r; print(sec, key, json.dumps(r, sort_keys=True))
    for n in NAMES:
        put("crosscheck", n, res["t_cross", n]); assert res["t_cross", n]["mismatches"] == res["t_cross", n]["piecewise_mismatches"] == 0
        bl, bad = res["t_base", n]; assert not bad, bad
        for k, r in bl.items(): put("baseline", k, r)
    M1W = json.load(open(M1D + VWJ)); KEYW = "VW widened (M1 4.3)"; wit = {n: [i for i in range(1, 13) if out["baseline"][f"{n}:{i}:{KEYW}"]["witness"] == [True]] for n in NAMES}
    assert all(out["baseline"][f"{n}:{i}:{KEYW}"]["witness"] == [False] for n, i in R36 if i not in wit[n]) and wit == {n: M1W["runs"][n]["widened_every"] for n in NAMES}    # = M1's published witness sets
    for t, r in res.items():
        if t[0] == "t_obs":
            for rd in RD: put("observed_events", f"{t[1]}:{t[2]}:{t[3]}:{rd}", r[rd])
        elif t[0] == "t_ac" and r: put("observed_events_AC", f"{t[1]}:{t[2]}:AC{tag(t[3])}:{t[4]}", r)
        elif t[0] == "t_amp":
            for rd in RD: put("amplitude", f"{t[1]}:{t[2]}:gap {t[3]}:{rd}:{'negative' if t[4] < 0 else 'positive'}", r[rd])
        elif t[0] == "t_tol": put("tolerance_ms", ":".join(map(str, t[1:])), r)
        elif t[0] == "t_mc": put("random_fields_at_eta" if t[6] == "at" else "random_fields_at_2eta", ":".join(map(str, t[1:4])), r)
    CK = ("evaluated",) + KEYS; ob, at, pw = out["observed_events"], out["random_fields_at_eta"], out["random_fields_at_2eta"]; assert not any(r["verdict_changes"] for r in at.values())
    out["summary"] = {}; put("summary", "baseline_value_sets_equal_to_M1", {k: sum(1 for b in out["baseline"] if b.split(":", 2)[2].split(" | ")[0] == k) for k in ("VW", "VM-3", "AC")}); put("summary", "witness_restarts_VW_widened", wit)
    for k in ("VW superset", "VM-3"): put("summary", "observed " + k, total([r for q, r in ob.items() if f":{k}:" in q], CK))
    put("summary", "observed AC", total(out["observed_events_AC"].values(), CK + ("D60_outcomes_not_reported",))); put("summary", "amplitude", total(out["amplitude"].values(), CK))
    put("summary", "random_fields_at_eta", {"ranges": len(at), "fields": sum(r["fields"] for r in at.values()), "fields_with_eta_0": sum(r["fields"] for r in at.values() if r["eta_ms"] == 0), "verdict_changes": 0})
    put("summary", "random_fields_at_2eta", {"ranges": len(pw), "ranges_with_changes": sum(r["verdict_changes"] > 0 for r in pw.values()), "fields": sum(r["fields"] for r in pw.values()), "verdict_changes": sum(r["verdict_changes"] for r in pw.values())})
    with open(a.out, "x") as fo: json.dump(out, fo, indent=1, sort_keys=True); fo.write("\n")
    print(f"{len(tasks) + len(mc)} tasks, {time.time() - t0:.0f} s", file=sys.stderr)
