"""A3 step 1: characterize the archived VM-clock stamps (offline, standard library, read-only on the evidence).

Reads the committed evidence only; writes one new JSON (--out, mode x). Exact decimals for stamps; medians and slopes are descriptive.

Quantities. scrape phase p(x) = x - x_first - 10 s * k (k = scrape index). If scrapes are fired by a VM-monotonic 10 s timer and stamped
with the VM wall clock (premise P1, NOT verified in the repository), a persistent change of p is a change of V - M_vm.
Independent test: service logs. "retrying in N s" followed by the next line of the same service; residual = (stamp difference) - N.
If the wait runs on a VM-monotonic timer (premise P2, NOT verified in the repository), residual >= 0 up to the printed resolution of N
unless V - M_vm decreases during the wait.

Detection rule. A gap is an event if |gap - 10 s| >= 9 ms. The rule was fixed AFTER the gaps had been seen (post hoc); the sensitivity
table lists the number of gaps at every threshold, and the persistence column separates level shifts from single-scrape jitter.
Inputs. Before anything is calculated, MANIFEST.tsv is checked against a pinned SHA-256 (the one rev5.5 and M1 use) and all 18 evidence files
used here are checked against MANIFEST.tsv; any mismatch stops the script (exit 1). Confirmation goes to stderr.
Usage: python3 -I -B a3_clock_events.py --evidence DIR --out NEW.json"""
import argparse, datetime as dt, hashlib, json, re, statistics as st, sys
from decimal import Decimal as D
ap = argparse.ArgumentParser(); ap.add_argument("--evidence", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
EV = a.evidence.rstrip("/") + "/"; PUB, HIS = "public-api-sdk-1.46.1/", "sdk-1.29.0-private-internals/"
RUNS = {"pub": (PUB + "raw_samples_pub.json", PUB + "collector.log", PUB + "trials_pub.log", PUB + "svc_%s.log"),
        "base": (HIS + "raw_samples_base.json", HIS + "container_logs/base_collector.log", HIS + "trials_base.log", HIS + "container_logs/base_%s.log"),
        "bounded": (HIS + "raw_samples_bounded.json", HIS + "container_logs/bounded_collector.log", HIS + "trials_bounded.log", HIS + "container_logs/bounded_%s.log")}
SVC = ("order", "payment", "inventory"); THR = 9; MS = D("0.001")
MANIFEST_SHA256 = "565511be7dc0aacdd77af2d3183bf4b7761352430ef1a0be130f5ad0125db4d1"
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
if sha(EV + "MANIFEST.tsv") != MANIFEST_SHA256: sys.exit("INPUT HASH MISMATCH: MANIFEST.tsv")
man = {l.split("\t")[0]: l.split("\t")[2] for l in open(EV + "MANIFEST.tsv").read().splitlines()[1:]}
FILES = [p for r in RUNS.values() for p in r[:3]] + [r[3] % s for r in RUNS.values() for s in SVC]
for p in FILES:
    if sha(EV + p) != man[p]: sys.exit("INPUT HASH MISMATCH: " + p)
print(f"inputs verified: MANIFEST.tsv and {len(FILES)} evidence files", file=sys.stderr)
used = {}
def rd(p):
    b = open(EV + p, "rb").read(); h = hashlib.sha256(b).hexdigest(); assert h == man[p], p; used[p] = h; return b.decode()
def ts(s):
    b, f = s.rstrip("Z").split("."); return D(int(dt.datetime.strptime(b, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp())) + D("0." + f)
def ms(x): return float(round(x * 1000, 3))
def slope(P):   # Theil-Sen, ms per 1000 s
    return round(st.median((q[1] - p[1]) / (q[0] - p[0]) for i, p in enumerate(P) for q in P[i + 1:]) * 1000, 2)
out = {"rule": f"|gap - 10 s| >= {THR} ms (post hoc)", "runs": {}}
for n, (rs, cl, tl, sl) in RUNS.items():
    ser = json.loads(rd(rs), parse_float=D)["series"]
    H = {h: sorted({D(x) for s in ser[h] for x, _ in s["values"]}) for h in ser}; X = H["H1"]
    assert all(set(H[h]) <= set(X) for h in H)
    tr = [(int(o), D(s), D(t)) for o, s, t in re.findall(r"outage=(\d+) stop=([\d.]+) restart_request=([\d.]+)", rd(tl))]
    END = D(re.search(r"END=(\d+)", open(EV + tl).read()).group(1)); gaps = [int((q - p - 10) / MS) for p, q in zip(X, X[1:])]
    ph = [ms(x - X[0] - 10 * k) for k, x in enumerate(X)]
    assert max(map(abs, gaps)) < 5000    # no missed scrape
    ev = []
    for k, g in enumerate(gaps):
        if abs(g) < THR: continue
        others = [j for j, q in enumerate(gaps) if abs(q) >= THR and j != k]
        lo = max([j + 1 for j in others if j < k] + [k - 9]); lo = max(lo, 0); hi = min([j for j in others if j > k] + [k + 10])
        B, A = ph[lo:k + 1], ph[k + 1:hi + 1]
        ev.append({"gap_index": k, "before": str(X[k]), "after": str(X[k + 1]), "gap_shift_ms": g, "level_shift_ms": round(st.median(A) - st.median(B), 1),
                   "n_before": len(B), "n_after": len(A), "level_ranges_disjoint": max(B) < min(A) or max(A) < min(B)})
    inc = []
    for e in ev:
        x0, x1 = D(e["before"]), D(e["after"])
        for i, (o, S, T) in enumerate(tr, 1):
            nxt = tr[i][1] if i < 12 else END; zones = []
            for z, p, q in (("outage [S-8, T]", S - 8, T), ("witness [T-20, T+44]", T - 20, T + 44), ("evaluated [S-8, min(nxt, T+75)]", S - 8, min(nxt, T + 75))):
                if x0 < q and x1 > p: zones.append(z)
            if zones: inc.append({"restart": i, "gap": [e["before"], e["after"]], "gap_shift_ms": e["gap_shift_ms"], "zones": zones,
                                  "relative_to_S": [str(x0 - S), str(x1 - S)], "relative_to_T": [str(x0 - T), str(x1 - T)]})
    spread = []                                    # range of the phase over the scrapes in [S-8, T+75]; includes scrape jitter
    for i, (o, S, T) in enumerate(tr, 1):
        z = [ph[k] for k, x in enumerate(X) if S - 8 <= x <= T + 75]; spread.append({"restart": i, "scrapes": len(z), "phase_spread_ms": max(z) - min(z), "contains_event": any(r["restart"] == i for r in inc)})
    cuts = [0] + [e["gap_index"] + 1 for e in ev] + [len(X)]
    segs = [{"first": str(X[p]), "last": str(X[q - 1]), "n": q - p, "median_first5_ms": st.median(ph[p:p + 5]), "median_last5_ms": st.median(ph[max(p, q - 5):q]),
             "slope_ms_per_1000s": slope([(float(X[j] - X[p]), ph[j]) for j in range(p, q)]) if q - p >= 10 else None} for p, q in zip(cuts, cuts[1:])]
    sens = {t: sum(abs(g) >= t for g in gaps) for t in range(4, 21)}
    logs = {}
    for s in SVC:
        R = []
        for l in rd(sl % s).splitlines():
            q = l.split(" ", 1); m = re.search(r"retrying in ([\d.]+)s", l); R.append((ts(q[0]), m and m.group(1), "Transient" in l))
        W = [(p[0], q[0], p[1], ms(q[0] - p[0] - D(p[1]))) for p, q in zip(R, R[1:]) if p[1]]
        F = [w for w in W if abs(w[3]) < 300]
        logs[s] = {"waits": len(W), "waits_ended_by_a_fast_attempt": len(F), "min_ms": min(w[3] for w in F), "median_ms": round(st.median(w[3] for w in F), 3), "max_ms": max(w[3] for w in F),
                   "negative_residuals": [[str(w[0]), str(w[1]), w[2], w[3]] for w in F if w[3] < 0], "above_20ms": [[str(w[0]), str(w[1]), w[2], w[3]] for w in F if w[3] > 20],
                   "cycle_2s_wait_plus_10s": (lambda Z, B: {"n_outside_events": len(Z), "min_ms": min(Z), "median_ms": round(st.median(Z), 3), "max_ms": max(Z), "spanning_events_ms": B} if Z else None)(
                       [w[3] for w in W if w[2] == "2" and 9900 < w[3] < 10100 and not any(w[0] < D(e["after"]) and w[1] > D(e["before"]) for e in ev)],
                       [w[3] for w in W if w[2] == "2" and 9900 < w[3] < 10100 and any(w[0] < D(e["after"]) and w[1] > D(e["before"]) for e in ev)]),
                   "outliers_all": [[str(w[0]), str(w[1]), w[2], w[3], v] for w in W for v in [round(w[3] - (10000 if w[3] > 9000 else 0), 3)] if abs(v) < 300 and not -5 <= v <= 16] if n == "pub" else
                                   [[str(w[0]), str(w[1]), w[2], w[3], v] for w in W for v in [round(w[3] - (10000 if w[3] > 9000 else 0), 3)] if abs(v) < 300 and not 0 <= v <= 16],
                   "waits_spanning_an_event_gap": [[str(w[0]), str(w[1]), w[2], w[3]] for w in W for e in ev if w[0] < D(e["after"]) and w[1] > D(e["before"])]}
    E = {"sig": [], "done": [], "start": []}
    for l in rd(cl).splitlines():
        q = l.split()
        for kk, m in (("Received signal from OS", "sig"), ("Shutdown complete.", "done"), ("Starting otelcol...", "start")):
            if kk in l: E[m].append((ts(q[0]), ts(q[1])))
    assert len(E["sig"]) >= 12 and len(E["done"]) >= 12 and len(E["start"]) == 13    # a 13th signal can be the final teardown, after the last restart
    for i, (o, S, T) in enumerate(tr, 1): assert S < E["sig"][i - 1][0] <= E["done"][i - 1][0] < T < E["start"][i][0] < T + 5 and E["sig"][i - 1][0] < S + 5
    hv = [{"restart": i, "sig_minus_S_ms": ms(E["sig"][i - 1][0] - S), "start_minus_T_ms": ms(E["start"][i][0] - T), "T_minus_S_minus_outage_ms": ms(T - S - o)} for i, (o, S, T) in enumerate(tr, 1)]
    out["runs"][n] = {"n_scrapes": len(X), "H2_H3_H4_stamps_are_H1_stamps": True, "max_abs_gap_shift_outside_events_ms": max(abs(g) for g in gaps if abs(g) < THR), "events": ev,
                      "event_restart_rows": inc, "segments": segs, "phase_spread_per_restart": spread, "gaps_at_or_above_threshold_ms": sens, "service_waits": logs, "host_vm_pairs": hv}
    print(n, "events", [(e["before"], e["after"], e["gap_shift_ms"], e["level_shift_ms"], e["level_ranges_disjoint"]) for e in ev])
    for r in inc: print("   restart", r["restart"], r["gap_shift_ms"], "ms", r["zones"], "rel T", r["relative_to_T"])
    for s in segs: print("   segment", s)
    print("   phase spread per restart (ms)", {r["restart"]: r["phase_spread_ms"] for r in spread})
    for s in SVC: print("   ", s, {k: v for k, v in logs[s].items()})
    print("   thresholds", sens)
# host/VM pairs: does V - H change across the -58 ms event (E = between ...731.5 and ...741.5)? latency medians before/after, per stack
cut1, cut2 = D("1797359735"), D("1797360936"); tab = {}
for n in ("base", "bounded"):
    tr = re.findall(r"stop=([\d.]+) restart_request=([\d.]+)", open(EV + RUNS[n][2]).read()); hv = out["runs"][n]["host_vm_pairs"]
    for key, idx in (("sig_minus_S_ms", 0), ("start_minus_T_ms", 1)):
        b = [h[key] for h, t in zip(hv, tr) if D(t[idx]) < cut1]; c = [h[key] for h, t in zip(hv, tr) if cut1 < D(t[idx]) < cut2]
        tab[f"{n}:{key}"] = {"n_before": len(b), "n_after": len(c), "mean_before": round(st.mean(b), 1), "mean_after": round(st.mean(c), 1), "sd_before": round(st.stdev(b), 1),
                             "sd_after": round(st.stdev(c), 1), "change": round(st.mean(c) - st.mean(b), 1)}
out["host_vm_latency_across_first_event"] = tab
for k, v in tab.items(): print(k, v)
rows = [(n, r["restart"]) for n in RUNS for r in out["runs"][n]["event_restart_rows"]]
out["reconciliation"] = {"event_restart_rows": len(rows), "distinct_restarts": len(set(rows)), "restarts": sorted(map(list, set(rows))), "counted_twice": sorted({list(r)[0] + ":" + str(r[1]) for r in rows if rows.count(r) > 1})}
est = {}                                             # size of the -58 ms event from the logs: residual minus the service's own typical residual for the same kind of wait
for s in SVC:
    L = out["runs"]["bounded"]["service_waits"][s]
    for w in L["waits_spanning_an_event_gap"]:
        if D(w[0]) < D("1797359735.462236583") and D(w[1]) > D("1797359734.517830888") and D(w[1]) < D("1797359742"):
            typ = L["median_ms"] if w[3] < 9000 else L["cycle_2s_wait_plus_10s"]["median_ms"]; est[s] = {"wait": w, "typical_residual_ms": typ, "step_estimate_ms": round(w[3] - typ, 1)}
out["first_event_step_from_service_logs"] = est; print("first event, step from service logs (ms)", {k: v["step_estimate_ms"] for k, v in est.items()})
print("reconciliation", out["reconciliation"]); out["evidence_sha256"] = used
with open(a.out, "x") as f: json.dump(out, f, indent=1, sort_keys=True); f.write("\n")
