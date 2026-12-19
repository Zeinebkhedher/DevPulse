"""M1 / B12: rerun the archived section-5 simulation r2_jump_verification.py (offline; no network; writes into a NEW directory).

Takes the path-neutral copy (chain_tokenized/r2_jump_verification.py, one @SCRATCHPAD@ token), substitutes the token with WORK,
runs it with the same interpreter in isolated mode, and prints the SHA-256 of its stdout and of WORK/tb/out/r2_jump_verification.json.
The stdout is compared with the text quoted in the 2026-12-17 transcript (no hash was ever recorded for either output).
Usage: python3 -I -B run_r2_jump_sim.py PATH/chain_tokenized/r2_jump_verification.py NEW_WORK_DIR"""
import hashlib, os, subprocess, sys
src, work = sys.argv[1], os.path.abspath(sys.argv[2])
s = open(src, encoding="utf-8").read(); assert s.count("@SCRATCHPAD@") == 1
os.makedirs(os.path.join(work, "tb", "out"), exist_ok=False)
with open(os.path.join(work, "r2_jump_verification.py"), "x", encoding="utf-8") as f: f.write(s.replace("@SCRATCHPAD@", work))
with open(os.path.join(work, "r2_jump_verification.stdout"), "xb") as out:
    rc = subprocess.run([sys.executable, "-I", "r2_jump_verification.py"], cwd=work, stdout=out, stderr=subprocess.STDOUT).returncode
for p in ("r2_jump_verification.stdout", os.path.join("tb", "out", "r2_jump_verification.json")):
    print(hashlib.sha256(open(os.path.join(work, p), "rb").read()).hexdigest(), p)
sys.exit(rc)
