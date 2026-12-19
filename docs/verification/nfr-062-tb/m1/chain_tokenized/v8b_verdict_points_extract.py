import json
o = json.load(open("audit_points_v8b.json"))
print("Breakpoints where the exact-decimal value (interval below) and the float evaluator at float(beta) give different verdicts.")
print("kind C = full classification (D60 verdict shown), W = T-anchored witness. Each is a single offset; both neighbours are reported results.")
for run in ("pub", "base", "bounded"):
    for kind, sc, i, b, below, above, atf in o["b"][run]["changing_D60_or_witness"]:
        f = (lambda s: eval(s)[0]) if kind == "C" else (lambda s: s)
        print(f"  {run:7s} restart {i:2d} {kind} {sc:3s} beta = {b:>9s} s: decimal {f(below)}, float(beta) {f(atf)} (interval above: {f(above)})")
