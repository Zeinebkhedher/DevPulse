# TB protocol, revision 3 (for review; TB not started)
Changes from rev2 (rev2 kept in tb/rev2/): Option 1 applied (an S4 restart gets verdict NONE and stops TB);
R1 approved as implemented; R2 rewritten with conservative, source-verified inequalities (still not approved; not implemented in code).

## 1. Verdict (unchanged)
D = OK receipt − T_mono (monotonic; T_mono read immediately before the historical wall-clock T, then the compose start CLI is launched).
TB PASS iff all 30 restarts have a verdict and D ≤ 0.600 s, no control failure, no missing/ambiguous measurement,
and every accepted trial metric is in Prometheus (and no negative-control metric is).
A restart with U > 50 ms or OK RTT > 50 ms: verdict NONE, TB stops (S4). Timeout 40 ms, spacing 5 ms after completion.

## 2. Stack, probe, sequence, evidence: as rev2 (tbq35; e0q35 image IDs; config hashes 70923a94…/e247dbae…;
30 restarts; outage U(30,150) s; dwell 30 s; one Export in flight; new channel per attempt; unique trial/attempt labels).

## 3. R2 VM cross-check (diagnostic only; never alters a verdict; restarts with wall-clock jump J > 5 ms excluded)
θ := VM wall clock − host wall clock.
Host stamps (time.time_ns, 1 µs resolution observed): S read before the compose-stop CLI is launched; R read after it returns;
T read before the compose-start CLI is launched; W_ok read after the accepted Export returned.
VM stamps per Collector log event e: d_e = Docker log time (ns); c_e = Collector-displayed time (ms).

Timestamp semantics (verified, see §4):
(T1) c_e = true log-call instant t_e truncated to whole ms  ⇒  c_e ≤ t_e < c_e + 1 ms
(T2) d_e is set by dockerd's copier when it reads the line from the container pipe  ⇒  d_e ≥ t_e
Hence: lower bound on t_e = c_e (no margin); upper bound on t_e = min(d_e, c_e + 1 ms).

Wall-clock margin: J = max(|Δ(wall−mono)| between S and T, between T and acceptance), recorded per restart.
Restarts with J > 5 ms: excluded. Otherwise every lower bound is reduced by J and every upper bound increased by J.

| | Inequality | Directly observed | Inferred from causal ordering | Assumptions | Precision margin |
|---|---|---|---|---|---|
| A1 | θ ≤ min(d_sig, c_sig + 1 ms) − S + J | S (host); d_sig, c_sig of "Received signal from OS" (stopped instance) | SIGTERM is sent only after the CLI was launched, after S; the line is logged after the signal arrives | same kernel clock for Collector and dockerd; S read before launch | +1 ms on c (truncation), d exact; +J |
| A2 | θ ≤ min(d_start, c_start + 1 ms) − T + J | T; d_start, c_start of "Starting otelcol..." (new instance) | the container process starts only after the start CLI was launched, after T | as A1 | +1 ms on c; +J |
| A3 | θ ≥ c_done − R − J | R; c_done of "Shutdown complete." (stopped instance) | the line is logged before the process exits; compose stop returns only after the container stopped; R read after return | compose stop returns only after exit; same clock | none on c (truncation ⇒ t ≥ c); −J |
| B1 | θ ≥ c_grpc − W_ok − J | W_ok; c_grpc of "Starting GRPC server" (new instance) | otlp.go:117 logs before Listen (line 119) and Serve (line 127): no Export can be accepted before t_grpc; OK is received after acceptance | the OK came from this Collector instance (only Docker's forwarder listens on 127.0.0.1:14317; ports checked free); same clock | none on c; −J |

I_A = [A3, min(A1, A2)];  I_B = [B1, +∞);  check: max(A3, B1) ≤ min(A1, A2).
Meaning of a non-empty intersection: at least one constant θ exists under which every documented ordering holds for this restart.
It is a consistency statement only: it does not validate D, does not estimate θ precisely, and cannot detect
inconsistencies smaller than the slack. An empty intersection means that a timestamp, an event match or an assumption is wrong:
the restart is flagged; its verdict is unchanged.
Without B1, R2 reduces to the lifecycle-only check I_A non-empty. It stays valid but is weaker: it tests only the host stop/start
stamps against the Collector lifecycle and says nothing about the probe's acceptance endpoint.
Event matching: exactly one sig/done between S and T and one start/grpc between T and the next S, from distinct
service.instance.id values; otherwise the restart is flagged "event match ambiguous" (zap sampling could drop lines).

## 4. Source verification (Collector image otel/opentelemetry-collector:0.128.0 = sha256:580cc87f…)
Binary /otelcol (sha256 63981c8b…) build info: Go 1.24.4; core v0.128.0 (vcs b0d9e8d7…, unmodified);
module sources downloaded from proxy.golang.org, Go h1 dirhash equal to the binary's build info:
otlpreceiver v0.128.0 h1:i/rupu+E…, service v0.128.0 h1:q/NbVKev…, zap v1.27.0 h1:aJMhYGrd…, configgrpc v0.128.0 h1:DtnN9fhc….
- otlpreceiver/otlp.go:117 Logger.Info("Starting GRPC server"); :119 NetAddr.Listen; :127 go Serve(gln). (matches "otlp.go:117" in the logs)
- service/telemetry/logger.go:18–34: console encoding, EncodeTime = zapcore.ISO8601TimeEncoder; output stderr; sampling on (Initial 10, Thereafter 100 per 10 s).
- zap logger.go:337–339: Entry.Time = clock.Now() in check(), before Write; clock.go:42: time.Now().
- zap encoder.go:141–142: layout "2006-01-02T15:04:05.000Z0700"; console encoder passes a sliceArrayEncoder (no AppendTimeLayout) ⇒ t.Format(layout).
- Go 1.24.4 time/format.go:512–533 appendNano: writes 9 digits then slices to 3 ⇒ truncation (fetched from github.com/golang/go tag go1.24.4; not hash-linked to the binary).
- Docker engine 29.6.1 daemon/logger/copier.go:121 msg.Timestamp = time.Now().UTC() after reading the line (fetched from github.com/moby/moby tag docker-v29.6.1; not hash-linked to the running dockerd).
- Empirical: 388 Collector lines (archive, pilot, validation): Collector-displayed > Docker in 0 lines; Docker − displayed 0.072–2.814 ms.

## 5. Correction to the earlier audit
The audit's A3-type lower bound used Docker time (first version) or Collector time + 1 ms (second version); both were up to
~1–2 ms too strong. Recomputed with A3 = c_done − (T − outage) and upper bounds min(d, c + 1 ms): bands
public-API [−0.1420, +0.1020] s, historical [−0.0950, +0.0628] s. Re-evaluation: no aggregate or per-trial verdict change; the
offset-dependent per-alignment cells are the same as before (pub 5, 6, 8, 10; base 4, 11; bounded 4, 5).
