"""Monte-Carlo check of the R2 inequalities under positive and negative host wall-clock jumps (no Docker, no experiment).
Model (real time t; monotonic M(t) = t; host wall W(t) = t + h(t), h piecewise constant with random steps of +-0..150 ms
at random instants, any number 0..3, anywhere in [S - 5 s, OK + 5 s]).
VM clock: Assumption V-M (VM realtime has a constant offset to host monotonic over the restart): V(t) = t + h_T + phi.
Target: phi (= theta at instant T). Collector stamps c = floor_ms(V(event)); Docker stamps d = V(event) + delay (0.05-3 ms).
Formulations checked for containment of the true phi:
  F1  monotonic-referenced host instants X^ = M_X + h_T (exact readings; no margin)
  F2  raw wall stamps with eps = max over sampled X in {S,R,OK} of |h_X - h_T|: upper bounds +eps, lower bounds -eps
  F2s raw wall stamps with signed J = h_T - h_S added to uppers and subtracted from lowers (the ambiguous rev3 reading)
  F0  raw wall stamps, no margin
Also run under Assumption V-W (VM realtime tracks host WALL: V(t) = W(t) + theta) to show what is and is not provable."""
import json, math, random
MS = 1e-3
def floor_ms(x): return math.floor(x / MS) * MS
def run(model, n, seed):
    rng = random.Random(seed); fails = {k: 0 for k in ("F1", "F2", "F2s", "F0")}; neg_cases = pos_cases = 0
    for _ in range(n):
        tS = 100.0; tsig = tS + rng.uniform(0.02, 0.2); tdone = tsig + rng.uniform(0.0005, 0.005); tR = tdone + rng.uniform(0.01, 0.3)
        tT = tR + rng.uniform(30, 150); tstart = tT + rng.uniform(0.05, 0.4); tgrpc = tstart + rng.uniform(0.0, 0.002)
        tacc = tgrpc + rng.uniform(0.0, 0.05); tOK = tacc + rng.uniform(0.0002, 0.01)
        steps = sorted((rng.uniform(tS - 5, tOK + 5), rng.choice((-1, 1)) * rng.uniform(0, 0.15)) for _ in range(rng.randint(0, 3)))
        h0 = rng.uniform(-1, 1)
        def h(t): return h0 + sum(s for at, s in steps if at <= t)
        W = lambda t: t + h(t)
        phi = rng.uniform(-0.3, 0.3); hT = h(tT)
        V = (lambda t: t + hT + phi) if model == "V-M" else (lambda t: W(t) + phi)
        truth = phi if model == "V-M" else phi            # under V-W, theta is constant and equals phi; compare with it
        d = lambda t: V(t) + rng.uniform(0.00005, 0.003); c = lambda t: floor_ms(V(t))
        sig_u = min(d(tsig), c(tsig) + MS); start_u = min(d(tstart), c(tstart) + MS); done_l = c(tdone); grpc_l = c(tgrpc)
        S, R, T, WOK = W(tS), W(tR), W(tT), W(tOK)                   # raw wall stamps
        Sh, Rh, Th, OKh = tS + hT, tR + hT, tT + hT, tOK + hT        # monotonic readings + h_T
        hS, hR, hOK = h(tS), h(tR), h(tOK)
        eps = max(abs(hS - hT), abs(hR - hT), abs(hOK - hT)); J = hT - hS
        neg_cases += any(s < 0 for _, s in steps); pos_cases += any(s > 0 for _, s in steps)
        forms = {"F1": (max(done_l - Rh, grpc_l - OKh), min(sig_u - Sh, start_u - Th)),
                 "F2": (max(done_l - R, grpc_l - WOK) - eps, min(sig_u - S, start_u - T) + eps),
                 "F2s": (max(done_l - R, grpc_l - WOK) - J, min(sig_u - S, start_u - T) + J),
                 "F0": (max(done_l - R, grpc_l - WOK), min(sig_u - S, start_u - T))}
        for k, (lo, hi) in forms.items():
            fails[k] += not (lo - 1e-12 <= truth <= hi + 1e-12)
    return {"model": model, "cases": n, "with_negative_step": neg_cases, "with_positive_step": pos_cases, "true_offset_outside_bounds": fails}
res = [run("V-M", 200000, 1), run("V-W", 200000, 2)]
json.dump(res, open("@SCRATCHPAD@/tb/out/r2_jump_verification.json", "x"), indent=1)
for r in res: print(json.dumps(r))
