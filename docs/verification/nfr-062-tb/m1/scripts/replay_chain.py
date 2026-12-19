"""M1 / B12: regenerate the archived audit chain v5 -> v6 -> v7 -> v8 -> v8b (+ verdict points) -> v8c from the tokenized scripts.

Offline and read-only on the evidence: no Docker, no network, no experiment. Writes only inside --work, which must not exist.
Usage: python3 -I -B replay_chain.py --scripts DIR --evidence DIR --work DIR [--steps v5,v6,...]

What it does, in order:
 1. Copies the evidence folder to WORK/evcopy/ and checks every MANIFEST.tsv entry, as the original session did (2026-12-17 09:09Z);
    README.md is the one documented mismatch and is reported, not fixed. The original scripts read evcopy/ and the evidence folder.
 2. Materializes runnable scripts in WORK: token @SCRATCHPAD@ -> WORK, @EVIDENCE@/ -> the evidence folder (absolute, with "/").
 3. ONE behavioural modification, in audit_recheck_v5.py only (asserted exact-once): `import offset_sweep as O, aggregate as A`
    becomes an import of offset_sweep plus a module A that holds ONLY aggregate.summary(), exec'd verbatim from aggregate.py.
    Reason: aggregate.py runs a theta sweep at import time that reads theta.json, which is lost and is not reconstructed. v5 uses
    only A.summary(); the import-time sweep prints to stdout and changes no state that v5 reads. Consequence: audit_recheck_v5.stdout
    cannot reproduce the original (it lacked those printed lines' context anyway and has no recorded hash); audit_recheck_v5.json can.
 4. Runs each step with this interpreter and `-I`, cwd = WORK, capturing output exactly as the recorded commands did:
      v5   : python3 -I audit_recheck_v5.py > audit_recheck_v5.stdout 2>&1                          (transcript L1140)
      v6   : python3 -I audit_exact_v6.py 2>&1 | grep -v "^==\\|^   theta" | tee audit_exact_v6.stdout (L1519)
      v7   : python3 -I audit_exact_v7.py 2>&1 | grep -v "^==\\|^   theta" | tee audit_exact_v7.stdout (L1640)
      v8   : python3 -I audit_points_v8.py > audit_points_v8.stdout 2>&1                           (L1737; second run)
      v8b  : python3 -I audit_points_v8b.py 2>&1 | grep -v "^==\\|^   theta" | tee audit_points_v8b.stdout (L1811)
      vp   : python3 -I - < v8b_verdict_points_extract.py | tee audit_points_v8b_verdict_points.txt  (L1827)
      v8c  : python3 -I audit_points_v8c.py > audit_points_v8c.stdout 2>&1                         (L1890)
 5. Hashes every output and compares it with the hash recorded on 2026-12-17 (session transcript or §7.4 / UNAVAILABLE.md).
Nothing is adjusted to match: a mismatch is reported as a mismatch."""
import argparse, hashlib, os, re, shutil, subprocess, sys, time
RECORDED = {  # output file -> (recorded SHA-256 or None, where it was recorded)
    "audit_recheck_v5.json": ("47034bc52d38b274ea80177f3a191841fd9dcacddcfc809cd6635443ac37abd4", "transcript L1334 (shasum, 2026-12-17T19:05Z)"),
    "audit_recheck_v5.stdout": (None, "never hashed"),
    "audit_exact_v6.json": ("913564fbbca7059a524c4bb928c0e02559c4147c7113b661be30faa3b38d5f1e", "transcript L1520 (shasum after the run)"),
    "audit_exact_v6.stdout": (None, "not hashed individually; full text quoted in transcript L1520"),
    "audit_exact_v7.json": ("abbdbed9a01e8d1f9ff091f6b15594ecf3454cbec01e47e708eeda3e65fcdcc5", "transcript L1648 (shasum after the run)"),
    "audit_exact_v7.stdout": (None, "not hashed individually; full text quoted in transcript L1648"),
    "audit_points_v8.json": ("c4d2f928eda5393b0eaa1ec2830a7fde884cae0933b33e51abecb6dfd801453d", "rev5.5 §7.4 / rev5.3 UNAVAILABLE.md"),
    "audit_points_v8.stdout": ("6ef4ca821e67b8ddd681fa6b270d2fdf365a47dde8b6e0ed664b4a9921c897cc", "rev5.5 §7.4 / rev5.3 UNAVAILABLE.md"),
    "audit_points_v8b.json": ("3cecaf9b009c511e444d8fcc84d05f344b8c18e4febff5f56c92d315e39b2c69", "rev5.5 §7.4 / rev5.3 UNAVAILABLE.md"),
    "audit_points_v8b.stdout": ("9d4dd27a5fa19c04b5b4ad6b093e60adf607f023109bb942e0b25efd56263042", "rev5.5 §7.4 / rev5.3 UNAVAILABLE.md"),
    "audit_points_v8b_verdict_points.txt": ("3bdf4f380789e6ab51dd1dd1a3d9b218e2ae40c443307c9dcc23caa5526fa139", "rev5.5 §7.4 / §7.7"),
    "audit_points_v8c.json": ("1cd9ac23a3f215cae9211b73e6033847206061caa6aa940844b664ea98770524", "rev5.5 §7.4 / rev5.3 UNAVAILABLE.md"),
    "audit_points_v8c.stdout": ("d95fa45f9728f2c7f1b8471c785e6df60517633db0d9d9ea677b1269fc0eb8f7", "rev5.5 §7.4 / rev5.3 UNAVAILABLE.md"),
}
STEPS = [("v5", "audit_recheck_v5.py", "raw", ["audit_recheck_v5.json", "audit_recheck_v5.stdout"]),
         ("v6", "audit_exact_v6.py", "filter", ["audit_exact_v6.json", "audit_exact_v6.stdout"]),
         ("v7", "audit_exact_v7.py", "filter", ["audit_exact_v7.json", "audit_exact_v7.stdout"]),
         ("v8", "audit_points_v8.py", "raw", ["audit_points_v8.json", "audit_points_v8.stdout"]),
         ("v8b", "audit_points_v8b.py", "filter", ["audit_points_v8b.json", "audit_points_v8b.stdout"]),
         ("vp", "v8b_verdict_points_extract.py", "stdin", ["audit_points_v8b_verdict_points.txt"]),
         ("v8c", "audit_points_v8c.py", "raw", ["audit_points_v8c.json", "audit_points_v8c.stdout"])]
STDOUT_NAME = {"v5": "audit_recheck_v5.stdout", "v6": "audit_exact_v6.stdout", "v7": "audit_exact_v7.stdout", "v8": "audit_points_v8.stdout",
               "v8b": "audit_points_v8b.stdout", "vp": "audit_points_v8b_verdict_points.txt", "v8c": "audit_points_v8c.stdout"}
V5_OLD = "import offset_sweep as O, aggregate as A\n"
V5_NEW = ("import offset_sweep as O, types as _types   # M1 replay: A holds only aggregate.summary(), exec'd verbatim (see replay_chain.py)\n"
          "A = _types.ModuleType(\"aggregate\"); _asrc = open(\"@SCRATCHPAD@/aggregate.py\").read()\n"
          "exec(\"import json, re, sys\\n\" + _asrc[_asrc.index(\"def summary(o):\"):_asrc.index(\"for run, path in O.RAW.items():\")], A.__dict__)\n")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
def grep_v(data):  # grep -v "^==\|^   theta": drop matching lines; grep terminates its last output line with "\n"
    lines = data.split(b"\n")
    if lines and lines[-1] == b"": lines = lines[:-1]
    kept = [l for l in lines if not (l.startswith(b"==") or l.startswith(b"   theta"))]
    return b"".join(l + b"\n" for l in kept)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--scripts", required=True); ap.add_argument("--evidence", required=True)
    ap.add_argument("--work", required=True); ap.add_argument("--steps", default=",".join(s[0] for s in STEPS)); a = ap.parse_args()
    work, ev = os.path.abspath(a.work), os.path.abspath(a.evidence); os.makedirs(work)   # fails if it exists
    shutil.copytree(ev, os.path.join(work, "evcopy"))
    mism = []
    for line in open(os.path.join(work, "evcopy", "MANIFEST.tsv"), encoding="utf-8").read().splitlines()[1:]:
        p, _, h, *_ = line.split("\t")
        if sha(os.path.join(work, "evcopy", p)) != h: mism.append(p)
    print(f"evcopy: {len(mism)} MANIFEST mismatch(es): {mism} (README.md is the documented exception)", flush=True)
    assert mism == ["README.md"], mism
    for _, name, _, _ in STEPS:
        t = open(os.path.join(a.scripts, name), encoding="utf-8").read()
        if name == "audit_recheck_v5.py":
            assert t.count(V5_OLD) == 1; t = t.replace(V5_OLD, V5_NEW)
        t = t.replace("@EVIDENCE@/", ev + "/").replace("@SCRATCHPAD@", work)
        with open(os.path.join(work, name), "x", encoding="utf-8") as f: f.write(t)
    for helper in ("offset_sweep.py", "aggregate.py"):   # imported or read by the step scripts; not run directly
        with open(os.path.join(work, helper), "x", encoding="utf-8") as f:
            f.write(open(os.path.join(a.scripts, helper), encoding="utf-8").read().replace("@EVIDENCE@/", ev + "/").replace("@SCRATCHPAD@", work))
    py = sys.executable; wanted = a.steps.split(",")
    for key, name, mode, outs in STEPS:
        if key not in wanted: continue
        t0 = time.time(); so = os.path.join(work, STDOUT_NAME[key])
        if mode == "raw":
            with open(so, "xb") as f: rc = subprocess.run([py, "-I", name], cwd=work, stdout=f, stderr=subprocess.STDOUT).returncode
        elif mode == "filter":
            p = subprocess.run([py, "-I", name], cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); rc = p.returncode
            with open(so, "xb") as f: f.write(grep_v(p.stdout))
        else:
            with open(os.path.join(work, name), "rb") as src:
                p = subprocess.run([py, "-I", "-"], cwd=work, stdin=src, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); rc = p.returncode
            with open(so, "xb") as f: f.write(p.stdout)
        print(f"[{key}] {name}: exit {rc}, {time.time() - t0:.0f} s", flush=True)
        for o in outs:
            path = os.path.join(work, o)
            if not os.path.exists(path): print(f"   {o}: MISSING", flush=True); continue
            h = sha(path); rec, where = RECORDED[o]
            verdict = "no recorded hash" if rec is None else ("MATCH" if h == rec else "MISMATCH")
            print(f"   {o}\t{os.path.getsize(path)} bytes\t{h}\t{verdict}\t(recorded: {rec or '-'}; {where})", flush=True)
        if rc != 0: print(f"   step {key} failed; stopping", flush=True); sys.exit(1)
if __name__ == "__main__": main()
