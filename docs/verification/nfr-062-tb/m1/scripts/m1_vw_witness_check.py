"""M1: standalone verifier of the v8b (d) T-anchored VW witness on M1's widened VW range (offline; read-only; writes one new JSON).

What it establishes (each check is recorded in the output with its kind; exit 0 only if every check passes, 1 otherwise, 2 on error):
  C1 inputs        MANIFEST.tsv matches its hash recorded in rev5.5; the evidence files used match MANIFEST.tsv; audit_points_v8b.json
                   matches its historical SHA-256. The verifier's own SHA-256 is recorded in the output.
  C2 lattice/src   every sample stamp, S and T is a whole number of ms; the archived ac14_eval.py / ac14_eval2.py contain, verbatim,
                   the window and loop rules the arguments below rely on (source-structural check).
  C3 bounds        Collector start/signal counts and order asserted per run (see EXPECT_EVENTS; a run that fails is skipped and fails C3);
                   L = c_start,0 - (UP + 1), A1_i, A2_i, U = min_i min(A1_i, A2_i) recomputed from the logs; [L, U] must equal the
                   v8b (d) band exactly; widened domain [L - 1 ms, min(U + 2 ms, A2_i)] and its binding term.
  C4 enumeration   every 1 ms cell (k - 1, k] meeting the domain has an evaluated point inside the domain (top, or the exact upper
                   end where the top lies outside); midpoints and the exact points lo, hi, L, U are added; all three evaluators run
                   on every point, including the off-lattice upper end.
  C5 agreement     archived ev() in exact decimals == archived ev() in IEEE floats (FLT-H) == independent integer-ms evaluator.
  C6 witness sets  on [L, U] the three v8b (d) classes are asserted equal to the archived ones; on the widened domain the
                   "witness at every point" set must be unchanged.
  C7 W => D60 FAIL by case analysis over every loop end: the loop of the witnessing alignment depends on the loop end lim only
                   through the number n of steps it processes, n = 0 .. n_max; every n is evaluated. With W (first two steps
                   non-healthy): n = 0 or 1 leaves the alignment unrecovered (never >= 1), n >= 2 gives bad >= 2 > 1. A pass also
                   needs out_healthy == 0, so outage steps cannot turn the FAIL into a PASS. This covers every continuous
                   displacement of the outage windows (eps) and of nxt / END, because those enter only lim and out_healthy.
Kinds: exhaustive (finite enumeration), mathematical (implication; stated in the check), structural (source text), and inherited
assumptions (listed in the output, not checked here): eta < 0.5 ms and the rev5.5 VW band model (B0, band conditions, sec. 7.6 R2).
Why the cell enumeration is complete: for integer-ms samples x and integer-ms window edges a, b, a <= x - phi < b holds iff
ceil(a + 1000 phi) <= x < ceil(b + 1000 phi), i.e. W(phi) depends only on ceil(1000 phi), so W is constant on every cell (k - 1, k] ms.
The independent evaluator is written in that form; the midpoints are a redundant check of it.
Inputs are opened read-only; nothing in M1 is imported or exec'd; only the archived ac14_eval.py head is exec'd, unchanged, exactly as
ac14_eval2.py --json does (its line 11 replacement). Python 3.9 standard library only. The JSON holds no paths, times or versions.
Usage: python3 -I -B m1_vw_witness_check.py --evidence EVIDENCE_DIR --v8b PATH/audit_points_v8b.json --out NEW.json"""
import argparse, bisect, datetime as dt, hashlib, io, json, re, sys
from decimal import Decimal as D, ROUND_CEILING
ap = argparse.ArgumentParser(); ap.add_argument("--evidence", required=True); ap.add_argument("--v8b", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args(); EV = a.evidence.rstrip("/") + "/"
V8B_SHA256 = "3cecaf9b009c511e444d8fcc84d05f344b8c18e4febff5f56c92d315e39b2c69"   # recorded in T1 and rev5.5 sec. 7.4 (M1 PROVENANCE: G-H)
MANIFEST_SHA256 = "565511be7dc0aacdd77af2d3183bf4b7761352430ef1a0be130f5ad0125db4d1"   # evidence MANIFEST.tsv, recorded in rev5.5 lines 304 and 675
# Collector events per run: one "Starting otelcol..." before restart 1 plus one after each of the 12 restarts (13); one "Received signal
# from OS" per restart (12), sig[k] between start[k] and start[k+1]; base and bounded also log the final shutdown after the last start
# (a 13th signal, not used). A2_i uses start[i], A1_i uses sig[i-1], L uses start[0]; missing or duplicate events would shift these.
EXPECT_EVENTS = {"pub": (13, 12), "base": (13, 13), "bounded": (13, 13)}   # (starts, signals) in the archived logs
RUNS = {"pub": ("public-api-sdk-1.46.1/raw_samples_pub.json", "public-api-sdk-1.46.1/collector.log", "public-api-sdk-1.46.1/trials_pub.log"),
        "base": ("sdk-1.29.0-private-internals/raw_samples_base.json", "sdk-1.29.0-private-internals/container_logs/base_collector.log",
                 "sdk-1.29.0-private-internals/trials_base.log"),
        "bounded": ("sdk-1.29.0-private-internals/raw_samples_bounded.json", "sdk-1.29.0-private-internals/container_logs/bounded_collector.log",
                    "sdk-1.29.0-private-internals/trials_bounded.log")}
EVAL, EVAL2 = "public-api-sdk-1.46.1/ac14_eval.py", "public-api-sdk-1.46.1/ac14_eval2.py"
MS, K = D("0.001"), D(1000)
checks = []
def check(cid, kind, name, ok, detail=None):
    checks.append({"id": cid, "kind": kind, "name": name, "passed": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + f"{cid} [{kind}] {name}", flush=True)
def rd(rel):
    with open(EV + rel, "rb") as f: return f.read()
sha = lambda b: hashlib.sha256(b).hexdigest()
def ceil_ms(v): return int((v * K).to_integral_value(rounding=ROUND_CEILING))
def rfc(s):
    b, f = s.rstrip("Z").split("."); return D(int(dt.datetime.strptime(b, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())) + D("0." + f)
def main():
    out = {"inputs": {}, "runs": {}, "checks": checks,
           "inherited_assumptions": ["eta < 0.5 ms (conversion error of the recorded S, T), so |dT_i| <= 0.5 ms + eta < 1 ms",
                                     "rev5.5 VW band model: B0 and H non-decreasing on the band intervals (sec. 7.2); L exact (UP truncation covered by +1 s)",
                                     "the true upper band end exceeds U by at most 0.5 ms + eta (rev5.5 sec. 7.6 R2); phi_T <= A2_i is exact (A2_i is referenced to the recorded T)",
                                     "for the real-time reading of W: H-C and H-X on the witnessing interval I_ph (rev5.5 sec. 7.2)"],
           "not_verified": ["the value of eta", "the sec. 7.2 clock assumptions", "interpreters other than the one used"]}
    with open(__file__, "rb") as f: me = f.read()   # the verifier's own bytes (the JSON is a separate file: no circularity)
    out["verifier"] = {"file": "m1_vw_witness_check.py", "sha256": sha(me), "bytes": len(me)}
    # ---- C1 inputs
    mb = rd("MANIFEST.tsv"); out["inputs"]["MANIFEST.tsv"] = {"sha256": sha(mb), "bytes": len(mb), "expected_sha256": MANIFEST_SHA256}
    check("C1.0", "integrity", "evidence MANIFEST.tsv SHA-256 equals the hash recorded in rev5.5 (lines 304, 675)", sha(mb) == MANIFEST_SHA256,
          {"expected": MANIFEST_SHA256, "actual": sha(mb)})
    man = {r[0]: (int(r[1]), r[2]) for r in (l.rstrip("\n").split("\t") for l in mb.decode().splitlines()[1:])}
    used = [EVAL, EVAL2] + [p for v in RUNS.values() for p in v]; bad = []
    for p in used:
        b = rd(p); out["inputs"][p] = {"sha256": sha(b), "bytes": len(b)}
        if man.get(p) != (len(b), sha(b)): bad.append(p)
    check("C1.1", "integrity", f"{len(used)} evidence files used match MANIFEST.tsv", not bad, {"mismatch": bad})
    with open(a.v8b, "rb") as f: v8raw = f.read()
    out["inputs"]["audit_points_v8b.json"] = {"sha256": sha(v8raw), "bytes": len(v8raw)}
    check("C1.2", "integrity", "audit_points_v8b.json SHA-256 equals the historical record", sha(v8raw) == V8B_SHA256, {"sha256": sha(v8raw)})
    V8 = json.loads(v8raw.decode(), parse_float=D)["d"]
    # ---- C2 source structure (the rules the arguments use, verbatim in the archived code)
    src, src2 = rd(EVAL).decode(), rd(EVAL2).decode()
    ev_body = src[src.index("def ev(s):"):src.index("worst_all, fails, rows")]
    need1 = ["url, log = sys.argv[1], sys.argv[2]; D = 15", "win = lambda p, a, b: [(t, v) for t, v in p if a <= t < b]",
             'h1 = win(S["H1"], s, s + D)', "b, st = win(S[h], s - 20, s), win(S[h], s, s + D)"]
    need2 = ["s, bad, ok, first = t + ph, 0, False, None", "while s + D <= min(nxt, t + 75):", 'if r == "R6":', "elif ok: relapse += 1",
             "else: bad += 1", "s += D", "never += not ok; steps.append(bad)", "ok_n = sum(b <= limit for b in steps)",
             "passed = ok_n == D and never == 0 and relapse == 0 and out_healthy == 0", 'S = {h: _agg(_raw[h]) for h in SEL}']
    miss = [n for n in need1 if n not in src] + [n for n in need2 if n not in src2]
    check("C2.1", "structural", "archived ev() reads samples only through win() over [s, s+15) and [s-20, s); eval2 loop and pass rule as used in C7",
          not miss and ev_body.count("win(") == 3, {"missing": miss, "win_calls_in_ev": ev_body.count("win(")})
    HEAD = src[:src.index("worst_all, fails, rows")].replace("S = {h: raw(s) for h, s in SEL.items()}", "S = {h: _agg(_raw[h]) for h in SEL}")
    events, skipped = [], []
    lattice_bad = 0; band_ok, sets_ok, widened_ok, agree_all, cover_all, c7_all, hi3_all, trials_ok = True, True, True, True, True, True, True, True
    for run, (rs, cl, tl) in RUNS.items():
        raw = json.loads(rd(rs).decode(), parse_float=D); rawf = json.loads(rd(rs).decode())
        def archived(r, exact):   # ac14_eval.py head, unchanged, as ac14_eval2.py --json runs it
            num, val = (D, int) if exact else (float, float)
            def _agg(res):
                pts = {}
                for s_ in res:
                    for ts, v in s_["values"]: pts[num(ts)] = pts.get(num(ts), 0) + val(v)
                return sorted(pts.items())
            g = {"__name__": "x", "_agg": _agg, "_raw": r["series"], "open": lambda *x, **k: io.StringIO(r["log"]), "float": num}
            av = sys.argv; sys.argv = ["x", "-", "-"]
            try: exec(HEAD, g)
            finally: sys.argv = av
            return g
        gD, gF = archived(raw, True), archived(rawf, False)
        S0D, S0F = {h: list(v) for h, v in gD["S"].items()}, {h: list(v) for h, v in gF["S"].items()}
        trD, up = gD["trials"], gD["up"]
        tl_trials = [(int(o), D(s_), D(t_)) for o, s_, t_ in re.findall(r"TRIAL outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", rd(tl).decode())]
        trials_ok &= tl_trials == [(o, s_, t_) for o, s_, t_ in trD] and int(re.search(r"UP=(\d+)", rd(tl).decode()).group(1)) == up
        # independent evaluator (integer ms)
        ser = {}
        for h in ("H1", "H2", "H3", "H4"):
            pts = {}
            for se in raw["series"][h]:
                for t_, v in se["values"]:
                    k = D(t_) * K
                    if k != k.to_integral_value(): lattice_bad += 1
                    pts[int(k)] = pts.get(int(k), 0) + int(v)
            it = sorted(pts.items()); ser[h] = ([x for x, _ in it], [y for _, y in it])
        for _, s_, t_ in trD:
            lattice_bad += (s_ * K != (s_ * K).to_integral_value()) + (t_ * K != (t_ * K).to_integral_value())
        Tm = [int(t_ * K) for _, _, t_ in trD]
        def win(h, lo_, hi_): xs, vs = ser[h]; return vs[bisect.bisect_left(xs, lo_):bisect.bisect_left(xs, hi_)]
        memo = {}
        def healthy(sp):   # == (ev(s) == "R6") with the step start already shifted, integer ms
            if sp not in memo:
                r = True; h1 = win("H1", sp, sp + 15000)
                if not h1 or any(v == 0 for v in h1): r = False
                else:
                    for h, badf in (("H2", lambda x: x == 0), ("H3", lambda x: x > 0), ("H4", lambda x: x > 0)):
                        b, st = win(h, sp - 20000, sp), win(h, sp, sp + 15000)
                        if not b or not st: r = False; break
                        inc, prev = 0, b[-1]
                        for v in st: inc += v - prev if v >= prev else v; prev = v
                        if badf(inc): r = False; break
                memo[sp] = r
            return memo[sp]
        def wit_ph(i, phi):   # witnessing alignments at exact phi: shift c = ceil(1000 phi) (see docstring)
            c = ceil_ms(phi); T = Tm[i - 1]
            return [ph for ph in range(15) if not healthy(T + ph * 1000 + c) and not healthy(T + ph * 1000 + 15000 + c)]
        def W_arch(g, S0, i, theta):   # = audit_points_v8b.py lines 63-66
            o_, stop_, t_ = g["trials"][i - 1]
            g["S"] = {h: [(x - theta, v) for x, v in S0[h] if t_ - 190 <= x <= t_ + 61] for h in S0}
            return any(g["ev"](t_ + ph) != "R6" and g["ev"](t_ + ph + 15) != "R6" for ph in range(15))
        # ---- C3 bounds
        E = {"sig": [], "done": [], "start": []}
        for l in rd(cl).decode().splitlines():
            q = l.split()
            for kk, n in (("Received signal from OS", "sig"), ("Shutdown complete.", "done"), ("Starting otelcol...", "start")):
                if kk in l: E[n].append((rfc(q[0]), rfc(q[1])))
        n_tr = len(trD); es, eg = EXPECT_EVENTS[run]; ns, ng = len(E["start"]), len(E["sig"])
        ev_ok = ns == es == n_tr + 1 and ng == eg and n_tr <= ng <= n_tr + 1
        if ev_ok:   # order (Docker stamps): start[k] < sig[k] < start[k+1] for every restart; a final signal comes after the last start
            ev_ok = all(E["start"][k][0] < E["sig"][k][0] < E["start"][k + 1][0] for k in range(n_tr)) and all(E["sig"][k][0] > E["start"][n_tr][0] for k in range(n_tr, ng))
        events.append({"run": run, "starts": ns, "expected_starts": es, "signals": ng, "expected_signals": eg, "restarts": n_tr,
                       "final_shutdown_signal": ng == n_tr + 1, "order_ok": ev_ok})
        print(f"{run}: events starts {ns}/{es}, signals {ng}/{eg} (final shutdown signal: {ng == n_tr + 1}), count and order ok: {ev_ok}", flush=True)
        if not ev_ok:
            out["runs"][run] = {"skipped": "Collector event count or order differs from the expected restart structure"}; skipped.append(run); continue
        A2 = [min(E["start"][k + 1][0], E["start"][k + 1][1] + MS) - T for k, (o, S, T) in enumerate(trD)]
        A1 = [min(E["sig"][k][0], E["sig"][k][1] + MS) - S for k, (o, S, T) in enumerate(trD)]
        L = E["start"][0][1] - (up + 1); U = min(min(x, y) for x, y in zip(A1, A2))
        vb = V8[run]["band"]; this_band = (L == vb[0] and U == vb[1]); band_ok &= this_band
        R = {"L": str(L), "U": str(U), "UP": up, "A1": [str(x) for x in A1], "A2": [str(x) for x in A2], "v8b_band": [str(x) for x in vb],
             "band_equals_v8b": this_band, "restarts": {}}
        W_o, W_n = {}, {}
        for i in range(1, len(trD) + 1):
            lo, hi = L - MS, min(U + 2 * MS, A2[i - 1]); binding = "U + 2 ms" if U + 2 * MS <= A2[i - 1] else "A2_i"
            kmin, kmax = ceil_ms(lo), ceil_ms(hi)
            pts = set()
            for k in range(kmin, kmax + 1):
                top = D(k) / K; mid = (D(k) - D("0.5")) / K
                pts.add(top if top <= hi else hi)
                if lo <= mid <= hi: pts.add(mid)
            pts |= {lo, hi, L, min(U, A2[i - 1])}
            pts = sorted(p for p in pts if lo <= p <= hi)
            cover = {ceil_ms(p) for p in pts} == set(range(kmin, kmax + 1))
            orig = [p for p in pts if L <= p <= U]
            cover_o = {ceil_ms(p) for p in orig} == set(range(ceil_ms(L), ceil_ms(U) + 1))
            vals, dis = {}, []
            for p in pts:
                b_ = bool(wit_ph(i, p)); ae = W_arch(gD, S0D, i, p); af = W_arch(gF, S0F, i, float(p))
                vals[p] = b_
                if not (b_ == ae == af): dis.append([str(p), ae, af, b_])
            hi3 = hi in vals and not any(d_[0] == str(hi) for d_ in dis)
            Wo = sorted({vals[p] for p in orig}); Wn = sorted({vals[p] for p in pts if not (L <= p <= U)})
            W_o[i], W_n[i] = Wo, Wn
            agree_all &= not dis; cover_all &= cover and cover_o; hi3_all &= hi3
            rr = {"domain": [str(lo), str(hi)], "upper_bound_binding": binding, "cells": kmax - kmin + 1, "points": len(pts),
                  "points_outside_band": sum(1 for p in pts if not (L <= p <= U)), "every_cell_covered": cover, "band_cells_covered": cover_o,
                  "upper_end_checked_by_all_three": hi3, "disagreements": dis, "W_on_band": Wo, "W_outside_band": Wn}
            if Wo == [True] and Wn == [True]:   # ---- C7 case analysis for every cell representative of a witness restart
                ncase, bad_cases = 0, []
                for p in pts:
                    c = ceil_ms(p); T = Tm[i - 1]
                    for ph in wit_ph(i, p):
                        nmax = (60 - ph) // 15 + 1
                        for nst in range(0, nmax + 1):   # every loop end lim, classified by the number of steps it lets run
                            badc, ok = 0, False
                            for kk in range(nst):
                                if healthy(T + ph * 1000 + kk * 15000 + c): ok = True
                                elif not ok: badc += 1
                            ncase += 1
                            if not (badc >= 2 or not ok): bad_cases.append([str(p), ph, nst])
                rr["C7_cases"] = ncase; rr["C7_cases_not_failing"] = bad_cases; c7_all &= not bad_cases
            R["restarts"][str(i)] = rr
        every_o = [i for i in W_o if W_o[i] == [True]]; some_o = [i for i in W_o if W_o[i] == [False, True]]; none_o = [i for i in W_o if W_o[i] == [False]]
        every_w = [i for i in W_o if W_o[i] == [True] and W_n[i] == [True]]
        v = V8[run]; this_sets = (every_o == v["witness_at_every_point"] and some_o == v["witness_somewhere_only"] and none_o == v["no_witness"])
        sets_ok &= this_sets; widened_ok &= every_w == every_o
        R.update({"band_every": every_o, "band_somewhere_only": some_o, "band_none": none_o, "widened_every": every_w, "sets_equal_v8b": this_sets})
        out["runs"][run] = R
        print(f"{run}: L {L} U {U} | v8b every {v['witness_at_every_point']} | band every {every_o} | widened every {every_w}", flush=True)
    check("C2.2", "exhaustive", "every sample stamp, S and T lies on the 1 ms lattice", lattice_bad == 0, {"off_lattice": lattice_bad})
    check("C2.3", "exhaustive", "trials and UP in raw_samples log equal the trials_*.log files", trials_ok)
    check("C3.0", "exhaustive", "Collector start/signal counts and order match the restart structure (13 starts; 12 signals, plus the final shutdown for base and bounded)",
          not skipped, {"events": events, "runs_skipped": skipped})
    check("C3.1", "exhaustive", "recomputed [L, U] equals the v8b (d) band exactly, all runs", band_ok and not skipped)
    check("C4.1", "mathematical+exhaustive", "every 1 ms cell meeting the widened domain and the band has an evaluated point inside it", cover_all)
    check("C4.2", "exhaustive", "the exact upper end hi_i is evaluated by all three evaluators, all restarts", hi3_all)
    check("C5.1", "exhaustive", "archived ev() exact == archived ev() float == independent evaluator at every point", agree_all)
    check("C6.1", "exhaustive", "witness classes on [L, U] equal v8b (d) (every / somewhere only / none), all runs", sets_ok)
    check("C6.2", "exhaustive", "witness-at-every-point set unchanged on the widened domain, all runs", widened_ok)
    check("C7.1", "mathematical+exhaustive", "W implies D60 FAIL for every loop end (n = 0 .. n_max steps), hence every eps, nxt and END", c7_all)
    out["all_passed"] = all(c["passed"] for c in checks)
    with open(a.out, "x") as f: json.dump(out, f, indent=1, sort_keys=True); f.write("\n")
    print("ALL CHECKS PASSED" if out["all_passed"] else "SOME CHECKS FAILED", flush=True)
    return 0 if out["all_passed"] else 1
if __name__ == "__main__":
    try: sys.exit(main())
    except SystemExit: raise
    except Exception as e: print(f"ERROR {type(e).__name__}: {e}", flush=True); sys.exit(2)
