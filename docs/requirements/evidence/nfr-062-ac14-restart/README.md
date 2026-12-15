# NFR-062 / FR-117 AC14: Collector restart experiments

Evidence for **NFR-062** and decision **D58** in Section 5 (`../../05-non-functional-requirements.md`).
These are throwaway experiments with stand-in services. They are **not** DevPulse code and **not** the formal NFR-062 test.

## Purpose

FR-117 AC14 says that after the OTel Collector recovers, the telemetry collection state returns to `healthy` "within 2 steps". With the 15 s demo profile (NFR-062), recovery depends on how quickly the demo services' metrics reach the restarted Collector. D58 proposes bounding the OTLP exporter's retries and reconnect backoff to make that fast. These experiments test whether it is enough.

The acceptance reading used for D58 is **D60 (Option B)**: at most **one** non-`healthy` step before the first `healthy` step, counting detection steps that start at or after the Collector restart request, at **every** one of the 15 possible step alignments.

## The two experiments

| Folder | SDK | How the bounded behaviour was obtained | Status |
|---|---|---|---|
| [`public-api-sdk-1.46.1/`](public-api-sdk-1.46.1/) | OpenTelemetry Python 1.46.1, grpcio 1.86.1 | **Public APIs only**: exporter `timeout=5` (total retry deadline) and `channel_options` capping the gRPC reconnect backoff at 5 s | **The evidence for D58** |
| [`sdk-1.29.0-private-internals/`](sdk-1.29.0-private-internals/) | OpenTelemetry Python 1.29.0, grpcio 1.86.1 | Patched a **private** SDK function (`_create_exp_backoff_generator`) and replaced the private `exporter._client` | **Historical only. Cannot establish D58** |

### Why the SDK 1.29.0 experiment is historical

- It relied on private SDK internals. D58 requires public SDK and gRPC APIs only, so a result obtained by patching internals says nothing about a configuration D58 allows.
- Its trials were first judged with a looser reading of AC14 (at most 2 non-`healthy` steps) than D60.
- It is kept only as the record of how the recovery problem was found. It compared SDK defaults (`base` stack) with the patched configuration (`bounded` stack), and both ran in parallel on one host.

## Result of the public-API experiment

12 Collector restarts (outages of 30–150 s with random timing offsets), each evaluated at all 15 alignments under D60:

- **11 of 12 restarts passed.** Restart 11 **failed** at 2 of its 15 alignments (+0 s and +1 s), with 2 non-`healthy` steps before the first `healthy` step.
- Worst case: 2 non-`healthy` steps; worst recovery 46 s after the restart request (end of the first `healthy` step).
- 768 steps lying entirely within the outages (from 12 s after each stop request) were checked: **0** were `healthy`.
- No relapse after recovery (checked within 75 s of each restart request).

**Conclusion: the configuration does not satisfy AC14 under D60, so D58 is not satisfied.** In restart 11, the first Collector scrape containing accepted demo metrics came 16.2 s after the restart request. The fixed 10 s export interval (FR-003) and the fixed 10 s health-scrape interval (FR-117) leave too little margin. See NFR-062 for the documented conflict.

## Reproducing the evaluation offline

Every figure reported above can be reproduced offline from the archived raw samples, without rerunning the trials. Python 3 with the standard library is enough. Docker and Prometheus are not needed. Run from the repository root:

```sh
cd docs/requirements/evidence/nfr-062-ac14-restart/public-api-sdk-1.46.1
python3 -I ac14_eval2.py 1 --json raw_samples_pub.json   # Option B (limit 1): every trial, 1/12 failing
python3 -I review_readings.py raw_samples_pub.json       # 15 alignments per trial; reading A 12/12, reading B 11/12

cd ../sdk-1.29.0-private-internals
python3 -I review_readings.py raw_samples_base.json      # SDK defaults: reading A 9/12, reading B 4/12
python3 -I review_readings.py raw_samples_bounded.json   # patched internals: reading A 12/12, reading B 10/12
```

Reading A means at most 2 non-`healthy` steps; reading B (D60) means at most 1. Scripts must be run from their own folder: they load `ac14_eval.py` from the current directory.

**Platform note:** `review_readings.py` opens `/dev/null`, which exists on macOS and Linux. On Windows, run it under WSL or a similar POSIX environment. `ac14_eval2.py` has no such reference.

**What this covers.** For the public-API run:
- pass/fail per trial
- non-`healthy` step counts at all 15 alignments
- recovery times
- the first post-restart H2 sample time
- the 768 outage steps with 0 false `healthy`
- 0 relapses

It also covers the historical figures under both readings.

`raw_samples_*.json` holds the raw Prometheus samples of the four FR-117 health signals (H1–H4) over the whole run, plus the trial log. The FR-117 rule core is `ac14_eval.py`. `ac14_eval2.py` and `review_readings.py` execute its rules unchanged, so offline and live evaluations apply identical rules.

### Requires live Docker / Prometheus data

- `ac14_eval.py`, `per_alignment.py`, `ac14_detail.py` and `ac14_margin.py` query a running Prometheus (`<prometheus_url> <trials log>`). They were run against the experiment stacks, which are now stopped.
- Prometheus ran with `--storage.tsdb.retention.time=2d`, so the live data will be discarded if those containers are ever started again after that period. The JSON files are the durable record.
- Re-running the trials (`docker compose -f <compose file> build`, then `./trials.sh <variant>`) produces **new** samples, not the same ones. These are real-time experiments with random offsets.
- **Do not rerun the trials inside the committed evidence folders.** `trials.sh` empties its trial log (`trials_<variant>.log`) in its own folder before writing to it, so a rerun there overwrites the archived log. Copy the experiment folder to a separate working directory outside the repository, and run it there.

## Provenance

- **Runs** (host clock, UTC): historical 2026-12-15 18:23–18:59, public-API 19:25–20:00. The two historical stacks ran in parallel; the public-API stack ran afterwards, alone.
- **Copied unchanged** from a temporary working directory: the 32 entries whose `MANIFEST.tsv` origin is 'copied from scratchpad' (the name of that directory). Each was verified by SHA-256 against its source. The manifest gives the origin of the other entries: environment snapshots captured after the runs, container logs extracted after the run, and this README.
- **`README.md` (this file)** is documentation, not evidence. It was revised after archiving to prepare the repository for publication. Its `MANIFEST.tsv` entry records the hash of the original version, so this file no longer matches that entry. The original version is kept in the Git history. Every other manifest entry still applies.
- `config_hashes_before.txt` holds the configuration hashes taken before the public-API run. They were re-checked after the run and matched. The output of that re-check isn't archived, but the check can be repeated: `shasum -a 256 -c config_hashes_before.txt` in this folder compares them with the archived files, whose `MANIFEST.tsv` hashes match.
- **Extracted afterwards:** `sdk-1.29.0-private-internals/container_logs/` was taken with `docker logs --timestamps` from the stopped `ac14_base-*` and `ac14_bounded-*` containers, without starting or changing them. Each container ran the image its tag still points to. The `app.py` inside every image is byte-identical to the `gen/app.py` here.
- `review_readings.py` is **duplicated on purpose** (identical bytes in both folders), so each experiment folder is self-contained.

## Environment limitations

- `ENVIRONMENT_captured_after_run.txt` and each folder's `environment_captured_after_run.txt` were **captured after the experiments**, from the same host, Docker engine and cached images, not during the runs.
- The Dockerfiles pin the OpenTelemetry packages and grpcio, but not transitive dependencies, and they reference base images by tag. The exact versions and digests in use are recorded in the environment files.
- Single host: macOS on arm64, Docker Desktop (linux/arm64). Timing results depend on host load and Collector start-up time.
- Stand-in services export **metrics only**, in Python. Real DevPulse services also export traces and logs and may behave differently.
- Service logs record failed exports, not successful ones. Post-restart export times are therefore inferred from the last failure times and the SDK's export loop.

## Not archived

- **Capture procedure.** The commands that exported the Prometheus samples into `raw_samples_*.json` are not archived. Neither are the commands that captured the public-API run's `collector.log` and `svc_*.log` files. The archived files are the record of the data, but those export steps can't be repeated exactly from this archive. `MANIFEST.tsv` records how the `container_logs/` files and the environment snapshots were obtained.
- **Checks that were only printed to the terminal:**
  - the static check that `gen/app.py` uses no private SDK names
  - the pip `RECORD` hash check of the installed SDK files
  - the effective exporter settings
  - a one-restart smoke test (not counted as a trial)

  They can be repeated against the images while those exist.
- **Lost runs:** an interrupted first run on 2026-12-14 and an earlier 30-minute sampling experiment, both lost when the temporary directory was cleared. Section 5 cites neither.
