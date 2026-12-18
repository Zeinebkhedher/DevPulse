"""TB driver, revision 4 (host). rev3: S4 restarts get verdict NONE (approved Option 1). rev4: bracketed wall/mono pairs at S, R, T, OK and eps (recording only). Usage: tb_run.py <label> <n_restarts> <seed>      -- NOT TO BE RUN BEFORE APPROVAL
Per restart: stop collector -> outage U(30,150) s -> negative control -> T -> launch `docker compose start collector`
-> sequential host probe until the first accepted OTLP metric -> dwell 30 s.
T (historical definition, unchanged): host wall clock read immediately before launching the docker compose start CLI.
R1: the monotonic reference T_mono is read immediately BEFORE T_wall; every primary duration is monotonic, from T_mono.
Wall/monotonic relation recorded at stop (S), at T, and at acceptance; a jump only flags the restart for the VM cross-check.
Stop conditions S1-S5 abort the run (record + exit 2); the post-run checks are in tb_analyze.py."""
import json, os, random, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import otlp_probe as P
LABEL, N, SEED = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
DC = ["docker", "compose", "-p", "tbq35", "-f", os.path.join(HERE, "compose.tb.yaml")]
ADDR, DEADLINE_S, U_LIMIT_MS, RTT_LIMIT_MS, JUMP_FLAG_MS, DWELL_S = "127.0.0.1:14317", 5.0, 50.0, 50.0, 5.0, 30
OUT = os.path.join(HERE, "out", f"{LABEL}.jsonl"); rng = random.Random(SEED)
f = open(OUT, "x")   # never overwrite an evidence file
def rec(o): f.write(json.dumps(o) + "\n"); f.flush()
def abort(code, why, **kw): rec({"type": "ABORT", "code": code, "why": why, **kw}); print(f"ABORT {code}: {why}", flush=True); sys.exit(2)
def wm(): m = time.monotonic_ns(); w = time.time_ns(); return w - m       # wall - monotonic offset, ns
def hread():   # rev4: (wall, mono_before, mono_after); h = wall - (m1+m2)/2, read half-width (m2-m1)/2
    m1 = time.monotonic_ns(); w = time.time_ns(); m2 = time.monotonic_ns(); return w, m1, m2
def hval(w, m1, m2): return w - (m1 + m2) / 2, (m2 - m1) / 2
def running():
    o = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", "tbq35-collector-1"], capture_output=True, text=True)
    return o.stdout.strip() == "true"
def rel(a, t0): return {k: (v - t0) / 1e6 if k.endswith("_mono") else v for k, v in a.items()}   # *_mono -> ms after t0
rec({"type": "meta", "label": LABEL, "n": N, "seed": SEED, "addr": ADDR, "attempt_timeout_s": P.TIMEOUT_S, "spacing_s": P.SPACING_S,
     "deadline_s": DEADLINE_S, "u_limit_ms": U_LIMIT_MS, "rtt_limit_ms": RTT_LIMIT_MS, "jump_flag_ms": JUMP_FLAG_MS,
     "outage_s": [30, 150], "dwell_s": DWELL_S, "threshold_s": 0.6, "wall_minus_mono_ns": wm()})
pos = P.attempt(ADDR, P.request("tb-probe-host", "tb_probe_host", f"{LABEL}-pos", 0))
rec({"type": "control", "kind": "positive", "trial": f"{LABEL}-pos", **pos})
if not pos["ok"]: abort("S2", "positive control failed")
for i in range(1, N + 1):
    trial = f"{LABEL}-{i:02d}"; outage = round(rng.uniform(30, 150), 3)
    wm_S = wm(); S_wall, S_mono, S_mono2 = hread()
    p = subprocess.run(DC + ["stop", "collector"], capture_output=True, text=True)
    R_wall, R_mono, R_mono2 = hread()
    if p.returncode != 0 or running(): abort("S1", "compose stop failed or collector still running", trial=trial, rc=p.returncode, err=p.stderr[-500:])
    time.sleep(outage)
    neg = P.attempt(ADDR, P.request("tb-probe-host", "tb_probe_host", trial, -1))
    if neg["ok"]: abort("S2", "negative control accepted while collector stopped", trial=trial)
    time.sleep(P.SPACING_S)
    # --- R1: monotonic reference first, then the historical wall-clock T, then launch the CLI
    T_mono = time.monotonic_ns(); T_wall = time.time_ns(); T_mono2 = time.monotonic_ns()   # D uses T_mono (read first)
    proc = subprocess.Popen(DC + ["start", "collector"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    launched = time.monotonic_ns(); wm_T = T_wall - T_mono
    attempts, ok = [], None
    while time.monotonic_ns() - T_mono < DEADLINE_S * 1e9:
        a = P.attempt(ADDR, P.request("tb-probe-host", "tb_probe_host", trial, len(attempts) + 1)); a["k"] = len(attempts) + 1
        attempts.append(a)
        if a["status"] == "OK" and a["rejected"]: abort("S5", "Export OK with rejected data points", trial=trial)
        if a["ok"]: ok = a; break
        time.sleep(P.SPACING_S)          # next attempt starts 5 ms after the previous one completed
    wm_A = (ok["recv_wall"] - ok["recv_mono"]) if ok else None
    out, err = proc.communicate(timeout=60); cli_done = time.monotonic_ns()
    r = {"type": "trial", "trial": trial, "i": i, "outage_s": outage, "S_wall_ns": S_wall, "R_wall_ns": R_wall, "T_wall_ns": T_wall,
         "stop_cli_ms": (R_mono - S_mono) / 1e6, "launch_ms": (launched - T_mono) / 1e6, "start_cli_rc": proc.returncode,
         "start_cli_ms": (cli_done - T_mono) / 1e6, "wm_S_ns": wm_S, "wm_T_ns": wm_T, "wm_A_ns": wm_A,
         "neg_control": rel(neg, T_mono), "attempts": [rel(a, T_mono) for a in attempts], "max_inflight": P.max_inflight}
    if proc.returncode != 0 or not running(): rec(r); abort("S1", "compose start failed or collector not running", trial=trial, err=err.decode()[-500:])
    if ok is None: rec(r); abort("S3", f"no accepted OTLP metric within {DEADLINE_S} s of T", trial=trial)
    lf = attempts[-2] if len(attempts) > 1 else None
    D_upper = (ok["recv_mono"] - T_mono) / 1e9
    U = (ok["recv_mono"] - (lf["send_mono"] if lf else T_mono)) / 1e6
    jump = max(abs(wm_T - wm_S), abs(wm_A - wm_T)) / 1e6
    rtt = (ok["recv_mono"] - ok["send_mono"]) / 1e6
    hS, wS = hval(S_wall, S_mono, S_mono2); hR, wR = hval(R_wall, R_mono, R_mono2); hT, wT = hval(T_wall, T_mono, T_mono2)
    hA, wA = hval(ok["recv_wall"], ok["recv_mono"], ok["recv_mono2"])
    eps = max(abs(hS - hT) + wS, abs(hR - hT) + wR, abs(hA - hT) + wA) + wT        # ns; magnitude, sampled instants only
    valid = rtt <= RTT_LIMIT_MS and U <= U_LIMIT_MS          # rev3: Option 1 -- no verdict unless the measurement is within limits
    r.update({"D_upper_s": D_upper, "D_accept_lo_s": (ok["send_mono"] - T_mono) / 1e9, "D_ready_lo_s": ((lf["send_mono"] if lf else T_mono) - T_mono) / 1e9,
              "success_rtt_ms": rtt, "U_ms": U, "wall_jump_ms": jump, "eps_ms": eps / 1e6, "xcheck_excluded": eps / 1e6 > JUMP_FLAG_MS,
              "pairs_ns": {"S": [S_wall, S_mono, S_mono2], "R": [R_wall, R_mono, R_mono2], "T": [T_wall, T_mono, T_mono2],
                           "OK": [ok["recv_wall"], ok["recv_mono"], ok["recv_mono2"]]},
              "verdict": ("PASS" if D_upper <= 0.600 else "FAIL") if valid else "NONE (S4: uncertainty above limit)"})
    rec(r)
    print(f"{trial}: D {D_upper:.3f}s U {U:.1f}ms rtt {rtt:.1f}ms attempts {len(attempts)} jump {jump:.2f}ms {r['verdict']}", flush=True)
    if not valid: abort("S4", "measurement uncertainty above limit; no verdict issued for this restart", trial=trial, U_ms=U, rtt_ms=rtt)
    time.sleep(DWELL_S)
rec({"type": "end", "wall_minus_mono_ns": wm(), "max_inflight": P.max_inflight}); print("DONE", flush=True)
