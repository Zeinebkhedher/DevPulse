"""rev5.5 R1 logic check (documentation review only): synthetic clocks and samples, exact integer arithmetic (ms), fixed seed.
No evidence, evaluator, Docker or experiment. A clock C (H under V-W, V under V-M) maps real time t (ms on M) to a reading.
Window [a, b) on readings; real interval I = [t_a, t_b] with C(t) = C(t_T) + (t - t_T) on I (constancy assumption).
Claims checked:
 K1 (rev5.4 H7 is tautological): for every C, "no sample outside the preimage P = {t: a <= C(t) < b} has a reading in [a, b)".
 K2 (preimage form insufficient): there exist C, samples with h constant on P, the window empty by reading, yet a sample in I.
 K3 (emptiness): constancy on I  =>  samples in I are a subset of samples with readings in [a, b).
 K4 (presence): constancy on I + exclusion (no sample outside I has a reading in [a, b))  =>  the two sample sets are equal.
 K5 (exclusion needed): there exist C constant on I with a sample outside I whose reading lies in [a, b).
 K6 (rule consequence): with the R2/R3 rules of ac14_eval.py:16-21 restricted to H1/H2, if a step is non-healthy on a sample set
    because a window is EMPTY, it is non-healthy on every subset; a presence-based non-healthy result (H1 value 0) need not be."""
import random
rng = random.Random(20261218)
def clock(n_jumps, span, c0):
    """piecewise: C(t) = t + c0 + sum of jumps applied after random instants (forward or backward), arbitrary outside I"""
    cuts = sorted(rng.randrange(0, span) for _ in range(n_jumps)); js = [rng.choice([-1, 1]) * rng.randrange(1, 90000) for _ in cuts]
    return lambda t: t + c0 + sum(j for c, j in zip(cuts, js) if t >= c)
ok = {k: True for k in ("K1", "K3", "K4")}; found = {"K2": None, "K5": None}
for trial in range(20000):
    span = 600000; tT = rng.randrange(100000, 500000); c0 = rng.randrange(-5000, 5000)
    base = clock(rng.randrange(0, 4), span, c0)
    a_off, b_off = -20000, 30000; a, b = base(tT) + a_off, base(tT) + b_off
    I = (tT + a_off, tT + b_off)
    C = lambda t, base=base, tT=tT: (base(tT) + (t - tT)) if I[0] <= t <= I[1] else base(t)   # constancy on I enforced
    samples = sorted(rng.sample(range(span), 60))
    P = [t for t in samples if a <= C(t) < b]
    inI = [t for t in samples if I[0] <= t < I[1]]
    # K1: tautology of the preimage form
    if any(a <= C(t) < b for t in samples if t not in P): ok["K1"] = False
    # K3
    if not set(inI) <= set(P): ok["K3"] = False
    # K4
    excl = not any(a <= C(t) < b for t in samples if not (I[0] <= t < I[1]))
    if excl and set(inI) != set(P): ok["K4"] = False
    if not excl and found["K5"] is None: found["K5"] = (trial, [t for t in samples if not (I[0] <= t < I[1]) and a <= C(t) < b][:1])
# K2: explicit excursion construction (h constant on the preimage, but not on I)
c = 0; a, b = 1000, 51000               # window on readings; t_T = 21000; I = [1000, 51000]
G = (20000, 30000)                      # excursion: reading jumps +100 s, returns at 30 000
Cx = lambda t: t + c + (100000 if G[0] <= t < G[1] else 0)
samp = [25000]                          # a scrape inside the gap
P = [t for t in samp if a <= Cx(t) < b]; inI = [t for t in samp if 1000 <= t < 51000]
h_const_on_P = all(Cx(t) - t == c for t in range(a, b) if a <= Cx(t) < b)
found["K2"] = (h_const_on_P, P, inI) if h_const_on_P and not P and inI else None
# K6: R2/R3 rule restricted to H1/H2 (ac14_eval.py:17-24), random sets and subsets
def ev(h1, h2, s, D=15000):
    w = [v for t, v in h1 if s <= t < s + D]
    if not w or any(v == 0 for v in w): return "R2"
    bb = [(t, v) for t, v in h2 if s - 20000 <= t < s]; st = [(t, v) for t, v in h2 if s <= t < s + D]
    if not bb or not st: return "R3"
    inc, prev = 0, bb[-1][1]
    for _, v in st: inc += v - prev if v >= prev else v; prev = v
    return "R3" if inc == 0 else "R6"
k6, k6_counter = True, None
for _ in range(20000):
    s = 20000
    h1 = sorted((t, rng.choice([0, 1, 1, 1])) for t in rng.sample(range(0, 40000, 1000), rng.randrange(0, 4)))
    h2 = sorted((t, v) for t, v in zip(sorted(rng.sample(range(0, 40000, 1000), rng.randrange(0, 5))), sorted(rng.sample(range(0, 50), 5))))
    empty_based = (not [1 for t, _ in h1 if s <= t < s + 15000]) or (not [1 for t, _ in h2 if s - 20000 <= t < s]) or (not [1 for t, _ in h2 if s <= t < s + 15000])
    sub1 = [x for x in h1 if rng.random() < 0.6]; sub2 = [x for x in h2 if rng.random() < 0.6]
    if empty_based and ev(h1, h2, s) != "R6" and ev(sub1, sub2, s) == "R6": k6 = False
    if k6_counter is None and not empty_based and ev(h1, h2, s) == "R2" and ev(sub1, h2, s) == "R6": k6_counter = (h1, sub1)
print("K1 preimage-form exclusion holds for every clock (tautology):", ok["K1"])
print("K2 counterexample (h constant on preimage; window empty by reading; sample in real interval):", found["K2"])
print("K3 constancy on I => real-interval samples subset of window samples:", ok["K3"])
print("K4 constancy on I + exclusion => equality:", ok["K4"])
print("K5 exclusion is not implied by constancy on I (example trial, sample):", found["K5"])
print("K6 empty-window non-healthy preserved on subsets:", k6, "| presence-based counterexample (H1 with a 0 dropped -> R6):", k6_counter is not None)
