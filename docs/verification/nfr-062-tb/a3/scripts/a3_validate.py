"""A3 step 4: validate the A3 package and its surroundings (offline, standard library; writes only to a temporary folder).

Checks: static source checks; input and package hashes; logs against JSON; M1's own checks; the requirement validators; nothing outside a3/
changed against the base commit. Exit 0 = every check passed, 1 = at least one failed. Run from the repository root.
The hash of this script's own published log is not checked here (the log cannot contain its own hash); SHA256SUMS lists it.
Usage: python3 -I -B docs/verification/nfr-062-tb/a3/scripts/a3_validate.py"""
import ast, collections, hashlib, json, os, re, subprocess, sys, tempfile
BASE = "5ef2c083f684742d0e583762661d7df66568b935"; T = "docs/verification/nfr-062-tb/"; A, M = T + "a3/", T + "m1/"; E = "docs/requirements/evidence/nfr-062-ac14-restart/"; OWN = "results/a3_validate.log.txt"
bad = 0
def check(name, ok, info=""):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", name, info)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def run(*c): r = subprocess.run(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); return r.returncode, r.stdout
def nodup(p):
    d = dict(p); assert len(d) == len(p), "duplicate JSON key"; return d
# 1. sources
for f in sorted(os.listdir(A + "scripts")):
    src = open(A + "scripts/" + f).read(); t = ast.parse(src); dup, dead, defs = [], [], collections.Counter()
    for x in ast.walk(t):
        if isinstance(x, ast.Dict): dup += [x.lineno for c in collections.Counter(ast.dump(k) for k in x.keys if k is not None).values() if c > 1]
        if isinstance(x, ast.FunctionDef): defs[x.name] += 1
        for b in ("body", "orelse"):
            L = getattr(x, b, None)
            if isinstance(L, list): dead += [q.lineno for p, q in zip(L, L[1:]) if isinstance(p, (ast.Return, ast.Raise, ast.Continue, ast.Break))]
    long_ = collections.Counter(l.strip() for l in src.splitlines() if len(l.strip()) > 40); rep = [l[:60] for l, c in long_.items() if c > 1]
    check(f"static {f}: no duplicate keys or functions, unreachable statements or repeated lines", not (dup or dead or rep or [k for k, c in defs.items() if c > 1]), [dup, dead, rep] if dup or dead or rep else "")
# 2. hashes
check("evidence MANIFEST.tsv has the SHA-256 recorded in rev5.5", sha(E + "MANIFEST.tsv") == "565511be7dc0aacdd77af2d3183bf4b7761352430ef1a0be130f5ad0125db4d1" and sha(E + "MANIFEST.tsv") in open(T + "PROTOCOL_TB_rev5_5_PROPOSED.md").read())
rows = [l.split("\t")[:3] for l in open(E + "MANIFEST.tsv").read().splitlines()[1:]]; diff = [p for p, _, h in rows if sha(E + p) != h]
check("evidence files against MANIFEST.tsv: only README.md differs (documented there)", diff == ["README.md"], f"{len(rows) - len(diff)} of {len(rows)} match")
for d in (T, M, A):
    L = [(l[:64], l[66:]) for l in open(d + "SHA256SUMS").read().splitlines()]; w = [p for h, p in L if not (d == A and p == OWN) and (not os.path.exists(d + p) or sha(d + p) != h)]
    check(f"{d}SHA256SUMS", not w, f"{len(L) - len(w)} of {len(L)} OK" if d != A else f"{len(L) - 1 - len(w)} of {len(L) - 1} OK; this script's own log is listed but not checked here")
    if d == A: have = sorted(os.path.relpath(os.path.join(r, f), A) for r, _, fs in os.walk(A) for f in fs); check("a3 SHA256SUMS lists every a3 file", set(have) | {OWN} == {p for _, p in L} | {"SHA256SUMS"}, f"{len(L)} files")
# 3. JSON and logs
q = json.load(open(A + "results/a3_impact.json"), object_pairs_hook=nodup); json.load(open(A + "results/a3_clock_events.json"), object_pairs_hook=nodup)
lines = open(A + "results/a3_impact.log.txt").read().splitlines(); seen, miss = collections.Counter(), 0
for l in lines[1:-1]:
    sec, rest = l.split(" ", 1); k = max((k for k in q[sec] if rest.startswith(k + " ")), key=len, default=None); ok = k is not None and json.loads(rest[len(k) + 1:]) == q[sec][k]; miss += not ok; seen[sec] += 1
check("impact log and JSON agree entry by entry", miss == 0 and all(seen[s] == len(q[s]) for s in seen) and set(seen) == {s for s in q if isinstance(q[s], dict)} - {"inputs_sha256"}, f"{sum(seen.values())} entries")
check("impact and clock-event logs end with exit 0", all(open(A + f"results/{x}.log.txt").read().endswith("\nexit 0\n") for x in ("a3_impact", "a3_clock_events")))
check("impact inputs recorded in the JSON still have the same hashes", all(sha({"evidence": E, "m1": M, "a3": A}[k.split("/", 1)[0]] + k.split("/", 1)[1]) == h for k, h in q["inputs_sha256"].items()), f"{len(q['inputs_sha256'])} files")
s = q["summary"]; z = ("pointwise", "D60", "limit2", "witness", "new_value")
check("VW, VM-3 and amplitude: 0 changes of any kind", not any(s[k][f] for k in ("observed VW superset", "observed VM-3", "amplitude") for f in z), [s[k]["evaluated"] for k in ("observed VW superset", "observed VM-3", "amplitude")])
check("AC: no D60 outcome that was not already reported", s["observed AC"]["D60_outcomes_not_reported"] == 0, json.dumps(s["observed AC"], sort_keys=True))
check("random fields at eta: 0 verdict changes", s["random_fields_at_eta"]["verdict_changes"] == 0, json.dumps(s["random_fields_at_eta"], sort_keys=True))
rc, o = run(sys.executable, "-I", "-B", A + "scripts/a3_compare.py", "--old", A + "superseded/a3_impact.json", "--new", A + "results/a3_impact.json"); check("a3_compare.py reproduces its published log", rc == 0 and o + "exit 0\n" == open(A + "results/a3_compare.log.txt").read())
with tempfile.TemporaryDirectory() as tmp:
    rc, o = run(sys.executable, "-I", "-B", A + "scripts/a3_clock_events.py", "--evidence", E, "--out", tmp + "/c.json"); check("a3_clock_events.py reproduces its published JSON", rc == 0 and sha(tmp + "/c.json") == sha(A + "results/a3_clock_events.json"))
    os.makedirs(tmp + "/bad"); open(tmp + "/bad/MANIFEST.tsv", "w").write("x\n")
    for n, extra in (("a3_clock_events.py", []), ("a3_impact.py", ["--m1", M, "--events", A + "results/a3_clock_events.json"])):
        rc, o = run(sys.executable, "-I", "-B", A + "scripts/" + n, "--evidence", tmp + "/bad", *extra, "--out", tmp + "/x.json"); check(f"{n} refuses an altered input", rc == 1 and "INPUT HASH MISMATCH" in o and not os.path.exists(tmp + "/x.json"))
    # 4. M1 and requirements
    rc, o = run(sys.executable, "-I", "-B", M + "scripts/m1_summarize.py", "--results", M + "results/a1a2", "--check"); check("M1 m1_summarize.py --check", rc == 0, f"{o.count('OK ')} items OK")
    rc, o = run(sys.executable, "-I", "-B", M + "scripts/m1_vw_witness_check.py", "--evidence", E, "--v8b", M + "results/chain/audit_points_v8b.json", "--out", tmp + "/w.json"); check("M1 VW witness verifier", rc == 0 and sha(tmp + "/w.json") == sha(M + "results/a1a2/vw_witness_check.json"), "output identical to the published file")
for f, args in (("validate_fr.py", ["docs/requirements/04-functional-requirements.md"]), ("validate_nfr.py", [])):
    rc, o = run(sys.executable, "-I", "-B", "docs/requirements/tools/" + f, *args); check(f, rc == 0, next((l for l in o.splitlines() if l.startswith("Summary")), "no summary"))
# 5. scope and hygiene
rc, o = run("git", "diff", "--name-only", BASE, "--", ".", ":(exclude)" + A); check("no tracked file outside a3/ differs from the base commit", rc == 0 and not o.strip(), BASE)
rc, o = run("git", "ls-files", "--others", "--exclude-standard"); check("no untracked file outside a3/", rc == 0 and all(l.startswith(A) for l in o.split()))
txt = "".join(open(os.path.join(r, f)).read() for r, _, fs in os.walk(A) for f in fs if f != "a3_validate.py"); check("no local paths or e-mail addresses in a3/", not re.search(r"/Users/|/private/|/home/|[\w.]+@[\w]+\.\w", txt))
check("status statements present: A3 open, rev5.5 not approved", all(re.search(p, open(A + f).read()) for f in ("A3_EVIDENCE_REPORT.md", "README.md") for p in ("A3 remains (OPEN|open)", "rev5.5 remains PROPOSED / NOT APPROVED")))
print("ALL CHECKS PASSED" if not bad else f"{bad} CHECK(S) FAILED"); sys.exit(bool(bad))
