"""Independent implementation audit of the public-API VW analysis (DevPulse NFR-062, A3). Offline, read-only, standard library.

INDEPENDENCE. Nothing is imported, called or executed from public_api_vw.py, a3_impact.py or M1. The rules are re-coded from the text of
ac14_eval.py:15-25, ac14_eval2.py:23-41 and rev5.5 sec. 7 and 7.6. The frozen ev() is used only as a test oracle (section B), never to
produce a result. The original JSON is opened only in section H, after every independent result has been computed.
Not blind: the author is the same as that of the audited analysis and had read its script. Not a third-party review.

INPUTS (hash-checked against the evidence MANIFEST.tsv): raw_samples_pub.json, trials_pub.log, collector.log, ac14_eval.py, ac14_eval2.py.
Also: the preserved timesync file (host clock records), used for one net change only.

MODEL. Integer milliseconds. V = VM wall clock, H = host wall clock, M = true elapsed (host monotonic) time.
 theta_i = V - H at restart request T_i. A sample stamped x has host reading x - (V - H at the sample).
 a = step of V - M at an event, b = step of H - M, c = a - b = step of V - H.
 REAL frame: windows are placed in elapsed time from T, so a sample beyond an event moves by a.
 WALL frame: windows are placed on host wall readings, so it moves by c. Both are evaluated where they differ.
 All stamps and window edges are on the 1 ms lattice, windows are half-open [lo, hi). So a result at a real offset t equals the result at
 ceil(t), and results change only at offsets x - edge: they are constant on (beta_k, beta_k+1]. Sweeps visit one offset per such cell.
Usage: python3 -I -B independent_public_api_evaluator.py --repo ~/Desktop/devpulse --logs ~/Desktop/devpulse-a3-host-logs --out NEW.json"""
import argparse, collections, datetime, hashlib, itertools, json, math, os, random, re, statistics, struct, subprocess, sys
from decimal import Decimal
from fractions import Fraction
ap = argparse.ArgumentParser()
for o in ("--repo", "--logs", "--out"): ap.add_argument(o, required=True)
arg = ap.parse_args(); REPO, LOGS = os.path.expanduser(arg.repo), os.path.expanduser(arg.logs)
EV = os.path.join(REPO, "docs/requirements/evidence/nfr-062-ac14-restart"); PUB = os.path.join(EV, "public-api-sdk-1.46.1")
CHECKS = []; RES = {}
def check(sec, name, ok, info=""):
    CHECKS.append({"section": sec, "name": name, "pass": bool(ok), "info": str(info)}); print("PASS" if ok else "FAIL", f"[{sec}]", name, info)
def read(p, mode="r"):
    with open(p, mode) as f: return f.read()
sha = lambda p: hashlib.sha256(read(p, "rb")).hexdigest()

# ================= A. inputs
man = {r.split("\t")[0]: r.split("\t")[2] for r in read(EV + "/MANIFEST.tsv").splitlines()[1:]}
check("A", "evidence MANIFEST.tsv has the hash printed in rev5.5 sec. 7.4", sha(EV + "/MANIFEST.tsv") == "565511be7dc0aacdd77af2d3183bf4b7761352430ef1a0be130f5ad0125db4d1")
for n in ("raw_samples_pub.json", "trials_pub.log", "collector.log", "ac14_eval.py", "ac14_eval2.py"):
    check("A", f"{n} matches MANIFEST.tsv", sha(f"{PUB}/{n}") == man["public-api-sdk-1.46.1/" + n])
raw = json.loads(read(PUB + "/raw_samples_pub.json"), parse_float=Decimal)
def ms(d):
    v = Decimal(d) * 1000; assert v == int(v), "off the 1 ms lattice"; return int(v)
SIG = {}
for h, series in raw["series"].items():
    acc = collections.defaultdict(int)
    for s in series:
        for t, v in s["values"]: acc[ms(t)] += int(v)
    SIG[h] = dict(sorted(acc.items()))
STAMPS = sorted(set().union(*SIG.values()))
log = read(PUB + "/trials_pub.log"); check("A", "trial log inside the samples file equals trials_pub.log", raw["log"] == log)
UP, END = (int(re.search(k + r"=(\d+)", log)[1]) * 1000 for k in ("UP", "END"))
TRI = [(int(o), ms(s), ms(t)) for o, s, t in re.findall(r"outage=(\d+) stop=(\S+) restart_request=(\S+)", log)]
N = len(TRI); IDS = range(1, N + 1)
Sx = {i: TRI[i - 1][1] for i in IDS}; Tx = {i: TRI[i - 1][2] for i in IDS}; OUTx = {i: TRI[i - 1][0] * 1000 for i in IDS}; NX = {i: Sx[i + 1] if i < N else END for i in IDS}
def epoch(stamp):                    # RFC 3339 -> exact ms
    b, f = stamp.rstrip("Z").split("."); s = int(datetime.datetime.strptime(b, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc).timestamp())
    return s * 1000 + Fraction(int(f), 10 ** (len(f) - 3))
LINES = [(epoch(m[1]), epoch(m[2]), m[3]) for m in re.finditer(r"^(\S+) (\S+Z)\tinfo\t\S+\t(Starting otelcol\.\.\.|Received signal from OS|Shutdown complete\.)", read(PUB + "/collector.log"), re.M)]
ev_ = {k: [(d, c) for d, c, t in LINES if t.startswith(k)] for k in ("Starting", "Received", "Shutdown")}
check("A", "12 restarts; 13 Collector starts, 12 signals, 12 shutdowns; events alternate", N == 12 and [len(v) for v in ev_.values()] == [13, 12, 12] and [t[0] for _, _, t in LINES] == list("S" + "RSS" * 12))

# ================= B. rules, re-coded; tested against the frozen ev()
def state(sig, s):
    """FR-117 rule for one 15 s step starting at s, in the clock of the stamps of sig."""
    def inside(h, lo, hi): return [v for x, v in sig[h].items() if lo <= x < hi]
    up = inside("H1", s, s + 15000)
    if not up or 0 in up: return "R2"
    for h, r in (("H2", "R3"), ("H3", "R4"), ("H4", "R5")):
        before, now = inside(h, s - 20000, s), inside(h, s, s + 15000)
        if not before or not now: return r
        seq = [before[-1]] + now; grew = sum(q - p if q >= p else q for p, q in zip(seq, seq[1:]))
        if (grew == 0) if h == "H2" else (grew > 0): return r
    return "R6"
class Stream:
    """Samples after a per-sample displacement; step states are cached by start time."""
    def __init__(s, move=None, lo=None, hi=None):
        keep = [x for x in STAMPS if (lo is None or lo <= x) and (hi is None or x <= hi)]; mv = {x: (move(x) if move else x) for x in keep}
        s.sig = {h: {mv[x]: v for x, v in SIG[h].items() if x in mv} for h in SIG}; s.x = sorted(mv.values()); s.memo = {}
    def st(s, e):
        if e not in s.memo: s.memo[e] = state(s.sig, e)
        return s.memo[e]
near = lambda i, wide=6000: (Sx[i] - 25000 - wide, NX[i] + 25000 + wide)
Outcome = collections.namedtuple("Outcome", "D60 limit2 worst within never relapse outage_healthy")
def evaluate(st, i, th, dS=0, dN=0, outage=True):
    """ac14_eval2.py:26-41, offsets in the frame of T_i. dS, dN: displacement of the stop and of the loop end."""
    T, end = Tx[i], min(NX[i] + dN, Tx[i] + 75000); bad, never, relapse = [], 0, 0
    for ph in range(15):
        seq = []; e = T + 1000 * ph
        while e + 15000 <= end: seq.append(st.st(e + th) == "R6"); e += 15000
        first = seq.index(True) if True in seq else None
        never += first is None; bad.append(len(seq) if first is None else first); relapse += 0 if first is None else seq[first:].count(False)
    oh = sum(st.st(e + th) == "R6" for e in outage_starts(i, dS)) if outage else 0
    within = sum(b <= 1 for b in bad); ok = lambda L: "PASS" if max(bad) <= L and not never and not relapse and not oh else "FAIL"
    return Outcome(ok(1), ok(2), max(bad), within, never, relapse, oh)
def outage_starts(i, dS=0): return [Sx[i] + dS + 12000 + 1000 * p + 15000 * k for p in range(15) for k in range(20) if Sx[i] + dS + 27000 + 1000 * p + 15000 * k <= Tx[i]]
def cells(st, i, lo, hi, anchors=None):
    """One representative offset per constancy cell of [lo, hi]. T- and S-anchored edges are whole seconds from the anchor."""
    out = {lo}; anchors = anchors or (Tx[i], Sx[i])
    for r in {(x - A) % 1000 for x in st.x for A in anchors}: out.update(range(lo + (r + 1 - lo) % 1000, hi + 1, 1000))
    return sorted(out)
RAW = {i: Stream(None, *near(i)) for i in IDS}; ALL = Stream()
src = read(PUB + "/ac14_eval.py"); g = {"D": 15, "S": {h: [(Decimal(x) / 1000, v) for x, v in s.items()] for h, s in SIG.items()}}
exec(src[src.index("win = lambda"):src.index("worst_all, fails, rows")], g); rnd = random.Random(20261228); bad = 0; seen = collections.Counter()
starts = [rnd.randint(STAMPS[0] - 40000, STAMPS[-1] + 40000) for _ in range(6000)] + [x + d + e for x in STAMPS[::4] for d in (-15000, 0, 20000) for e in (-1, 0, 1)]
for e in starts: r = ALL.st(e); seen[r] += 1; bad += r != g["ev"](Decimal(e) / 1000)
check("B", "re-coded step rule equals the frozen ev(), exact arithmetic, including both sides of window edges", bad == 0, f"{len(starts)} steps, {dict(seen)}")
fz = subprocess.run([sys.executable, "-I", "-B", "ac14_eval2.py", "1", "--json", "raw_samples_pub.json"], cwd=PUB, capture_output=True, text=True).stdout
rows = re.findall(r"non-healthy steps \d+-(\d+) \| alignments within limit +(\d+)/15 \| outage steps (\d+), healthy (\d+) \| relapses (\d+) \| no-recovery (\d+) \| (\w+)", fz)
mine = {i: evaluate(RAW[i], i, 0) for i in IDS}
check("B", "frozen ac14_eval2.py, run unchanged, equals the evaluator at offset 0 for all 12 restarts", [(int(a), int(b), int(c), int(d), int(e), int(f), v) for a, b, c, d, e, f, v in rows] == [(o.worst, o.within, len(outage_starts(i)), o.outage_healthy, o.relapse, o.never, o.D60) for i, o in mine.items()])
check("B", "README figures at offset 0: 11 of 12, restart 11 fails at +0 and +1 s only, 768 outage steps", [i for i in IDS if mine[i].D60 == "FAIL"] == [11] and mine[11].within == 13 and sum(len(outage_starts(i)) for i in IDS) == 768)
sub = [(5, -2600, -900), (11, -1011, 266), (2, -1011, 104)]
for i, lo, hi in sub:
    cs = cells(RAW[i], i, lo, hi); val = {}; k = -1
    for t in range(lo, hi + 1):
        if k + 1 < len(cs) and cs[k + 1] == t: k += 1
        val[t] = evaluate(RAW[i], i, cs[k])
    check("B", f"cell method equals every whole ms, restart {i}", all(evaluate(RAW[i], i, t) == val[t] for t in val), f"[{lo}, {hi}], {len(cs)} cells")
g["S"] = {h: [(Fraction(x, 1000), v) for x, v in s.items()] for h, s in SIG.items()}; bad = 0
for _ in range(1500): e = Tx[rnd.randint(1, 12)] + 1000 * rnd.randint(-60, 60); t = Fraction(rnd.randint(-2 * 10 ** 6, 10 ** 5), 997); bad += g["ev"](Fraction(e, 1000) + t / 1000) != ALL.st(e + math.ceil(t))
check("B", "a real (non-integer) offset gives the result of the next whole ms above it", bad == 0, "1500 rational offsets")

# ================= C. band
umin = lambda d, c: min(d, c + 1)
A1 = {i: umin(*ev_["Received"][i - 1]) - Sx[i] for i in IDS}; A2 = {i: umin(*ev_["Starting"][i]) - Tx[i] for i in IDS}; DONE = {i: ev_["Shutdown"][i - 1][1] - Tx[i] for i in IDS}; SLEEP = {i: DONE[i] + OUTx[i] for i in IDS}
L = ev_["Starting"][0][1] - (UP + 1000); terms = [(v, f"A1 stop {i}", Sx[i]) for i, v in A1.items()] + [(v, f"A2 restart {i}", Tx[i]) for i, v in A2.items()]; U, Uname, _ = min(terms); second = sorted(terms)[1]
check("C", "band is [-1009, +102] ms exactly; upper limit from stop 9", (L, U, Uname) == (-1009, 102, "A1 stop 9"), f"next tightest: {second[1]} at {float(second[0])}")
check("C", "events are causally ordered in every restart at every band offset", all(DONE[i] < L and A2[i] >= U for i in IDS))
RES["band"] = {"lower": int(L), "upper": int(U), "upper_from": Uname, "A1": {i: float(v) for i, v in A1.items()}, "A2": {i: float(v) for i, v in A2.items()}, "c_done_minus_T": {i: float(v) for i, v in DONE.items()}, "with_sleep_assumption": {i: float(v) for i, v in SLEEP.items()}}
CAP = {i: math.ceil(A2[i]) + 1 for i in IDS}; SLK = 2
def sweep(sts, i, lo, hi): return {evaluate(s, i, t) for s in sts for t in cells(s, i, lo, hi)}
summ = lambda os_: {"D60": sorted({o.D60 for o in os_}), "worst": sorted({o.worst for o in os_}), "within": sorted({o.within for o in os_}), "relapse": sorted({o.relapse for o in os_}), "outage_healthy": sorted({o.outage_healthy for o in os_}), "never": sorted({o.never for o in os_})}
BASE = {i: sweep([RAW[i]], i, int(L), int(U)) for i in IDS}; RES["baseline"] = {i: summ(v) for i, v in BASE.items()}
check("C", "baseline: 11 of 12 pass with 15 of 15 alignments, no outage-healthy step or relapse", all(RES["baseline"][i] == {"D60": ["PASS"], "worst": [1], "within": [15], "relapse": [0], "outage_healthy": [0], "never": [0]} for i in IDS if i != 11))
check("C", "baseline: restart 11 fails at every band offset, worst 2, 12-13 within", RES["baseline"][11] == {"D60": ["FAIL"], "worst": [2], "within": [12, 13], "relapse": [0], "outage_healthy": [0], "never": [0]})

# ================= D. events and observed facts
gaps = [(STAMPS[k], STAMPS[k + 1], STAMPS[k + 1] - STAMPS[k] - 10000) for k in range(len(STAMPS) - 1)]; EVT = [q for q in gaps if abs(q[2]) >= 9]
check("D", "exactly three gaps deviate by 9 ms or more: +16, +10, +13 ms", [q[2] for q in EVT] == [16, 10, 13], f"largest other deviation {max(abs(q[2]) for q in gaps if q not in EVT)} ms")
owner = [max(i for i in IDS if Tx[i] < q[0]) for q in EVT]
check("D", "E1 and E2 lie after restart request 2 and E3 after 8, each before the next stop and outside every outage, at any band offset", owner == [2, 2, 8] and all(Tx[o] + U < q[0] and q[1] < Sx[o + 1] + L for o, q in zip(owner, EVT)))
ph = {x: x - STAMPS[0] - 10000 * k for k, x in enumerate(STAMPS)}
def level(t, w=5): k = sum(x <= t for x in STAMPS); return statistics.median([ph[x] for x in STAMPS[max(0, k - w):k + w]])
PH = {i: level(Tx[i]) - level(STAMPS[0]) for i in IDS}; early, late = statistics.median(list(ph.values())[:10]), statistics.median(list(ph.values())[-10:])
RES["phase"] = {"raw_range": [min(ph.values()), max(ph.values())], "at_request": PH, "last10_minus_first10": late - early}
b = read(LOGS + "/0000000000000121.timesync", "rb"); rec = []; p = 0
while p < len(b):
    if b[p:p + 2] == b"\xb0\xbb": num, den = struct.unpack_from("<II", b, p + 24); p += 48; hd = len(rec)
    else: tick, wall = struct.unpack_from("<Qq", b, p + 8); rec.append((hd, wall, wall - Fraction(tick * num, den))); p += 32
t0, t1 = UP * 10 ** 6, END * 10 ** 6; bef = [r for r in rec if r[1] < t0][-1]; aft = [r for r in rec if r[1] > t1][0]; net = float((aft[2] - bef[2]) / 10 ** 6)
check("D", "host records: no reading during the run; net host change over the bracket is -2.2 ms", bef[0] == aft[0] and not [r for r in rec if t0 <= r[1] <= t1] and round(net, 1) == -2.2, f"bracket starts {(t0 - bef[1]) / 6e10:.1f} min before UP and ends {(aft[1] - t1) / 6e10:.1f} min after END")
RES["host_net_change_ms"] = round(net, 3)

# ================= E. scenarios, re-derived. theta at instant t is theta_0 + C(t); every bound U_j holds at its own instant, L at UP
obs = [q[2] for q in EVT]; mid = [q[0] for q in EVT]
def band(i, box):                    # box: [min, max] of c per event. theta_i >= L + C_i ; theta_i <= U_j + C_i - C_j
    lo = L + sum(box[k][0] for k in range(3) if Tx[i] > mid[k]); ups = []
    for u, _, t in terms: ups.append(u + sum(((box[k][1] if Tx[i] > mid[k] else 0) if t <= mid[k] else (0 if Tx[i] > mid[k] else -box[k][0])) for k in range(3)))
    return lo, min(min(ups), A2[i])
def shifted(i, a): return Stream(lambda x: x + sum(a[k] for k in range(3) if x <= mid[k] < Tx[i]) - sum(a[k] for k in range(3) if Tx[i] < mid[k] < x), *near(i))
full = lambda k: range(obs[k] - 10, obs[k] + 11); z = (0, 0); obx = lambda ks, K=0: [(obs[k] - 10 - K, obs[k] + 10 + K) if k in ks else z for k in range(3)]
GR = {"1-2": (1, 2), "3-8": range(3, 9), "9-12": range(9, 13)}; SCN = {"P0": (), "P1": (0, 1, 2), "P2": (0,), "P3": (1,), "P4": (2,), "P5": (0, 1, 2), "P7a": (0, 1, 2), "P7b": (0, 1, 2)}; STR = {}
def streams(i, ks):                  # every whole-ms step size within +-10 ms for the events inside restart i
    own = [k for k in ks if owner[k] == i]; key = (i, tuple(own))
    if key not in STR: STR[key] = [shifted(i, [dict(zip(own, v)).get(k, 0) for k in range(3)]) for v in itertools.product(*[full(k) for k in own])] if own else [RAW[i]]
    return STR[key]
def pack(R, B, OB=None):
    return {"bands_tested_box": {g_: [float(min(B[i][0] for i in r)), float(max(B[i][1] for i in r))] for g_, r in GR.items()}, "bands_observed_sizes": OB, "restarts": {i: summ(v) for i, v in R.items()},
            "pass": [i for i in IDS if {o.D60 for o in R[i]} == {"PASS"}], "fail": [i for i in IDS if {o.D60 for o in R[i]} == {"FAIL"}], "both": [i for i in IDS if len({o.D60 for o in R[i]}) == 2], "new_outcomes": {i: sorted(map(list, R[i] - BASE[i])) for i in IDS if R[i] - BASE[i]}}
RES["scenarios"] = {}
rng = lambda B, i: (math.ceil(B[i][0]) - SLK, min(math.ceil(B[i][1]) + SLK, CAP[i]))
for nm, ks in SCN.items():
    K = {"P7a": 50, "P7b": 100}.get(nm, 0); box = [z] * 3 if nm in ("P0", "P1") else obx(ks, K); B = {i: band(i, box) for i in IDS}
    R = {i: sweep(streams(i, ks), i, *rng(B, i)) for i in IDS}; o = [(obs[k],) * 2 if k in ks and nm != "P1" else z for k in range(3)]
    RES["scenarios"][nm] = pack(R, B, {g_: [float(v) for v in band(r[0], o)] for g_, r in GR.items()} if nm[:2] != "P7" else None)
JIT = 9
def p6(js):                          # js: jitter allowance at the start of the run (0 = as in the original, JIT = symmetric)
    B = {}
    for i in IDS: B[i] = (L + Fraction(PH[i]) - JIT - js, min(min(u + Fraction(PH[i]) + JIT - (Fraction(level(t) - level(STAMPS[0])) - JIT) if t != Tx[i] else u for u, _, t in terms), A2[i]))
    return B
def onto_grid(i, r): return Stream(lambda x: STAMPS[0] + (x - STAMPS[0] - ph[x]) + r, *near(i))
GRID = {i: [onto_grid(i, r) for r in {math.floor(level(Tx[i])), math.ceil(level(Tx[i]))}] for i in IDS}
for nm, js in (("P6", 0), ("P6 symmetric jitter", JIT)): B = p6(js); RES["scenarios"][nm] = pack({i: sweep(GRID[i] + streams(i, (0, 1, 2)), i, *rng(B, i)) for i in IDS}, B)
SC = RES["scenarios"]; NINE = ["P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7a", "P7b"]
check("E", "restart 11 fails (worst 2, 12-13 within) at every offset of all nine scenarios", all(SC[n]["restarts"][11]["D60"] == ["FAIL"] and SC[n]["restarts"][11]["worst"] == [2] and SC[n]["restarts"][11]["within"] == [12, 13] for n in NINE))
check("E", "P0 to P7a: no verdict or count outside the baseline", all(not SC[n]["new_outcomes"] for n in NINE[:-1]))
check("E", "P7b: only restart 5 changes; both verdicts occur, 14-15 within", SC["P7b"]["both"] == [5] and set(SC["P7b"]["new_outcomes"]) == {5} and SC["P7b"]["restarts"][5]["within"] == [14, 15])
check("E", "P6 with jitter also allowed at the start of the run: still no change", not SC["P6 symmetric jitter"]["new_outcomes"])
check("E", "P1 in the wall frame (stamps unmoved) gives the same results as in the real frame", all(not (sweep([RAW[i]], i, int(L) - SLK, int(U) + SLK) - BASE[i]) for i in (2, 8)))

# ================= F. restart 5 and the 159 ms threshold; free variation of V - H
LOW, HIGH = int(L) - SLK, int(U) + SLK
def outcomes_in(st, i, lo, hi): cs = cells(st, i, lo, hi); return [(t, (cs[k + 1] - 1 if k + 1 < len(cs) else hi), evaluate(st, i, t)) for k, t in enumerate(cs)]
def merge(v):
    m = []
    for a_, b_, o in v:
        if m and m[-1][2] == o.D60: m[-1][1] = b_
        else: m.append([a_, b_, o.D60])
    return m
R5 = merge(outcomes_in(RAW[5], 5, math.ceil(DONE[5]) - SLK, CAP[5])); near5 = [q for q in R5 if q[1] >= -6000]
RES["restart5_verdict_by_offset_ms_above_-6s"] = near5; first5 = max(q[1] for q in R5 if q[2] == "FAIL")
check("F", "restart 5: first failing offset below the band is -1170 ms; -1169 passes", first5 == -1170 and evaluate(RAW[5], 5, -1169).D60 == "PASS")
check("F", "restart 5 fails at every offset from -1205 (P7b lowest) to -1170", all(q[2] == "FAIL" for q in merge(outcomes_in(RAW[5], 5, -1205, -1170))))
o = evaluate(RAW[5], 5, -1170); fails = [p_ for p_ in range(15) if RAW[5].st(Tx[5] + 1000 * p_ + 15000 - 1170) != "R6"]; RES["restart5_failure_mechanism"] = {"outcome": o._asdict(), "alignments": fails, "second_step_code": [RAW[5].st(Tx[5] + 1000 * p_ + 15000 - 1170) for p_ in fails]}
RES["threshold"] = {"first_failing_offset": first5, "from_exact_lower_limit": int(L) - first5, "from_limit_with_2ms_allowance": LOW - first5}
check("F", "159 ms = distance from the limit with the 2 ms rounding allowance; the exact distance is 161 ms", RES["threshold"]["from_limit_with_2ms_allowance"] == 159 and RES["threshold"]["from_exact_lower_limit"] == 161)
check("F", "restart 5 passes at every offset from -1169 up to its causal upper limit, so only a FALL of V - H can make it fail", {q[2] for q in merge(outcomes_in(RAW[5], 5, -1169, CAP[5]))} == {"PASS"})
DMAX = 2000
def tail_margin(i): return NX[i] - Tx[i] - 75000
def healthy_runs(st, lo, hi):          # maximal closed integer intervals of step starts whose state is R6
    ys = sorted({lo} | {y + 1 for x in st.x for y in (x + 20000, x, x - 15000) if lo <= y < hi}); runs = []
    for k, y in enumerate(ys):
        e = ys[k + 1] - 1 if k + 1 < len(ys) else hi
        if st.st(y) == "R6": runs.append([y, e]) if not runs or runs[-1][1] != y - 1 else runs[-1].__setitem__(1, e)
    return runs
def free(i, extra, sleep=False, only=None):     # smallest D with a result outside the baseline. theta in [LOW - D, HIGH + D], capped; stop and loop end moved by up to D + extra
    lo_all = max(LOW - DMAX, math.ceil(SLEEP[i]) - SLK) if sleep else LOW - DMAX; hi_all = min(HIGH + DMAX, CAP[i]); best = {}
    sts = [RAW[i]] + GRID[i] + ([shifted(i, [p_, q_, 0]) for p_ in (6, 11, 16, 21, 26) for q_ in (0, 5, 10, 15, 20)] if i == 2 else [shifted(i, [0, 0, q_]) for q_ in full(2)] if i == 8 else [])
    if only is not None: sts = only
    def note(k, D, why):
        if D <= DMAX and (k not in best or D < best[k][0]): best[k] = [D, why]
    v0 = next(iter(BASE[i])).D60; bs = {q[:6] for q in BASE[i]}
    for st in sts:
        for r in range(0, max(0, DMAX + extra - tail_margin(i)) + 1000, 1000):          # loop end earlier by up to r ms: classes change at whole seconds
            r_ = max(0, r - 999) if r else 0; need = 0 if r == 0 else tail_margin(i) + r_ - extra
            for a_, b_, q in [(x, y, evaluate(st, i, x, dN=-(tail_margin(i) + r_) if r else 0, outage=False)) for x, y, _ in outcomes_in(st, i, lo_all, hi_all)]:
                D = max(need, LOW - b_ if b_ < LOW else a_ - HIGH if a_ > HIGH else 0, 0); t = b_ if b_ < LOW else a_
                if q.D60 != v0: note("verdict", D, f"offset {t}")
                if q[:6] not in bs: note("count", D, f"offset {t}")
        # outage: a healthy step starting at VM time y needs  S + 12000 - (D + extra) + t <= y <= T - 15000 + t  for some offset t. Exact, by R6 intervals of y
        for p_, q_ in healthy_runs(st, Sx[i] - 12000, Tx[i] + 15000):
            for t in range(max(lo_all, p_ - Tx[i] + 15000), hi_all + 1):
                D = max(LOW - t, t - HIGH, Sx[i] + 12000 + t - q_ - extra, 0); note("count", D, "healthy outage step")
                if v0 == "PASS": note("verdict", D, "healthy outage step")
    return best
FREE = {str(sl): {x: {i: free(i, x, sl) for i in IDS} for x in (5, 60)} for sl in (False, True)}
RES["free_variation"] = {"D_max": DMAX, "no_extra_assumption": FREE["False"][5], "stop_moves_D_plus_60": FREE["False"][60], "with_sleep_assumption": FREE["True"][5], "with_sleep_stop_moves_D_plus_60": FREE["True"][60]}
f0 = FREE["False"][5]; verd = {i: v["verdict"][0] for i, v in f0.items() if "verdict" in v}
BYS = {i: {"recorded stamps": free(i, 5, only=[RAW[i]]), **{f"10 s grid, phase rounded {'down' if r == math.floor(level(Tx[i])) else 'up'}": free(i, 5, only=[onto_grid(i, r)]) for r in sorted({math.floor(level(Tx[i])), math.ceil(level(Tx[i]))})}} for i in (3, 5, 11)}; RES["smallest_D_by_sample_model"] = BYS
check("F", "free variation: only restarts 5 and 3 change verdict up to 2000 ms; with recorded stamps at 159 and 1877 ms", set(verd) == {5, 3} and [BYS[i]["recorded stamps"]["verdict"][0] for i in (5, 3)] == [159, 1877], verd)
check("F", "free variation: restart 11 keeps its verdict; with recorded stamps its count first reaches 14 at offset 175 (71 ms)", "verdict" not in f0[11] and BYS[11]["recorded stamps"]["count"] == [71, "offset 175"] and evaluate(RAW[11], 11, 175).within == 14 and evaluate(RAW[11], 11, 174).within == 13, BYS[11])
check("F", "same thresholds if stop and loop end may move 60 ms more than V - H (H - M is not bounded by D)", {i: v.get("verdict", [None])[0] for i, v in FREE["False"][60].items()} == {i: v.get("verdict", [None])[0] for i, v in f0.items()})
check("F", "with the sleep assumption: no verdict changes up to 2000 ms", not any("verdict" in v for x in (5, 60) for v in FREE["True"][x].values()))

# adversarial version in the WALL frame: every sample has its own V - H, anywhere in a window [w, w + D] compatible with the band
def options(i, e, w, D):             # set of possible states of the step whose host-clock start is e
    pts = [x for x in RAW[i].x if e - 20000 <= x - w and x - w - D < e + 15000]; amb = [x for x in pts if any((x - w >= q) != (x - w - D >= q) for q in (e - 20000, e, e + 15000))]; res = set()
    for ch in itertools.product((0, D), repeat=len(amb)):
        mv = dict(zip(amb, ch)); sig = {h: {x - w - mv.get(x, 0): SIG[h][x] for x in pts if x in SIG[h]} for h in SIG}; res.add(state(sig, e) == "R6")
    return res
def guaranteed(i, D):
    """True if the baseline verdict holds for every assignment. PASS <=> every counted step after the first of each alignment is healthy
    (at limit 1) and no outage step is; FAIL is guaranteed if one alignment has two leading steps that can never be healthy."""
    st = RAW[i]; lo, hi = LOW - D, HIGH; ws = sorted({w for c in cells(st, i, lo, hi + D + 1000) for w in (c, c - D) if lo <= w <= hi} | {lo}); end = min(NX[i], Tx[i] + 75000)
    for w in ws:
        if i == 11:
            if not any(True not in options(i, Tx[i] + 1000 * p_, w, D) and True not in options(i, Tx[i] + 1000 * p_ + 15000, w, D) for p_ in range(15)): return False
            continue
        for p_ in range(15):
            e = Tx[i] + 1000 * p_ + 15000
            while e + 15000 <= end:
                if False in options(i, e, w, D): return False
                e += 15000
        if any(True in options(i, e, w, D) for e in outage_starts(i)): return False
    return True
ADV = {}
for i in IDS:
    if guaranteed(i, DMAX): ADV[i] = None; continue
    p_, q_ = 0, DMAX
    while q_ - p_ > 1: m = (p_ + q_) // 2; p_, q_ = (m, q_) if guaranteed(i, m) else (p_, m)
    ADV[i] = p_
RES["adversarial_wall_frame_guaranteed_up_to_ms"] = ADV
check("F", "wall frame, every sample free: restart 5 is guaranteed up to 158 ms, so 159 ms is not an artefact of the original's frame", ADV[5] == 158, ADV)
def one_step(i, D, want):            # constructive: V - H changes once, by +D or -D, between two samples. The bound at the next stop is not checked: V - H would have to come back before it
    st = RAW[i]; xs = [x for x in st.x if Tx[i] - 25000 < x < Tx[i] + 80000]
    for cut in xs:
        for sg in (D, -D):
            s2 = Stream(lambda x: x - (sg if x >= cut else 0), *near(i))
            for t in cells(s2, i, LOW - max(0, D), HIGH):
                if min(t, t + sg) < LOW - D or max(t, t + sg) > HIGH + D or not (max(t, t + sg) >= LOW and min(t, t + sg) <= HIGH): continue
                if (t if cut > Tx[i] else t + sg) > CAP[i]: continue          # causal upper limit at the restart request
                if evaluate(s2, i, t).D60 == want: return {"D": D, "step": sg, "seconds_after_request": round((cut - Tx[i]) / 1000, 1), "offset_before": t}
    return None
hit = None
for D in range((ADV[11] or DMAX) + 1, DMAX + 1, 25):
    hit = one_step(11, D, "PASS")
    if hit: break
if hit:
    for D in range(max(ADV[11] + 1, hit["D"] - 25), hit["D"] + 1):
        q = one_step(11, D, "PASS")
        if q: hit = q; break
RES["restart11_wall_frame_counterexample"] = hit

# ================= G. restart 11 and D58; the range that is and is not excluded
lo11, hi11 = math.ceil(DONE[11]) - SLK, CAP[11]; T = Tx[11]
def fixed(st, i, lo, hi): return all(st.st(T + t) != "R6" and st.st(T + 15000 + t) != "R6" for t in cells(st, i, lo, hi))
check("G", "restart 11: steps T and T + 15 s are both non-healthy at every offset in [-90172, 266] (recorded and grid stamps)", (lo11, hi11) == (-90172, 266) and all(fixed(s, 11, lo11, hi11) for s in [Stream(None, T - 130000, T + 130000)] + [Stream(lambda x, r=r: x - ph[x] + r, T - 130000, T + 130000) for r in {math.floor(level(T)), math.ceil(level(T))}]))
FAR = Stream(None, T - 260000, T + 200000); far = merge(outcomes_in(FAR, 11, -160000, 60000)); RES["restart11_verdict_by_offset_ms"] = far
w = [t for t in cells(FAR, 11, -160000, 60000) if FAR.st(T + t) != "R6" and FAR.st(T + 15000 + t) != "R6"]
passes = [q for q in far if q[2] == "PASS"]
check("G", "restart 11 passes at -158826 ms and just below, and fails above, as rev5.5 sec. 7 states", any(q[1] == -158826 for q in passes) and evaluate(FAR, 11, -158825).D60 == "FAIL", passes)
up = [q[0] for q in passes if q[0] > 266]; RES["restart11_first_passing_offset_above_range"] = min(up) if up else None
hi_first = {}
for i in IDS:
    if i == 11: continue
    st = Stream(None, Tx[i] - 260000, NX[i] + 60000); hi_first[i] = max((q[1] for q in merge(outcomes_in(st, i, math.ceil(DONE[i]) - SLK, CAP[i])) if q[2] == "FAIL"), default=None)
RES["passing_restarts_highest_failing_offset"] = hi_first
check("G", "each of the 11 passes has a failing offset inside its causal range, highest between -1170 and -11928", None not in hi_first.values() and max(hi_first.values()) == -1170 and min(hi_first.values()) == -11928, hi_first)
check("G", "with the sleep assumption all 11 pass and restart 11 fails with 13-14 within, over each restart's own range", all({q.D60 for q in sweep([RAW[i]] + GRID[i], i, math.ceil(SLEEP[i]) - SLK, CAP[i])} == {"PASS"} for i in hi_first) and summ(sweep([RAW[11]] + GRID[11], 11, math.ceil(SLEEP[11]) - SLK, CAP[11]))["within"] == [13, 14])
late11 = (T - EVT[2][1]) / 1000; check("G", "last event is 474 s before restart request 11", round(late11) == 474, late11)

# mutation tests: would this evaluator notice a wrong sign or a wrong window edge?
def first_fail_with(fn): return next((t for t in range(-1000, -1400, -1) if fn(t)), None)
def closed_state(sig, s): return state({h: {x - 1: v for x, v in q.items()} for h, q in sig.items()}, s)      # (lo, hi] instead of [lo, hi)
mut = first_fail_with(lambda t: any(closed_state(RAW[5].sig, Tx[5] + 1000 * p_ + 15000 * k + t) != "R6" for p_ in range(15) for k in range(1, 5) if 1000 * p_ + 15000 * k + 15000 <= 75000))
check("G", "mutation: windows (lo, hi] would move restart 5's threshold by 1 ms, and are detected", mut == -1171, mut)
sg = {i: {evaluate(RAW[i], i, -t).D60 for t in cells(RAW[i], i, int(L), int(U))} for i in IDS}
check("G", "mutation: the opposite sign of the offset changes results, and is detected", any(sg[i] != {q.D60 for q in BASE[i]} or {evaluate(RAW[i], i, -t) for t in (int(L), int(U))} - BASE[i] for i in IDS))

# ================= H. comparison with the original (opened only now)
OD = LOGS + "/public-api-vw-analysis/"; J = json.loads(read(OD + "public_api_vw.json")); names = dict(zip(NINE, J["scenarios"])); cmp_n = 0
def same(name, a_, b_): check("H", name, a_ == b_, "" if a_ == b_ else f"independent {a_} | original {b_}")
same("band", [float(L), float(U)], J["baseline"]["band_ms"]); keys = ("D60", "worst", "within")
same("baseline outcomes, 12 restarts", {str(i): {k: RES["baseline"][i][k] for k in keys} for i in IDS}, {i: {k: v[k] for k in keys} for i, v in J["baseline"]["restarts"].items()})
for n in NINE:
    e, m = J["scenarios"][names[n]], SC[n]
    same(f"{n}: outcomes, 12 restarts", {str(i): {k: m["restarts"][i][k] for k in keys + ("relapse",)} for i in IDS}, {i: {k: v[k] for k in keys + ("relapse",)} for i, v in e["restarts"].items()})
    same(f"{n}: offset ranges at the tested box", list(m["bands_tested_box"].values()), list(e["V_minus_H_at_request_ms"].values()))
    if e.get("band_at_observed_steps_ms"): same(f"{n}: ranges at the observed step sizes", list(m["bands_observed_sizes"].values()), list(e["band_at_observed_steps_ms"].values()))
    same(f"{n}: pass, fail and mixed lists", [m["pass"], m["fail"], m["both"]], [e["pass"], e["fail"], e["both"]])
def loose(i, C, eq):                 # upper limit if C_i and C_j are treated as unrelated intervals; eq: as fully related when the two intervals happen to be equal
    ci = C(Tx[i]); return float(min(min(u + (0 if eq and C(t) == ci else ci[1] - C(t)[0]) for u, _, t in terms), A2[i]))
c5 = lambda t: tuple(sum(obx((0, 1, 2))[k][m] for k in range(3) if t > mid[k]) for m in (0, 1)); c6 = lambda t: (level(t) - level(STAMPS[0]) - JIT, level(t) - level(STAMPS[0]) + JIT)
check("H", "cause of the P5 range difference: the original treats step sizes shared by two instants as unrelated. That reproduces its 110", max(loose(i, c5, True) for i in GR["3-8"]) == 110)
check("H", "cause of the P6 range difference: the original drops the jitter allowance when two phases are equal. That reproduces its 122.5; without it 127", (max(loose(i, c6, True) for i in GR["9-12"]), max(loose(i, c6, False) for i in GR["9-12"])) == (122.5, 127.0))
FV = J["free_V_minus_H"]
for lab, mine_, orig in (("no extra assumption", FREE["False"][5], FV["no_extra_assumption"]), ("sleep assumption", FREE["True"][5], FV["with_sleep_assumption"])): same(f"free variation, {lab}: smallest D, verdict and count, 12 restarts", {str(i): {k: v[k][0] for k in sorted(v)} for i, v in mine_.items()}, {i: {k: v[k][0] for k in sorted(v)} for i, v in orig.items()})
ob = J["own_bounds"]
same("own bounds, 12 restarts", {str(i): [float(A2[i]), float(DONE[i]), float(SLEEP[i])] for i in IDS}, {i: list(v.values()) for i, v in ob["restarts"].items()})
same("highest failing offset of the 11 passes", {str(i): v for i, v in hi_first.items()}, ob["highest_offset_at_which_a_passing_restart_fails_ms"])
same("restart 11 tested offsets", [lo11, hi11], ob["restart11"]["offsets_tested_ms"])
same("events", [[q[0], q[1], q[2]] for q in EVT], [[*v["gap"], v["observed_step"]] for v in J["events"].values()])
same("phase at each request", {str(i): float(v) for i, v in PH.items()}, J["phase"]["at_T"]); same("largest difference between requests, sleep assumption", float(max(A2.values()) - min(SLEEP.values())), J["largest_difference_between_requests_with_sleep_assumption_ms"])
# statements of the original report, tested literally
rep = read(OD + "PUBLIC_API_VW_ANALYSIS.md")
three = {n: len({tuple(v) for v in SC[n]["bands_observed_sizes"].values()}) for n in ("P2", "P3", "P4", "P5")}; RES["distinct_ranges"] = three
check("I", "report sec. 5: 'In every other scenario the single band becomes three ranges'", "becomes three ranges" in rep and all(v == 3 for v in three.values()), three)
check("I", "report sec. 8: 159 ms 'is the distance from the lower band limit to an offset at which restart 5 fails'", int(L) - first5 == 159, f"from the lower limit -1009 it is {int(L) - first5}; from -1011, after the 2 ms allowance, 159")
check("I", "report sec. 6: V - H variation covering 'steps, drift and any mix' cannot change restart 11 up to 2000 ms, also in the wall frame", hit is None and ADV[11] is None, f"guaranteed to {ADV[11]} ms; counterexample {hit}")
check("I", "report sec. 6: stop and next stop move 'by up to D' (tested as D + 5 ms). True for every host change that fits the scrape phase", max(ph.values()) - min(ph.values()) <= 5, "in P1 D = 0 while the stop's clock moves. D limits V - H, not H - M. With V - M taken from the scrape phase (range 56 ms) the limit is D + 56 ms; tested with 60 ms: no result changes")
check("I", "report sec. 7: the assumptions listed for restart 11's failure include every one of rev5.5 V1-V7", "between shutdown and restart" in rep and "dockerd" in rep, "V1 (one VM clock), V3 (no backward step from T to the start line's Docker stamp), V5 and V6 are not listed")
check("I", "report sec. 5: the lower limits of P6 allow the 9 ms jitter at the start of the run as well", [v[0] for v in J["scenarios"][names["P6"]]["V_minus_H_at_request_ms"].values()] == [v[0] for v in SC["P6 symmetric jitter"]["bands_tested_box"].values()], f"it does not: lower limits would be 9 ms lower ({[v[0] for v in SC['P6 symmetric jitter']['bands_tested_box'].values()]}); no result changes")

RES["checks"] = CHECKS; tot = collections.Counter((c["section"], c["pass"]) for c in CHECKS); RES["summary"] = {"total": len(CHECKS), "passed": sum(c["pass"] for c in CHECKS), "failed": sum(not c["pass"] for c in CHECKS), "by_section": {s: [tot[s, True], tot[s, False]] for s in "ABCDEFGHI"}}
with open(os.path.expanduser(arg.out), "x") as f: json.dump(RES, f, indent=1, default=float); f.write("\n")
for k in ("band", "phase", "host_net_change_ms", "threshold", "restart5_verdict_by_offset_ms_above_-6s", "restart5_failure_mechanism", "smallest_D_by_sample_model", "free_variation", "adversarial_wall_frame_guaranteed_up_to_ms", "restart11_wall_frame_counterexample", "restart11_verdict_by_offset_ms", "restart11_first_passing_offset_above_range", "summary"): print(k, json.dumps(RES[k], default=float))
for n, v in SC.items(): print("scenario", n, json.dumps({k: v[k] for k in ("bands_tested_box", "bands_observed_sizes", "pass", "fail", "both", "new_outcomes")}), "| restart 11", json.dumps(v["restarts"][11]))
