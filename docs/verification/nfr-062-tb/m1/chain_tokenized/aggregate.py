"""Read-only. For each theta on a 1 ms grid over the reconstructed band (plus a +-0.5 s stress band), summarise the outcomes
that the archive and Section 5 actually report, using the verbatim ev() and the verbatim eval loops (via offset_sweep)."""
import json, re, sys
sys.path.insert(0, "@SCRATCHPAD@")
import offset_sweep as O
TH = json.load(open("@SCRATCHPAD@/theta.json"))
BANDS = {"pub": tuple(TH["pub"]), "base": (max(TH["base"][0], TH["bounded"][0]), min(TH["base"][1], TH["bounded"][1]))}
BANDS["bounded"] = BANDS["base"]
def summary(o):
    r = {}
    for L in (1, 2):
        rows = re.findall(r"trial\s+(\d+):.*?non-healthy steps (\d+)-(\d+) \| alignments within limit\s+(\d+)/15 \| outage steps (\d+), healthy (\d+) \| relapses (\d+) \| no-recovery (\d+) \| (PASS|FAIL)", o[f"eval2_L{L}"])
        r[f"L{L}_fail"] = tuple(int(t) for t, *_, v in rows if v == "FAIL")
        r[f"L{L}_within"] = tuple((int(t), int(w)) for t, a, b, w, *_ in rows if int(w) < 15)
        r[f"L{L}_worst"] = int(re.search(r"worst non-healthy steps (\d+)", o[f"eval2_L{L}"]).group(1))
        r["outage_healthy"] = sum(int(x[5]) for x in rows); r["outage_steps"] = sum(int(x[4]) for x in rows)
        r["relapses"] = sum(int(x[6]) for x in rows); r["no_recovery"] = sum(int(x[7]) for x in rows)
        r["max_steps_by_trial"] = tuple(int(x[2]) for x in rows)
    m = re.search(r"reading A (\d+)/12, reading B (\d+)/12", o["readings"]); r["readings_AB"] = (int(m.group(1)), int(m.group(2)))
    return r
for run, path in O.RAW.items():
    raw = json.load(open(path)); lo, hi = BANDS[run]
    for label, a, b in (("reconstructed", lo, hi), ("stress +-0.5 s", -0.5, 0.5)):
        n = int(round((b - a) / 0.001)); seen = {}
        for i in range(n + 1):
            th = round(a + i * 0.001, 3); s = summary(O.run(raw, th)); key = json.dumps(s, sort_keys=True)
            seen.setdefault(key, []).append(th)
        print(f"== {run} [{label}: {a:+.3f}..{b:+.3f}]  distinct aggregate outcomes: {len(seen)}")
        for key, ths in seen.items():
            s = json.loads(key)
            print(f"   theta {min(ths):+.3f}..{max(ths):+.3f} ({len(ths)} pts): D60 fail {s['L1_fail']} within<15 {s['L1_within']} worst {s['L1_worst']} | "
                  f"<=2: fail {s['L2_fail']} worst {s['L2_worst']} | A/B {s['readings_AB']} | outage {s['outage_steps']} healthy {s['outage_healthy']} | "
                  f"relapse {s['relapses']} | max steps/trial {s['max_steps_by_trial']}")
