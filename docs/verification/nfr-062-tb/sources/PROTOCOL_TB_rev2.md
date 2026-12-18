# TB protocol, revision 2 (for review; TB not started)

## Purpose and verdict
For each of 30 Collector restarts: D = conservative host-side duration from T to the first actually accepted OTLP metric.
PASS (whole test) iff every restart has D ≤ 0.600 s, no missing/ambiguous measurement, no control failure, and every accepted trial metric is present in Prometheus.

## Stack (tbq35, approved substitute for e0q35)
Images (verified 2026-12-17, identical IDs to e0q35):
prometheus 78ed1f90…, collector 580cc87f…, order 76331d38…, payment 264d99ec…, inventory ae7e57ba….
Configs: collector.yaml 70923a94…, prometheus.yml e247dbae… (= archived MANIFEST; e0q35's own config files were deleted with its scratchpad and cannot be hashed).
Topology differences from e0q35 (all else identical: commands, entrypoints, SVC env, restart=no, depends_on, read-only config mounts, Prometheus data volume):
1. collector publishes 127.0.0.1:14317→4317 (host probe path; adds Docker Desktop port forwarding to the probe path only)
2. prometheus publishes 127.0.0.1:19095→9090 (post-run queries)
3. project/network name tbq35 / tbq35_default; bind-mount sources in the TB scratch folder
4. host-probe OTLP traffic during restart windows and controls (service.name tb-probe-host, metric tb_probe_host)
The pilot's in-network probe (probevm) is removed. Its stopped container remains (no containers are removed).
e0q35 containers and volume 4fa4ac9d… are never started, modified or removed.

## Commands
- Stack: docker compose -p tbq35 -f compose.tb.yaml up -d ; 90 s warm-up
- Run:   .venv/bin/python -I tb_run.py tb 30 <seed>   (stop/start via docker compose -p tbq35 -f compose.tb.yaml stop|start collector)
- After: docker logs --timestamps for every tbq35 service; tb_analyze.py (Prometheus check, statistics); R2 cross-check (after approval of its rule); SHA-256 manifest
- Stop:  docker compose -p tbq35 -f compose.tb.yaml stop   (never down / rm / volume prune)

## Per-restart sequence (tb_run.py rev2)
1. record wall−mono; S_mono, S_wall; docker compose stop collector; R_mono, R_wall; check not running
2. outage ~ U(30, 150) s (seeded)
3. negative control: one attempt, must fail
4. T_mono = monotonic_ns(); T_wall = time_ns()  [historical T = host wall clock immediately before the CLI launch]; Popen(compose start collector)
5. probe loop: one attempt at a time; next attempt starts 5 ms after the previous attempt completed (channel closed); until OK or 5 s
6. record wall−mono at acceptance (OK receipt); dwell 30 s

## Probe (otlp_probe.py rev2)
One synchronous Export per attempt, single thread, asserted in-flight counter (≤1); brand-new channel per attempt
(local subchannel pool, retries disabled, no shared connection state), closed before the attempt completes; timeout 40 ms.
Acceptance = Export returns OK with 0 rejected data points. Datapoint labels trial=<tb-NN>, attempt=<k> (unique per restart and attempt).

## Quantities (all from the monotonic clock, origin T_mono)
D_upper = OK receipt − T_mono            (verdict; ≥ true acceptance instant; T_mono ≤ T_wall instant, so conservative)
D_accept_lo = OK send − T_mono           (acceptance happened in [send, receipt] of the OK attempt)
D_ready_lo = last failed send − T_mono
U = OK receipt − last failed send        (readiness bracket width)

## R1 wall-clock handling
wall−mono recorded at S, T and acceptance. If |Δ| > 5 ms between S and T or T and acceptance: restart flagged,
excluded from the VM cross-check only. Primary D and verdict are unaffected. No abort for wall-clock jumps.

## Stop conditions (abort the run)
S1 compose stop/start error or wrong running state · S2 positive control fails / negative control accepted ·
S3 no OK within 5 s of T · S4 OK RTT > 50 ms or U > U-limit (see open decision) · S5 OK with rejected points ·
S7 in-flight counter > 1 (assertion).
Post-run (TB invalid, no verdict): any OK attempt missing from Prometheus; any negative-control datapoint present.

## Evidence (scratchpad tb/out/, nothing in the repository)
tb.jsonl (every attempt, controls, wall/mono relations) · tbq35 service logs · Prometheus query exports · analysis output ·
R2 cross-check output (separate file) · MANIFEST_tb.sha256

## Open decision: U limit vs 40 ms timeout (see validation)
