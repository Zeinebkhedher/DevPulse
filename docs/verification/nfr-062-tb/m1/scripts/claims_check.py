"""M1 / B12: check rev5.5's transcript-only [T] figures (§12 (c)) and the §7 table cells against the REGENERATED audit outputs.
Read-only. Usage: python3 -I -B claims_check.py WORKDIR  (WORKDIR = a replay_chain.py workspace with all outputs).
Every expected value is copied from PROTOCOL_TB_rev5_5_PROPOSED.md (section given per claim). Nothing is adjusted: a claim that
does not hold is reported FAIL."""
import json, os, sys
W = sys.argv[1]; J = lambda n: json.load(open(os.path.join(W, n)))
v6, v7, v8, v8b, v8c = J("audit_exact_v6.json"), J("audit_exact_v7.json"), J("audit_points_v8.json"), J("audit_points_v8b.json"), J("audit_points_v8c.json")
R = ("pub", "base", "bounded"); rows = []
def claim(sec, text, ok, got): rows.append((sec, text, bool(ok), got)); print(f"{'PASS' if ok else 'FAIL'}\t{sec}\t{text}\t{got}")
def d60(run, i, sc): return sorted({v[0] for v in v6[run]["trials"][str(i)][sc]["values"]})
def vals(run, i, sc, k): return sorted({v[k] for v in v6[run]["trials"][str(i)][sc]["values"]})
always_fail = lambda run, sc: [i for i in range(1, 13) if d60(run, i, sc) == ["FAIL"]]
always_pass = lambda run, sc: [i for i in range(1, 13) if d60(run, i, sc) == ["PASS"]]
# ---- §7 table: AC (v6 OBS), AC-T (v7 OBS), VM-1/VM-2 (v7 L / A3), VM-3 (v6 VM), VW (v6 VW)
claim("§7 AC", "public-API: no restart fails at every tested offset", always_fail("pub", "OBS") == [], always_fail("pub", "OBS"))
t = v6["pub"]["trials"]["11"]["OBS"]
claim("§7 AC", "public-API 11: single D60 transition PASS->FAIL at -158.826 (passes on [-160,-158.826], fails above)",
      [(x[0], x[1][0], x[2][0]) for x in t["D60_transitions"]] == [("-158.826", "PASS", "FAIL")], t["D60_transitions"][:2])
claim("§7 AC", "base: 4, 6, 8, 9, 11, 12 fail at every tested offset", always_fail("base", "OBS") == [4, 6, 8, 9, 11, 12], always_fail("base", "OBS"))
claim("§7 AC", "bounded: no restart fails at every tested offset", always_fail("bounded", "OBS") == [], always_fail("bounded", "OBS"))
wit = lambda run, sc: [i for i in range(1, 13) if v7[run][str(i)][sc]["witness_values"] == [True]]
claim("§7 AC-T", "public-API: no restart has W at every offset", wit("pub", "OBS") == [], wit("pub", "OBS"))
claim("§7 AC-T", "public-API 11: W for theta in (-112.826, A2] (highest no-witness offset -112.826)", v7["pub"]["11"]["OBS"]["highest_no_witness"] == "-112.826", v7["pub"]["11"]["OBS"]["highest_no_witness"])
claim("§7 AC-T", "base: restart 9 only", wit("base", "OBS") == [9], wit("base", "OBS"))
claim("§7 AC-T", "bounded: no restart", wit("bounded", "OBS") == [], wit("bounded", "OBS"))
for sc, lab in (("L", "VM-1"), ("A3", "VM-2")):
    claim(f"§7 {lab}", "public-API: restart 11 has W at every offset", wit("pub", sc) == [11], wit("pub", sc))
    claim(f"§7 {lab}", "base: 3, 4, 6, 8, 9, 10, 11, 12", wit("base", sc) == [3, 4, 6, 8, 9, 10, 11, 12], wit("base", sc))
    claim(f"§7 {lab}", "bounded: 10", wit("bounded", sc) == [10], wit("bounded", sc))
claim("§7 VM-3", "public-API: 11/12 pass; restart 11 fails at every offset", (always_fail("pub", "VM"), always_pass("pub", "VM")) == ([11], [i for i in range(1, 13) if i != 11]), (always_fail("pub", "VM"), always_pass("pub", "VM")))
claim("§7 VM-3", "public-API 11: worst 2, within limit 13-14", (vals("pub", 11, "VM", 2), vals("pub", 11, "VM", 3)) == ([2], [13, 14]), (vals("pub", 11, "VM", 2), vals("pub", 11, "VM", 3)))
claim("§7 VM-3", "public-API: no outage-healthy steps, no relapses", all(vals("pub", i, "VM", 4) == [0] and vals("pub", i, "VM", 5) == [0] for i in range(1, 13)), "")
claim("§7 VM-3", "base: 3, 4, 6, 8, 9, 10, 11, 12 fail; 1, 2, 5, 7 pass", (always_fail("base", "VM"), always_pass("base", "VM")) == ([3, 4, 6, 8, 9, 10, 11, 12], [1, 2, 5, 7]), (always_fail("base", "VM"), always_pass("base", "VM")))
claim("§7 VM-3", "base: restart 3 worst 3-4; within limit 4 -> 4-5, 9 -> 9-10, 11 -> 7-8",
      (vals("base", 3, "VM", 2), vals("base", 4, "VM", 3), vals("base", 9, "VM", 3), vals("base", 11, "VM", 3)) == ([3, 4], [4, 5], [9, 10], [7, 8]),
      (vals("base", 3, "VM", 2), vals("base", 4, "VM", 3), vals("base", 9, "VM", 3), vals("base", 11, "VM", 3)))
b2 = v6["bounded"]["trials"]["2"]["VM"]
claim("§7 VM-3", "bounded: 10 fails at every offset; 2 fails for theta <= +0.106 and passes above it (band to +0.153)",
      always_fail("bounded", "VM") == [10] and [(x[0], x[1][0], x[2][0]) for x in b2["D60_transitions"]] == [("0.106", "FAIL", "PASS")] and abs(b2["range"][1] - 0.153) < 0.0005,
      (always_fail("bounded", "VM"), b2["D60_transitions"][:2], b2["range"]))
claim("§7 VM-3", "bounded: every other restart passes", always_pass("bounded", "VM") == [1, 3, 4, 5, 6, 7, 8, 9, 11, 12], always_pass("bounded", "VM"))
claim("§7 VW", "public-API band [-1.009, +0.102]: 11/12; restart 11 fails (worst 2, within limit 12-13)",
      v6["pub"]["VW_common_band"] == [-1.009, 0.102] and always_fail("pub", "VW") == [11] and always_pass("pub", "VW") == [i for i in range(1, 13) if i != 11]
      and (vals("pub", 11, "VW", 2), vals("pub", 11, "VW", 3)) == ([2], [12, 13]), (v6["pub"]["VW_common_band"], always_fail("pub", "VW"), vals("pub", 11, "VW", 3)))
claim("§7 VW", "base band [-0.185, +0.064360427]: same 8 fail; restart 11 within limit 7-8",
      v6["base"]["VW_common_band"] == [-0.185, 0.064360427] and always_fail("base", "VW") == [3, 4, 6, 8, 9, 10, 11, 12] and vals("base", 11, "VW", 3) == [7, 8],
      (v6["base"]["VW_common_band"], always_fail("base", "VW"), vals("base", 11, "VW", 3)))
claim("§7 VW", "bounded band [-0.186, +0.062761679]: 2 and 10 fail",
      v6["bounded"]["VW_common_band"] == [-0.186, 0.062761679] and always_fail("bounded", "VW") == [2, 10] and always_pass("bounded", "VW") == [1, 3, 4, 5, 6, 7, 8, 9, 11, 12],
      (v6["bounded"]["VW_common_band"], always_fail("bounded", "VW")))
claim("§7 invariant", "base restart 9 fails in every scenario (AC, AC-T, VM-1, VM-2, VM-3, VW)",
      d60("base", 9, "OBS") == ["FAIL"] and d60("base", 9, "VM") == ["FAIL"] and d60("base", 9, "VW") == ["FAIL"] and all(v7["base"]["9"][s]["witness_values"] == [True] for s in ("OBS", "L", "A3")), "")
claim("§7 v6 fidelity", "v6 cross-check against the full pipeline: 0 mismatches of 12 per run", all(v6[r]["fidelity_mismatches_of_12"] == 0 for r in R), [v6[r]["fidelity_mismatches_of_12"] for r in R])
# ---- §7 Method / §7.1 (v8, v8b, v8c)
nb = sum(v8[r]["n_breakpoints"] for r in R); nd = sum(len(v8[r]["floatbeta_not_below"]) for r in R)
claim("§7 Method", "171,247 breakpoint entries", nb == 171247, nb)
claim("§7 Method", "no point value outside its two adjacent intervals; no reported result set changed",
      all(v8[r]["outside_adjacent"] == [] and v8[r]["result_set_changes"] == [] for r in R), [(len(v8[r]["outside_adjacent"]), len(v8[r]["result_set_changes"])) for r in R])
claim("§7 Method / §7.1", "1,123 disagreement entries (float(beta) takes the value of the interval above)", nd == 1123, nd)
above = all(d[6] == d[5] for r in R for d in v8[r]["floatbeta_not_below"])
claim("§7.1", "at every disagreement float(beta) equals the value of the interval above beta", above, "")
vc = {r: v8b["b"][r]["changing_D60_or_witness"] for r in R}; co = sum(v8b["b"][r]["count_only"] for r in R)
claim("§7.1", "1,089 count-only, 34 verdict-changing", (co, sum(len(vc[r]) for r in R)) == (1089, 34), (co, sum(len(vc[r]) for r in R)))
per = {r: (len(vc[r]), sorted({d[2] for d in vc[r]})) for r in R}
claim("§7.1", "verdict-changing: public-API 17 (restarts 1, 4, 7, 12); base 4 (2, 4, 11); bounded 13 (1, 4, 7)",
      per == {"pub": (17, [1, 4, 7, 12]), "base": (4, [2, 4, 11]), "bounded": (13, [1, 4, 7])}, per)
a_ = {k: sum(v8b["a"][r][k] for r in R) for k in ("subtractions_checked", "not_correctly_rounded", "reduction_mismatches_off_tie", "tie_not_even", "edges_checked", "edges_not_exact")}
claim("§7.1", "320,500 subtractions correctly rounded; 20,664 window edges exact", (a_["subtractions_checked"], a_["edges_checked"], a_["not_correctly_rounded"], a_["reduction_mismatches_off_tie"], a_["tie_not_even"], a_["edges_not_exact"]) == (320500, 20664, 0, 0, 0, 0), a_)
r11 = {r: [d for d in v8[r]["floatbeta_not_below"] if d[2] == 11] for r in R}
v11 = {r: [d for d in vc[r] if d[2] == 11] for r in R}
pb = sorted(float(d[3]) for d in r11["pub"])
claim("§7.1", "restart 11, public-API: 64 disagreements, 0 verdict-changing, all AC (OBS), beta -148.547 .. -85.547",
      len(r11["pub"]) == 64 and v11["pub"] == [] and all(d[0] == "C" and d[1] == "OBS" for d in r11["pub"]) and (pb[0], pb[-1]) == (-148.547, -85.547), (len(r11["pub"]), len(v11["pub"]), pb[:1] + pb[-1:]))
bd = r11["base"]; bkinds = sorted((d[0], d[1], d[3]) for d in bd)
claim("§7.1", "restart 11, base: 31 disagreements; 1 verdict-changing (W, AC-T, beta -143.116); 28 AC incl. -0.123 and -143.116; 1 VM-3 and 1 VW at -0.123",
      len(bd) == 31 and [(d[0], d[1], d[3]) for d in v11["base"]] == [("W", "OBS", "-143.116")]
      and sum(1 for d in bd if (d[0], d[1]) == ("C", "OBS")) == 28 and ("C", "OBS", "-0.123") in bkinds and ("C", "OBS", "-143.116") in bkinds
      and ("C", "VM", "-0.123") in bkinds and ("C", "VW", "-0.123") in bkinds, (len(bd), [(d[0], d[1], d[3]) for d in v11["base"]], sum(1 for d in bd if (d[0], d[1]) == ("C", "OBS"))))
claim("§7.1", "restart 11, bounded: 0 disagreements", r11["bounded"] == [], len(r11["bounded"]))
five = sorted(float(d[3]) for d in r11["pub"] if -90.170 <= float(d[3]) <= 0.2647)
claim("§7.1", "five public-API restart 11 points inside [-90.170, +0.2647]: -89.547 .. -85.547", five == [-89.547, -88.547, -87.547, -86.547, -85.547], five)
ev = sum(1 + 3 * len(v8c[r]["disagreements"]) for r in R if v8c[r]["disagreements"])
allfail = all(v8c[r]["theta0"]["D60"] == "FAIL" and all(p["D60"] == "FAIL" for row in v8c[r]["disagreements"] for p in row["full_pipeline"].values()) for r in R if v8c[r]["disagreements"])
claim("§7.1", "v8c: 287 full-pipeline evaluations (theta = 0 once per run + 3 per restart 11 entry), D60 FAIL at every one", (ev, allfail) == (287, True), (ev, allfail))
distinct = {r: len({0.0} | {float(p["theta"]) for row in v8c[r]["disagreements"] for p in row["full_pipeline"].values()}) for r in R if v8c[r]["disagreements"]}
claim("§7.1", "v8c: 278 distinct (run, theta) values: public-API 193, base 85", (sum(distinct.values()), distinct) == (278, {"pub": 193, "base": 85}), distinct)
row = [x for x in v8c["base"]["disagreements"] if x["kind"] == "W" and x["beta_decimal"] == "-143.116"][0]
claim("§7.1", "base 11 at beta -143.116: float(beta) = -5035446595865281/2^45; full pipeline FAIL at float(beta) and both adjacent doubles",
      row["float_beta_exact"] == "-5035446595865281/35184372088832" and all(p["D60"] == "FAIL" for p in row["full_pipeline"].values()), (row["float_beta_exact"], [p["D60"] for p in row["full_pipeline"].values()]))
claim("§7.1", "base 11 at beta -143.116: interval below (-143.117, -143.116], above (-143.116, -142.898]",
      (row["interval_below"], row["interval_above"]) == (["-143.117", "-143.116"], ["-143.116", "-142.898"]), (row["interval_below"], row["interval_above"]))
det = v8["pub_T11_detail"]
claim("§7 Method", "public-API 11 float transition: tie at -158.82599985599518; x_f - (T_f + 75) = -158.82599997520447",
      det["x_f_minus_edge_f"] == "-158.82599997520447" and any(p == "-158.82599985599518" for _, p, v in det["ties"]), (det["x_f_minus_edge_f"], det["ties"][:4]))
claim("§7.3", "witness over [-90.170, +0.2647]: 9,617 points; alignment +0 s witnesses at every point; codes R2/R2, R2/R3, R3/R3",
      det["witness_points_evaluated"] == 9617 and 0 in det["alignments_witnessing_at_every_point"] and sorted(map(tuple, det["step_codes_for_those_alignments"]["0"])) == [("R2", "R2"), ("R2", "R3"), ("R3", "R3")],
      (det["witness_points_evaluated"], det["alignments_witnessing_at_every_point"], det["step_codes_for_those_alignments"].get("0")))
claim("§7.2 / §7.6 R2", "v8b (d): T-anchored witness at every evaluated point of each V-W band for public-API 11; base 3, 4, 6, 8, 9, 10, 11, 12; bounded 2, 10",
      [v8b["d"][r]["witness_at_every_point"] for r in R] == [[11], [3, 4, 6, 8, 9, 10, 11, 12], [2, 10]], [v8b["d"][r]["witness_at_every_point"] for r in R])
claim("§7.6 R2", "v8b evaluated the base V-W witness over the exact band [-0.185, 0.064360427]", v8b["d"]["base"]["band"] == [-0.185, 0.064360427], v8b["d"]["base"]["band"])
c = v8b["c"]
claim("§7.3", "public-API 11 at theta = 0: steps T and T + 15 code R3; nxt - T = 81.501; loop end T + 75",
      (c["step T+0"]["code_theta0"], c["step T+15"]["code_theta0"], round(c["nxt_minus_T"], 3)) == ("R3", "R3", 81.501), (c["step T+0"]["code_theta0"], c["step T+15"]["code_theta0"], c["nxt_minus_T"]))
n_ok = sum(r[2] for r in rows); print(f"\n{n_ok}/{len(rows)} claims hold")
