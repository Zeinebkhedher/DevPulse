"""M1: regenerate the A1/A2 summary tables from the full results and verify them (offline; read-only on its inputs).

Inputs (all in --results): the compressed full results m1_a1_a2_dec.json.gz and m1_a1_coverage.json.gz, the small results
m1_a1_tcheck.json and m1_a2_detail.json, and JSON_HASHES.tsv (SHA-256 of each uncompressed JSON and of each .json.gz).
Steps:
  1. verify every hash in JSON_HASHES.tsv (the .json.gz bytes and the decompressed JSON bytes); any mismatch -> exit 1;
  2. build the summary tables (deterministic text) from the decompressed JSON;
  3. --check : compare each table byte for byte with the published file in --results; any difference -> exit 1;
     --write DIR : write the tables to a NEW directory DIR (files created with mode x).
Tables: a1_pairs.tsv, a1_totals.tsv, a1_d60_flips.tsv, a1_d60_transitions.tsv, a2_summary.tsv, checks.tsv.
Usage: python3 -I -B m1_summarize.py --results DIR (--check | --write NEWDIR)"""
import argparse, collections, gzip, hashlib, json, os, sys
ap = argparse.ArgumentParser(); ap.add_argument("--results", required=True)
m = ap.add_mutually_exclusive_group(required=True); m.add_argument("--check", action="store_true"); m.add_argument("--write")
a = ap.parse_args(); R = a.results
sha = lambda b: hashlib.sha256(b).hexdigest()
ok = True; data = {}
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(R, "JSON_HASHES.tsv"))][1:]
for name, h_json, size, gz_name, h_gz in rows:
    p = os.path.join(R, gz_name if gz_name != "-" else name); raw = open(p, "rb").read()
    if gz_name != "-":
        if sha(raw) != h_gz: ok = False; print("HASH MISMATCH", gz_name)
        raw = gzip.decompress(raw)
    good = sha(raw) == h_json and len(raw) == int(size); ok &= good
    print(("OK  " if good else "HASH MISMATCH ") + f"{name} sha256 {sha(raw)} ({len(raw)} bytes)" + (f" from {gz_name}" if gz_name != "-" else ""))
    data[name] = json.loads(raw)
if not ok: sys.exit(1)
F, C, TC, A2 = data["m1_a1_a2_dec.json"], data["m1_a1_coverage.json"], data["m1_a1_tcheck.json"], data["m1_a2_detail.json"]
RUNS = ("pub", "base", "bounded"); RN = {"pub": "public-API", "base": "base", "bounded": "bounded"}
def restarts(d): return sorted(d, key=int)
def scen(d): return sorted(d, key=lambda k: (["AC", "VM-3", "VW"].index(k.split(" |")[0]), k))
T = {}
# a1_pairs.tsv: one row per run, restart, scenario (restart 12 also under END := T12 + 75)
L = ["run\trestart\tscenario\tphi_T_range\tS_breakpoints\tpairs_d-2\tpairs_d-1\tpairs_d+1\tpairs_d+2\tchanged_d-2\tchanged_d-1\tchanged_d+1\tchanged_d+2"
     "\tD60_flips\tvalues_new_vs_reported\tfirst_pass_pairs\tfirst_pass_changed\tfirst_pass_consistent"]
tot = collections.Counter()
for r in RUNS:
    for i in restarts(C["A1"][r]):
        for k in scen(C["A1"][r][i]):
            v, f = C["A1"][r][i][k], F["A1"][r][i][k]
            pd, cd = v["n_pairs_by_d"], v["n_changed_by_d"]
            p1 = {(x[0], x[1]) for x in f["pairs_changed"]}
            p2 = {(x[0], "0.001" if x[1] == 1 else "-0.001") for x in v["pairs_changed"] if abs(x[1]) == 1}
            n1 = pd["1"] + pd["-1"]   # AC, VM-3: same phi_T range in both passes; VW: the coverage range contains the first-pass range
            cons = "yes" if (p1 == p2 and n1 == f["n_pairs_evaluated"]) or (k.startswith("VW") and p1 <= p2 and n1 >= f["n_pairs_evaluated"]) else "NO"
            L.append("\t".join(map(str, [RN[r], i, k, "[%s, %s]" % tuple(v["phi_T_range"]), v["n_S_breakpoints"], pd["-2"], pd["-1"], pd["1"], pd["2"],
                                         cd["-2"], cd["-1"], cd["1"], cd["2"], len(v["D60_flips"]), len(v["values_new_vs_reported"]),
                                         f["n_pairs_evaluated"], f["n_pairs_changed"], cons])))
            sc = k.split(" |")[0] + (" (END := T12 + 75)" if "|" in k else "")
            for d in ("-2", "-1", "1", "2"): tot[(sc, "pairs", d)] += pd[d]; tot[(sc, "changed", d)] += cd[d]
            tot[(sc, "flips", "")] += len(v["D60_flips"]); tot[(sc, "new", "")] += len(v["values_new_vs_reported"]); tot[(sc, "fp", "")] += f["n_pairs_evaluated"]
T["a1_pairs.tsv"] = L
L = ["scenario\tpairs_d+-1\tpairs_d+-2\tpairs_total\tchanged_d+-1\tchanged_d+-2\tD60_flips\tvalues_new_vs_reported\tfirst_pass_pairs"]
for sc in ("AC", "AC (END := T12 + 75)", "VM-3", "VM-3 (END := T12 + 75)", "VW", "VW (END := T12 + 75)"):
    g = lambda kind, ds: sum(tot[(sc, kind, d)] for d in ds)
    L.append("\t".join(map(str, [sc, g("pairs", ("-1", "1")), g("pairs", ("-2", "2")), g("pairs", ("-2", "-1", "1", "2")), g("changed", ("-1", "1")),
                                 g("changed", ("-2", "2")), tot[(sc, "flips", "")], tot[(sc, "new", "")], tot[(sc, "fp", "")]])))
T["a1_totals.tsv"] = L
L = ["run\trestart\tscenario\tphi_T_cell_top\td_ms\tD60_unperturbed\tD60_perturbed"]
for r in RUNS:
    for i in restarts(C["A1"][r]):
        for k in scen(C["A1"][r][i]):
            for t, d, x, y in sorted(C["A1"][r][i][k]["D60_flips"], key=lambda z: (float(z[0]), z[1])): L.append(f"{RN[r]}\t{i}\t{k}\t{t}\t{d:+d}\t{x}\t{y}")
T["a1_d60_flips.tsv"] = L
L = ["run\trestart\tscenario\tbreakpoint_theta\tD60_below\tD60_above\tanchor"]
for r in RUNS:
    for i in restarts(F["A1"][r]):
        for k in scen(F["A1"][r][i]):
            flips = {x[0] for x in C["A1"][r][i][k]["D60_flips"]}
            for b, x, y in F["A1"][r][i][k]["D60_transitions_unperturbed"]:
                L.append(f"{RN[r]}\t{i}\t{k}\t{b}\t{x}\t{y}\t{'S (moves under A1)' if b in flips else 'unchanged under A1'}")
T["a1_d60_transitions.tsv"] = L
L = ["run\tscenario\trange\tEND_minus_T12\trepresentatives\trepresentatives_changed\tD60_changed\tlimit2_changed\tworst_changed\twithin_changed"
     "\toutage_healthy_changed\trelapse_changed\tchange_distribution\taffected_extent\tD60_set_not_counted\tD60_set_counted\tworst_set_not_counted"
     "\tworst_set_counted\trelapse_max_not_counted\trelapse_max_counted\tFLT_equals_DEC\tcode_of_step_T+60"]
for r in RUNS:
    for sc in ("AC", "VM-3", "VW"):
        v, f = A2[r][sc], F["A2"][r][sc]; n = v["n_changed_by_field"]
        flt = f["FLT"]["values_step_not_counted"] == f["DEC"]["values_step_not_counted"] and f["FLT"]["values_step_counted"] == f["DEC"]["values_step_counted"]
        assert v["n_representatives_changed"] == f["DEC"]["n_representatives_where_counting_changes_the_result"]
        L.append("\t".join(map(str, [RN[r], sc, "[%s, %s]" % tuple(v["range"]), A2[r]["END_minus_T12"], v["n_representatives"], v["n_representatives_changed"],
                                     n["D60"], n["limit2"], n["worst"], n["within"], n["outage_healthy"], n["relapse"],
                                     json.dumps(v["change_distribution_by_field"], sort_keys=True), "-" if v["affected_extent"] is None else "[%s, %s]" % tuple(v["affected_extent"]),
                                     ",".join(v["D60_set_not_counted"]), ",".join(v["D60_set_counted"]), ",".join(map(str, v["worst_set_not_counted"])),
                                     ",".join(map(str, v["worst_set_counted"])), v["relapse_max_not_counted"], v["relapse_max_counted"],
                                     "yes" if flt else "NO", ",".join(f["DEC_code_of_step_T_plus_60_over_range"])])))
T["a2_summary.tsv"] = L
L = ["item\tpublic-API\tbase\tbounded"]
for key in ("min_nxt_minus_T_minus_75_s_restarts_1_11", "min_distance_T_minus_S_minus_27_to_integer_s", "END_minus_T12"):
    L.append(key + "\t" + "\t".join(F["checks"][r][key] for r in RUNS))
L.append("VW_band\t" + "\t".join("[%s, %s]" % tuple(F["checks"][r]["VW_band"]) for r in RUNS))
L.append("fidelity_DEC_vs_v6_FLT-H_unequal_value_sets\t" + "\t".join(f"{sum(not x['equal'] for x in F['fidelity'][r].values())} of {len(F['fidelity'][r])}" for r in RUNS))
L.append(f"T_rounding_identity_check\t{TC['n_checked']} evaluations ({TC['n_checked_stored_pairs']} stored first-pass pairs), {len(TC['identity_failures'])} failures\t\t")
T["checks.tsv"] = L
bad = 0
for name, lines in T.items():
    text = ("\n".join(lines) + "\n").encode("utf-8")
    if a.check:
        pub = open(os.path.join(R, name), "rb").read(); same = pub == text; bad += not same
        print(("OK  " if same else "MISMATCH ") + f"{name} {sha(text)}")
    else:
        os.makedirs(a.write, exist_ok=True)
        with open(os.path.join(a.write, name), "xb") as f: f.write(text)
        print(f"wrote {name} {sha(text)}")
sys.exit(1 if bad else 0)
