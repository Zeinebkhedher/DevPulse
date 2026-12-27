"""A3 step 3: original (superseded) against corrected impact results (offline, standard library, read-only; prints only).

Usage: python3 -I -B a3_compare.py --old ../superseded/a3_impact.json --new ../results/a3_impact.json"""
import argparse, hashlib, json, sys
ap = argparse.ArgumentParser(); ap.add_argument("--old", required=True); ap.add_argument("--new", required=True); a = ap.parse_args()
OLD_SHA256 = "ea419fc218d610133658aa98a985a8904e15d550a3768d52bc37c1ed88b37efb"    # both runs of the first version gave this file
if hashlib.sha256(open(a.old, "rb").read()).hexdigest() != OLD_SHA256: sys.exit("INPUT HASH MISMATCH: superseded a3_impact.json")
o, n = json.load(open(a.old)), json.load(open(a.new)); K = ("evaluated", "pointwise", "D60", "witness", "new_value"); W = "VW widened (M1 4.3)"
print("## Baseline value sets"); same = [k for k, v in o["baseline"].items() if n["baseline"].get(k) == v]; print(f"{len(same)} of {len(o['baseline'])} original entries unchanged; {len(n['baseline']) - len(o['baseline'])} AC entries added")
print("## Observed events, VW superset and VM-3"); same = [k for k, v in o["observed_events"].items() if all(n["observed_events"][k][f] == v[f] for f in v)]; print(f"{len(same)} of {len(o['observed_events'])} entries unchanged in every original field (new entries: {len(n['observed_events']) - len(o['observed_events'])})")
print("## Observed events, AC: evaluated / pointwise / D60 / witness / new_value, original -> corrected; new count combinations with offset range (ms)")
for k in sorted(n["observed_events_AC"]):
    r, q = n["observed_events_AC"][k], o["observed_events_AC"].get(k); f = lambda x: "/".join(str(x[z]) for z in K) if x else "absent"; print(k, "|", f(q), "->", f(r), "| limit2", q and q["limit2"], "->", r["limit2"], "|", r["new_values"], "| unreported D60 outcomes", r["D60_outcomes_not_reported"])
print("original entries missing now:", sorted(set(o["observed_events_AC"]) - set(n["observed_events_AC"])))
print("total", {z: (sum(v[z] for v in o["observed_events_AC"].values()), sum(v[z] for v in n["observed_events_AC"].values())) for z in K + ("limit2",)})
print("## Tolerance (ms), original -> corrected; * = search limit"); up = down = 0
for k, v in n["tolerance_ms"].items():
    x, y = o["tolerance_ms"][k]["eta_ms"], v["eta_ms"]; up += y > x; down += y < x; assert o["tolerance_ms"][k]["verdict"] == v["verdict"]; print(k, v["verdict"], x, "->", str(y) + "*" * v["at_search_limit"], "raised" if y > x else "LOWERED" if y < x else "")
gone = sorted(set(o["tolerance_ms"]) - set(n["tolerance_ms"])); print(f"{len(n['tolerance_ms'])} ranges: {up} raised, {down} lowered, {len(n['tolerance_ms']) - up - down} unchanged; verdicts identical"); print(f"{len(gone)} original END-variant rows, now covered by displacing END:", gone)
print("## Amplitude sweep"); c = n["summary"]["amplitude"]; print("original: first change found:", [k for k, v in o["amplitude"].items() if any(z is not None for z in v.values())] or "none", "(pointwise not recorded); corrected:", c)
print("## Random fields"); print("original at eta:", sum(v["fields"] for v in o["tolerance_random_test"].values()), "fields,", sum(v["verdict_changes"] for v in o["tolerance_random_test"].values()), "verdict changes (loop end not displaced); corrected at eta:", n["summary"]["random_fields_at_eta"], "; at 2 eta:", n["summary"]["random_fields_at_2eta"])
