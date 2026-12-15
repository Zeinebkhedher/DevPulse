# DevPulse — Section 4: Functional Requirements

> **Status:** DRAFT v6, awaiting final validation
> **Scope:** v1 only. Builds on validated Sections 1–3 and the Decision Register (D1–D21 validated; D22–D34 approved in the Section 4 reviews).
> **Not included:** database schema, API design, implementation code.

### Revision history

| Version | Changes |
|---|---|
| v1 | First draft (in conversation) |
| v2 | Full template per requirement; technical constraints, NFRs and documentation separated from FRs |
| v3 | Q1–Q10 decisions applied (D22–D31). Circular dependencies removed (FR-009/FR-075, FR-049/FR-050, FR-038/FR-042). FR-066 restored to Should. Detector formulas made deterministic. Webhook attempts vs. retries clarified. Evidence-citation rules extended to recommendations. AI advisory scope clarified. Manual-incident analytics rules added. Delivery log restored to Should per Section 3. Dependency graph checked automatically. |
| v4 | D32–D34 recorded. Two-token GitHub model (FR-010, FR-061, TC-07, TC-08). Configuration semantics documented (§4.0.6). Frozen baseline and anomaly-period exclusion (§4.5.0). New FR-117 (telemetry collection state), so that outages produce `unavailable`/`degraded` and never a false zero throughput. S3 made reproducible: preconditions, unique versions, sync confirmed before the fault. FR-067 window extended to the end of the onset step. All open questions closed. |
| v5 | FR-009 no longer depends on FR-010: FR-009 covers S1/S2, and FR-010 fully specifies S3 using §4.1.1 directly. Frozen-baseline boundary made explicit (the window ends immediately before the onset step). FR-117 now specifies Collector health configuration, signals and fail-safe evaluation rules. Demo metric export interval fixed at 10 s (FR-003). Duplicate and contradictory text removed. Consistency checks re-run with a self-tested validator. |
| v6 | FR-009/FR-010 texts no longer mention each other. Baseline window defined per phase, including after clearing, with the frozen window [onset − CFG-02, onset). FR-117: exact Collector health series H1–H4, exposure, scraping, completeness rules, fail-safe rules R1–R6, and 15 acceptance criteria including an exhaustive 81-case test. Validator extended (duplicate descriptions, duplicate criteria within an FR, decision register) and stored in the repository. |

---

## 4.0 How to read this section

### 4.0.1 Requirement template

| Field | Meaning |
|---|---|
| **ID** | `FR-NNN`, unique and stable. Tests reference it as `FR-NNN.ACn`. |
| **Name** | Short label |
| **Priority** | `Must` / `Should` / `Could`, as validated in Section 3 or approved since |
| **Module** | M1–M14 |
| **Decisions** | Related Decision Register IDs |
| **Depends on** | FRs that must exist for this one to work or be tested. `(optional)` means the dependency is used only if that lower-priority FR is implemented. A Must FR never depends on a Should/Could FR unless marked `(optional)`. |
| **Description** | What the system shall do |
| **Acceptance criteria** | Objective conditions, written to become automated tests |

Marker: 🔁 = changed after v2 (v3–v5). All open questions are resolved (§4.21).

### 4.0.2 Requirement categories

| Category | Prefix | Where |
|---|---|---|
| Functional requirement | `FR-` | §4.1–§4.14 |
| Technical constraint | `TC-` | §4.16 (final validation in Section 5) |
| Non-functional requirement | `NFR-` | Section 5 (candidates in §4.17) |
| Documentation deliverable | `DOC-` | §4.18 |

### 4.0.3 Decisions approved during the Section 4 review

These continue the Decision Register after D21.

| # | Decision | Source |
|---|---|---|
| D22 | Incidents are never resolved automatically. A `signals_recovered` timeline event is recorded instead. | Q1 |
| D23 | MTTD = `detected_at` − `started_at`. MTTR = `resolved_at` − `started_at` for resolved incidents. Manual incidents (no `detected_at`) are excluded from MTTD. | Q2 |
| D24 | AI investigations run asynchronously (**Must**), in-process, with no message broker. Investigations interrupted by a restart are marked failed. | Q3 |
| D25 | Evidence redaction is **Must**, applied before any evidence is sent to an LLM provider. | Q4 |
| D26 | Engineers can tune detectors and trigger GitHub and knowledge-base re-syncs. All other administrative configuration is Admin-only. | Q5 |
| D27 | CFG-01 to CFG-18 are the initial defaults, and their meaning and configuration mechanism are documented. | Q6 |
| D28 | The demo application uses a separate PostgreSQL container, isolated from the platform database. | Q7 |
| D29 | GitHub token via environment configuration (refined into two tokens by D32). Attribution uses service path prefixes, release tags `<service>-v<semver>`, and deployment environments named after the service. | Q8 |
| D30 | Incident grouping rule as defined in FR-050, with a configurable 10-minute default window. | Q9 |
| D31 | SEV1–SEV4 rule table (FR-052); the highest matching severity wins; behavior is defined when no baseline is available. | Q10 |
| **D32** | **Two GitHub tokens**, both supplied only through environment variables and never committed to Git or stored in the database: a **read-only platform token** (`DEVPULSE_GITHUB_TOKEN`), used only by the DevPulse backend for sync, and a **write-limited demo-script token** (`DEMO_GITHUB_TOKEN`), used only by the S3 demo script to create releases and deployments. The backend never receives or reads the demo token. | Q11 |
| **D33** | CFG-19 to CFG-26 approved as initial defaults. Formulas, units, rounding, missing-data handling and configuration mechanism are documented (§4.0.5, §4.0.6). Derived priorities approved: FR-015 Should; FR-065, FR-073, FR-081, FR-090, FR-097 Must. **FR-066 stays Should** (D18). | Q12, Q13 |
| **D34** | **Frozen baseline:** while an anomaly is active, the baseline window ends immediately before the onset step. Observations from the onset step onwards never enter the baseline, and the window stays frozen until the anomaly clears. **Silent service = zero throughput** only when telemetry collection is `healthy` (FR-117). Telemetry outages produce an explicit `unavailable`/`degraded` state and never a zero-throughput observation. | Detection review |

### 4.0.4 Glossary

| Term | Definition |
|---|---|
| **Registered service** | A Service Catalog entry whose name equals the OTel `service.name` |
| **Golden signals (v1)** | `p95_latency`, `error_rate`, `throughput` (formulas in §4.5.0) |
| **Open incident** | Status `Open`, `Investigating` or `Mitigated` |
| **Active anomaly** | Anomaly with status `active` |
| **Detected incident** | Incident created by the system from an anomaly (`source=detected`) |
| **Manual incident** | Incident created by a user (`source=manual`) |
| **Evaluation cycle** | One run of the detection loop (FR-038) |
| **Evidence item** | One piece of data given to the AI, with a stable ID and a source reference |
| **Evidence pack** | The set of evidence items **as sent** to the LLM for one investigation run (after budget and redaction) |
| **Authorized user** | Authenticated user whose role allows the action according to the Permission Matrix (§4.3) |

### 4.0.5 Configurable defaults 🔁

**Configuration mechanism:**
1. Every CFG value is set through an environment variable, read at **startup**. Changing a value requires a restart.
2. Defaults, validation and units follow the general rules in §4.0.6.
3. CFG values marked **"per-service default"** are the initial values of the per-service, per-signal detection configuration (FR-042). Authorized users can then change that configuration at runtime, without a restart.
4. Every variable is listed in `.env.example` with its meaning, unit, default and valid range (DOC-01).

| ID | Meaning | Default | Valid range | Env variable | Scope |
|---|---|---|---|---|---|
| CFG-01 | Interval between detection cycle starts, and the length of one evaluated step | 60 s | 15–600 | `DEVPULSE_DETECTION_INTERVAL_SECONDS` | Global |
| CFG-02 | Length of the detection baseline window | 30 min | 5–1440 | `DEVPULSE_DETECTION_BASELINE_MINUTES` | Per-service default |
| CFG-03 | Minimum non-missing baseline points before detection | 10 | 3–1000 | `DEVPULSE_DETECTION_MIN_POINTS` | Per-service default |
| CFG-04 | Consecutive normal evaluations needed to clear an anomaly | 3 | 1–60 | `DEVPULSE_ANOMALY_CLEAR_EVALUATIONS` | Global |
| CFG-05 | Incident grouping window | 10 min | 1–120 | `DEVPULSE_INCIDENT_GROUPING_MINUTES` | Global |
| CFG-06 | GitHub polling interval | 300 s | 60–3600 | `DEVPULSE_GITHUB_POLL_SECONDS` | Global |
| CFG-07 | Change-correlation look-back before `started_at` | 120 min | 5–1440 | `DEVPULSE_CHANGE_LOOKBACK_MINUTES` | Global |
| CFG-08 | Number of runbook chunks retrieved (top-k) | 5 | 1–20 | `DEVPULSE_RAG_TOP_K` | Global |
| CFG-09 | Telemetry retention in Prometheus, Loki and Tempo | 7 days | 1–90 | `DEVPULSE_TELEMETRY_RETENTION_DAYS` | Global (passed to backends) |
| CFG-10 | Access token lifetime | 60 min | 5–1440 | `DEVPULSE_ACCESS_TOKEN_TTL_MINUTES` | Global |
| CFG-11 | Maximum webhook **retries** (attempts after the initial one) | 5 | 0–10 | `DEVPULSE_WEBHOOK_MAX_RETRIES` | Global |
| CFG-12 | Telemetry query timeout | 10 s | 1–60 | `DEVPULSE_TELEMETRY_TIMEOUT_SECONDS` | Global |
| CFG-13 | Telemetry result caps (log lines / traces) | 500 / 50 | 10–5000 / 1–500 | `DEVPULSE_MAX_LOG_LINES`, `DEVPULSE_MAX_TRACES` | Global |
| CFG-14 | Maximum evidence size sent to the LLM | 40,000 chars | 5,000–200,000 | `DEVPULSE_AI_EVIDENCE_BUDGET_CHARS` | Global |
| CFG-15 | Maximum duration of one LLM call | 180 s | 10–900 | `DEVPULSE_AI_TIMEOUT_SECONDS` | Global |
| CFG-16 | Login rate limit: failed attempts / window | 5 / 15 min | 3–20 / 1–60 | `DEVPULSE_LOGIN_MAX_FAILURES`, `DEVPULSE_LOGIN_WINDOW_MINUTES` | Global |
| CFG-17 | Z-score threshold *k_z* | 3.0 | 1.0–10.0 | `DEVPULSE_ZSCORE_THRESHOLD` | Per-service default |
| CFG-18 | Timeout of one webhook delivery attempt | 5 s | 1–30 | `DEVPULSE_WEBHOOK_TIMEOUT_SECONDS` | Global |
| CFG-19 | Webhook retry backoff base | 2 s | 1–60 | `DEVPULSE_WEBHOOK_BACKOFF_BASE_SECONDS` | Global |
| CFG-20 | Minimum absolute deviation δ for `p95_latency` | 50 ms | 0–10,000 | `DEVPULSE_MIN_DELTA_LATENCY_MS` | Per-service default |
| CFG-21 | Minimum absolute deviation δ for `error_rate` | 1.0 pp | 0–100 | `DEVPULSE_MIN_DELTA_ERROR_RATE_PP` | Per-service default |
| CFG-22 | Minimum absolute deviation δ for `throughput` | 1.0 req/s | 0–10,000 | `DEVPULSE_MIN_DELTA_THROUGHPUT_RPS` | Per-service default |
| CFG-23 | Moving-average window *N* (points) | 10 | 2–1000 | `DEVPULSE_MA_WINDOW_POINTS` | Per-service default |
| CFG-24 | Moving-average deviation ratio *p* | 0.5 (50%) | 0.05–10 | `DEVPULSE_MA_DEVIATION_RATIO` | Per-service default |
| CFG-25 | MAD multiplier *k_d* | 3.0 | 1.0–10.0 | `DEVPULSE_MAD_MULTIPLIER` | Per-service default |
| CFG-26 | Evidence look-back before `started_at` | 30 min | 5–240 | `DEVPULSE_AI_EVIDENCE_LOOKBACK_MINUTES` | Global |

**Secrets** (not CFG values, D32): `DEVPULSE_GITHUB_TOKEN` (platform, read-only, backend only) and `DEMO_GITHUB_TOKEN` (demo script only). Both appear in `.env.example` with empty values and a description of their required permissions. Neither is ever committed or stored in the database.

### 4.0.6 Configuration semantics 🔁 (D33)

**General rules (all CFG values)**

| Topic | Rule |
|---|---|
| Value types | Values shown without decimals are **integers**: a non-integer value (for example `60.5` for CFG-01) fails startup validation. Values shown with decimals (CFG-17, CFG-21, CFG-22, CFG-24, CFG-25) are decimal numbers. |
| Units | Each unit is fixed by the variable name suffix: `_SECONDS`, `_MINUTES`, `_DAYS`, `_MS`, `_PP` (percentage points, 0–100 scale), `_RPS` (requests per second), `_CHARS`, `_POINTS`. Ratios (`_RATIO`) are fractions (0.5 = 50%). |
| Missing variable | The documented default applies. |
| Invalid variable | Out of range, wrong type or unparseable: startup fails and names the variable (TC-08). |
| Arithmetic precision | Formulas are computed in IEEE-754 double precision. **Comparisons use unrounded values.** |
| Rounding | Rounding applies only to stored and displayed values: latency to 0.1 ms, error rate to 0.01 pp, throughput to 0.01 req/s, scores and ratios to 0.001, all using round-half-to-even. Times are stored with millisecond precision in UTC. |
| Clock | All time calculations use UTC and the core's system clock. Test environments use a controllable clock. |

**Detailed semantics of CFG-19 to CFG-26**

| ID | Exact formula / use | Unit | Missing-data handling |
|---|---|---|---|
| CFG-19 | Delay before retry *n* (n = 1…CFG-11) = CFG-19 × 2^(n−1), counted from the moment the previous attempt failed. There is no jitter. The scheduled time can be exceeded by at most 1 s of execution delay (test tolerance). | seconds (integer) | Not applicable |
| CFG-20 | δ for `p95_latency`. Detection requires *d* ≥ δ (§4.5.0). | milliseconds (integer) | Not applicable. δ is applied only when *x* and the baseline exist. |
| CFG-21 | δ for `error_rate`. Detection requires *d* ≥ δ. | percentage points (decimal) | Same as CFG-20 |
| CFG-22 | δ for `throughput`. Detection requires *d* ≥ δ. | requests per second (decimal) | Same as CFG-20 |
| CFG-23 | *c* = (1/N′) × Σ of the N′ most recent values of *B*, where N′ = min(N, \|B\|). | points (integer) | Missing steps are **skipped**, never interpolated or zero-filled. The "most recent N" are the most recent *non-missing* values in *B*. |
| CFG-24 | Anomalous when *d*/*c* ≥ *p* (and *d* ≥ δ), if *c* > 0. If *c* = 0, the δ rule alone applies (FR-040). | ratio (decimal) | As CFG-23 |
| CFG-25 | Bounds = m ± k_d × 1.4826 × MAD (FR-041). | dimensionless (decimal) | Median and MAD are computed over the non-missing values in *B* only. |
| CFG-26 | Evidence window = [`started_at` − CFG-26, `resolved_at` or now]. It is recomputed for each new run, so a later edit of `started_at` affects later runs only. | minutes (integer) | Sources that are unavailable for the window produce evidence gaps (FR-080). |

---

## 4.1 M1 — Demo Application & Fault Injection

### 4.1.0 Scenario catalog (reference data, not a requirement)

FR-009, FR-010 and FR-075 refer to this table. None of them depends on another for its definition.

| Scenario | Target service | Fault | Expected anomaly | Runbook | Reference retrieval query |
|---|---|---|---|---|---|
| S1 — Inventory DB slowdown | inventory | `db_slow` 800 ms | `p95_latency` up on inventory (and order) | `runbooks/inventory-db-slowdown.md` | "inventory high latency slow database queries" |
| S2 — Payment error spike | payment | `http_error` 50% | `error_rate` up on payment (and order) | `runbooks/payment-error-spike.md` | "payment service returning 5xx errors" |
| S3 — Bad deployment | payment | Faulty configuration via deployment | `error_rate` up on payment | `runbooks/bad-deployment-rollback.md` | "errors after deployment rollback" |

### 4.1.1 Scenario preconditions (reference definition, not a requirement) 🔁

These checks keep every demo run reproducible. FR-009 and FR-010 each reference this definition directly, so neither depends on the other. Before injecting anything, a scenario checks that:
- **(a)** the traffic generator is running (FR-005)
- **(b)** telemetry collection is `healthy` (FR-117)
- **(c)** the target service has no active anomaly and no open incident
- **(d)** the target's golden signals aren't `insufficient_data` (FR-045)
- **(e)** no fault has been active on the target during the last CFG-02 minutes, based on FR-007 `last_changed_at`, so the baseline is clean

If any check fails:
- the scenario makes no change and exits with a non-zero code
- it lists every unmet check, plus the estimated remaining wait for (d) and (e)

A `--force` flag skips the checks with a printed warning. A forced run is not covered by the end-to-end acceptance test.

#### FR-001 — Demo service topology
`Must` · **M1** · Decisions: D2 · Depends on: —

**Description:** The demo system shall provide three HTTP services: Order, Payment and Inventory. Creating an order shall reserve stock in Inventory and then charge in Payment.

**Acceptance criteria:**
1. After the stack starts, all three services respond `200` on their health endpoint.
2. A valid `POST /orders` returns `201`. Inventory receives exactly one reserve call and Payment exactly one charge call.
3. If Inventory reports insufficient stock, Order returns `409` and Payment is **not** called.
4. If Payment fails, Order returns `502` and the stock reservation is released.

#### FR-002 — Demo data persistence 🔁
`Must` · **M1** · Decisions: D2, D28 · Depends on: FR-001

**Description:** Each demo service shall store its data in its own database, inside a **dedicated demo PostgreSQL container** that is separate from the platform database.

**Acceptance criteria:**
1. An order created via `POST /orders` can be read back via `GET /orders/{id}` after the Order service restarts.
2. Each service uses distinct credentials. Service A's credentials can't read service B's database.
3. The demo services' credentials can't connect to the platform database, and the platform's credentials aren't configured in any demo service.
4. While `db_slow` or `db_pool_exhaustion` is active, the p95 latency of the DevPulse core API stays within 20% of its baseline.

#### FR-003 — Telemetry emission
`Must` · **M1** · Decisions: D2, D20, D34 · Depends on: FR-001, FR-012

**Description:** Each demo service shall emit traces, metrics and logs via OTLP, and propagate W3C trace context across service calls. 🔁 Metrics are exported every **10 s**, even when there were no requests (cumulative counters). A running service therefore produces samples in every detection step (Δ ≥ 15 s), which is what makes the observed-zero / silent-zero distinction of §4.5.0 reliable.

**Acceptance criteria:**
1. After one successful order, Tempo contains **one** trace with spans from Order, Inventory and Payment that share the same trace ID.
2. Prometheus contains request-count and request-duration metrics for each service, labeled with `service.name` and HTTP status code.
3. Loki contains at least one log entry per service for that request.
4. Database calls appear as child spans.
5. With the traffic generator stopped, each running service still produces request-count samples at least every 10 s (±2 s).

#### FR-004 — Structured demo logs
`Must` · **M1** · Decisions: D2, D20 · Depends on: FR-003

**Description:** Demo service logs shall be JSON and correlated with traces.

**Acceptance criteria:**
1. 100% of demo log lines parse as JSON with `timestamp`, `level`, `service.name` and `message`.
2. Log lines emitted while handling a request contain `trace_id` and `span_id` equal to the corresponding span's IDs.
3. Unhandled exceptions are logged at `ERROR` level with exception type and stack trace.

#### FR-005 — Traffic generator
`Must` · **M1** · Decisions: D2 · Depends on: FR-001

**Description:** A traffic generator shall send continuous load to the Order service at a configurable rate.

**Acceptance criteria:**
1. With rate `R` (default 5 req/s), the throughput measured over 5 minutes is within ±20% of `R`.
2. The generator can be started and stopped independently.
3. At least 1% of generated requests are out-of-stock cases.

#### FR-006 — Fault injection API
`Must` · **M1** · Decisions: D2 · Depends on: FR-001

**Description:** Each demo service shall expose an API to enable and disable faults at runtime, without a rebuild or restart: `latency` (delay ms, % of requests), `http_error` (% of requests), `unavailable`, `db_slow` (delay ms), `db_pool_exhaustion`.

**Acceptance criteria:**
1. `latency` 500 ms at 100%: the service's p95 latency is ≥ 500 ms within 2 minutes.
2. `http_error` 50%: over ≥ 200 requests, the measured 5xx rate is between 40% and 60%.
3. `unavailable`: all business endpoints return `503`.
4. `db_slow` 300 ms: database spans for that service last ≥ 300 ms.
5. `db_pool_exhaustion`: requests that need the database fail or time out, and an `ERROR` log is emitted.
6. A call without the valid fault-control token (from environment configuration) returns `401` and changes no fault state.

#### FR-007 — Fault state inspection and reset
`Must` · **M1** · Decisions: D2 · Depends on: FR-006

**Description:** The fault API shall report active faults, plus `last_changed_at`, the UTC time of the most recent enable, disable or reset on that service. It shall also support a full reset. 🔁

**Acceptance criteria:**
1. The state query returns exactly the active faults with their parameters, and `last_changed_at`.
2. Reset removes all faults. The state query then returns an empty set, and `last_changed_at` equals the reset time.
3. After reset, error rate and p95 latency return to within 20% of the pre-fault baseline within 5 minutes.

#### FR-008 — Fault injection CLI
`Must` · **M1** · Decisions: D2, D11 · Depends on: FR-006, FR-007

**Description:** A CLI shall wrap the fault API (enable, disable, list, reset) per service.

**Acceptance criteria:**
1. Every FR-006 fault type can be enabled and disabled through the CLI.
2. Exit code `0` on success, non-zero on failure, with a readable message.
3. `list` output matches the FR-007 state.

#### FR-009 — Fault-injection demo scenarios (S1, S2) 🔁
`Must` · **M1** · Decisions: D2, D11, D34 · Depends on: FR-005, FR-007, FR-008, FR-045, FR-049, FR-075, FR-117

**Description:** Scenarios **S1** and **S2** of the catalog (§4.1.0) shall each run with one command. Each one checks the preconditions of §4.1.1 before injecting anything, documents its expected outcome, and references its runbook. Scenario S3 is outside the scope of this requirement.

**Acceptance criteria (each for S1 and S2):**
1. The scenario starts with a single command and prints its steps and expected outcome.
2. **End-to-end acceptance test:** with default configuration, preconditions met and active traffic, the scenario produces an open incident affecting its target service within 5 minutes of the fault injection. Running it again after `reset` and the precondition wait produces the same outcome.
3. With any precondition unmet, the command exits non-zero, changes no fault state, and names the unmet preconditions.
4. `reset` returns the system to baseline (FR-007).
5. The runbook path listed in §4.1.0 exists in the knowledge base.

#### FR-010 — Bad-deployment scenario 🔁
`Must` · **M1** · Decisions: D18, D29, D32, D34, D1 · Depends on: FR-005, FR-006, FR-007, FR-045, FR-049, FR-061, FR-062, FR-065, FR-067, FR-075, FR-117, FR-066 (optional)

**Description (🔁):** This requirement fully specifies scenario S3, using the shared catalog (§4.1.0) and preconditions (§4.1.1) directly. S3 is run with a single command of the demo script. In **GitHub mode (Must)** it requires:
- `DEMO_GITHUB_TOKEN`: fine-grained, scoped to the demo repository only, with permissions limited to *Contents: write* (releases) and *Deployments: write* (D32)
- `DEMO_GITHUB_REPO`
- optionally, DevPulse credentials of an Engineer or Admin account (`DEMO_DEVPULSE_EMAIL`, `DEMO_DEVPULSE_PASSWORD`), used only to trigger an immediate sync

The script shall, in order:
1. Check the scenario preconditions (§4.1.1) and its own configuration.
2. Compute a **unique version**: the next patch version after the highest existing `payment-v<semver>` tag, or `1.0.0` if there is none.
3. Create a release tagged `payment-v<version>` and a GitHub deployment with environment `payment`, using `DEMO_GITHUB_TOKEN`.
4. Trigger an immediate sync (FR-065) if DevPulse credentials are provided. Otherwise wait for the next scheduled poll.
5. **Wait until DevPulse has stored the deployment** as a change attributed to `payment`, for at most CFG-06 + 60 s. If it doesn't appear in time, stop **before** injecting the fault, with a clear message.
6. Apply the faulty configuration to Payment and restart it.

**Marker mode** (only if FR-066 is implemented): replaces steps 3–5 with recording a deployment marker, when `DEMO_GITHUB_TOKEN` isn't set.

`reset` restores the known-good configuration and restarts Payment. Releases and deployments on GitHub are left in place, as history.

**Acceptance criteria:**
1. GitHub mode: the release and deployment exist on GitHub, and DevPulse has stored them as changes attributed to `payment` **before** the faulty configuration is applied.
2. Two consecutive runs (with `reset` in between) create two different versions, for example `payment-v1.0.3` then `payment-v1.0.4`, with no tag conflict.
3. Payment runs with the new configuration version, visible in its health endpoint, and its error rate is ≥ 20% while the faulty configuration is active.
4. The resulting incident's correlated changes (FR-067) include this run's deployment.
5. If `DEMO_GITHUB_TOKEN` or `DEMO_GITHUB_REPO` is missing (and FR-066 isn't implemented), the script stops before any change and names the missing variables.
6. **Token separation:** the DevPulse core container's environment doesn't contain `DEMO_GITHUB_TOKEN` (check on the resolved Compose configuration). The demo script never reads `DEVPULSE_GITHUB_TOKEN`: run with only the platform token set, it stops as in AC5.
7. Neither token appears in script output, logs or error messages.
8. If DevPulse hasn't stored the deployment within CFG-06 + 60 s, no fault is injected and the script exits non-zero.
9. **End-to-end acceptance test:** with default configuration, preconditions met and active traffic, S3 produces an open incident affecting `payment` within 5 minutes of the fault injection (step 6). The time spent waiting for sync isn't counted. Repeating the run after `reset` and the precondition wait produces the same outcome.
10. With any precondition of §4.1.1 unmet, the command exits non-zero before step 2, creates nothing on GitHub, and names the unmet preconditions.
11. `reset` returns Payment to the known-good configuration, and its error rate returns to within 20% of the pre-fault baseline within 5 minutes.
12. The S3 runbook path listed in §4.1.0 exists in the knowledge base.

#### FR-011 — Additional fault types
`Could` · **M1** · Decisions: D2 · Depends on: FR-006

**Description:** Extra fault types: memory leak, CPU saturation, dependency timeout.

**Acceptance criteria:**
1. Each can be enabled and disabled via FR-006/FR-008.
2. Each produces a measurable effect in the corresponding telemetry.

---

## 4.2 M2 — Telemetry Ingestion & Access Layer

### Ingestion

#### FR-012 — OTLP ingestion
`Must` · **M2** · Decisions: D3, D20 · Depends on: —

**Description:** The OTel Collector shall receive OTLP over gRPC and HTTP.

**Acceptance criteria:**
1. One span, metric and log sent via OTLP/gRPC can each be retrieved from their backend within 30 s.
2. Same as AC1 via OTLP/HTTP.
3. Malformed payloads are rejected without stopping the Collector.

#### FR-013 — Signal routing to backends
`Must` · **M2** · Decisions: D3, D20 · Depends on: FR-012

**Description:** The Collector shall export metrics to Prometheus, logs to Loki and traces to Tempo.

**Acceptance criteria:**
1. Each signal type is in its own backend only.
2. After 10 minutes of demo traffic, all three backends contain data for all three demo services.

#### FR-014 — Service identification attributes
`Must` · **M2** · Decisions: D3 · Depends on: FR-013

**Description:** All stored signals shall be filterable by `service.name` and `deployment.environment`.

**Acceptance criteria:**
1. In each backend, filtering on `service.name=inventory` returns only Inventory data.
2. Signals without `service.name` are stored as `unknown_service` and never attributed to a registered service.

#### FR-015 — Telemetry retention
`Should` · **M2** · Decisions: D3, D27, D33 · Depends on: FR-013

**Description:** Backend retention shall follow CFG-09.

**Acceptance criteria:**
1. Each backend's effective retention equals CFG-09.
2. Changing CFG-09 and restarting applies the new value.

### Access layer

#### FR-016 — Metrics query
`Must` · **M2** · Decisions: D3, D4 · Depends on: FR-013, FR-014

**Description:** The core shall retrieve a time series for a service, golden signal, time range and step, using the formulas in §4.5.0.

**Acceptance criteria:**
1. For seeded metrics, the returned points match the expected values (±1%), with timestamps aligned to the step.
2. A service with no data returns an empty series, not an error.
3. An unknown signal name is rejected with a validation error.

#### FR-017 — Logs query
`Must` · **M2** · Decisions: D3, D20 · Depends on: FR-013, FR-014

**Description:** The core shall retrieve logs filtered by service, time range, minimum level, text contains, and trace ID.

**Acceptance criteria:**
1. Each filter, alone and combined, returns only matching entries.
2. Results are capped at CFG-13, with a truncation indicator.
3. Results are ordered newest first.

#### FR-018 — Traces query
`Must` · **M2** · Decisions: D3, D20 · Depends on: FR-013, FR-014

**Description:** The core shall fetch a trace by ID, and search traces by service, time range, minimum duration and error status.

**Acceptance criteria:**
1. Fetching a known trace ID returns all its spans with parent-child relations.
2. `error=true` returns only traces with at least one error span.
3. `min_duration=1s` returns only traces lasting ≥ 1 s.
4. Results are capped at CFG-13, with a truncation indicator.

#### FR-019 — Telemetry failure handling 🔁
`Must` · **M2** · Decisions: D3, D20 · Depends on: FR-016, FR-017, FR-018

**Description:** Telemetry queries shall time out after CFG-12. Backend failures shall surface as a typed error, never as an unhandled exception. How each caller behaves when degraded is defined in that caller's own FR (FR-038, FR-080, FR-105, FR-107), and the global collection state in FR-117.

**Acceptance criteria:**
1. With Loki stopped, a logs query returns a typed `telemetry_unavailable` error within CFG-12 + 1 s.
2. Same as AC1 for Prometheus (metrics) and Tempo (traces).
3. A backend that responds slower than CFG-12 produces a `telemetry_timeout` error.

#### FR-117 — Telemetry collection state 🔁
`Must` · **M2** · Decisions: D34, D3, D20 · Depends on: FR-013, FR-019

**Description:** For each evaluated step [s, s + Δ) (§4.5.0), the system shall determine one global **telemetry collection state** for metrics: `healthy`, `degraded` or `unavailable`. The state is **fail-safe**: `healthy` requires positive, complete evidence from every health signal. Health data that is absent, incomplete or unreadable **never** produces `healthy`.

**1. Exposure: how the Collector publishes its health**
- The Collector's internal telemetry is enabled (`service.telemetry.metrics`, level `normal` or higher) and published through a Prometheus pull endpoint on port `8888`. The port is reachable inside the Compose network only, never published to the host.
- The Collector version is **pinned** in the Compose file. The metric names below are those exposed by that version. The contract test (AC12) fails if a name differs.

**2. Collection: how Prometheus gathers it**
- Prometheus scrapes the endpoint as job **`otel-collector`** every **10 s**, with a 5 s scrape timeout. This is provisioned configuration (TC-07).
- Expected health samples per step: *k* = ⌊Δ / 10 s⌋. With CFG-01 = 60 s, *k* = 6.

**3. Health signals (exact names, per step [s, s + Δ))**

| Signal | Prometheus series | Value used |
|---|---|---|
| **H1 — Collector reachable** | `up{job="otel-collector"}` | Every sample in the step |
| **H2 — Metric points accepted** | `otelcol_receiver_accepted_metric_points_total{receiver="otlp"}` (summed over `transport`) | Increase over the step |
| **H3 — Metric export failures** | `otelcol_exporter_send_failed_metric_points_total{exporter="<id of the metrics exporter in the metrics pipeline>"}` | Increase over the step |
| **H4 — Metric points refused** | `otelcol_receiver_refused_metric_points_total{receiver="otlp"}` (summed over `transport`) | Increase over the step |

**Counter increase:** computed with Prometheus counter semantics. A counter reset (value decreases, for example after a Collector restart) counts as a restart from 0, and the increase is never negative.

**Completeness:**
- H1 is **complete** when the step contains at least max(1, *k* − 1) samples. One missing scrape is tolerated.
- A counter (H2–H4) is **complete** when it has at least one sample in [s − 20 s, s) and at least one sample in [s, s + Δ).
- A signal that isn't complete is treated as **incomplete**, exactly like an absent signal.

**4. Evaluation (rules checked in order; the first match decides)**

| # | Condition | State |
|---|---|---|
| R1 | Any query for H1–H4, or for the step's service metrics, fails or exceeds CFG-12 (FR-019) | `unavailable` |
| R2 | H1 is absent or incomplete, **or** any H1 sample = 0 | `degraded` |
| R3 | H2 is absent or incomplete, **or** its increase = 0 | `degraded` |
| R4 | H3 is absent or incomplete, **or** its increase > 0 | `degraded` |
| R5 | H4 is absent or incomplete, **or** its increase > 0 | `degraded` |
| R6 | None of the above: H1–H4 present, complete and good | `healthy` |

`healthy` is reachable **only** through R6. No combination of absent, incomplete or unreadable health signals can produce it.

**Known, accepted limitation:** if **every** telemetry-emitting service stops at once, R3 reports `degraded` instead of producing silent zeros. A total outage therefore shows up as a visible platform-wide `degraded` state (FR-105 banner), not as throughput anomalies. This is the conservative choice D34 requires: when in doubt, never infer zero.

**5. Use:** the state is used by detection (§4.5.0), the scenario preconditions (§4.1.1), the UI (FR-105), evidence gaps (FR-080) and readiness (FR-114). The state, the deciding rule (R1–R6) and the time of the last change are available to these consumers. Every state change is logged.

> This requirement exists because of D34. Zero throughput is only trusted when collection is `healthy`. In any other state, observations are treated as missing and never as zero (§4.5.0).

**Acceptance criteria:**
1. Normal operation for 30 minutes → `healthy` (R6) for every step.
2. Prometheus stopped → `unavailable` (R1) for the affected steps.
3. Fake source: a health query that exceeds CFG-12 → `unavailable` (R1).
4. Collector stopped while Prometheus runs → `degraded` (R2) within 2 steps.
5. The `otel-collector` scrape job removed from the Prometheus configuration (H1 absent) → `degraded` (R2), **not** `healthy`.
6. Fake source, Δ = 60 s (*k* = 6): 4 H1 samples in the step → `degraded` (R2, incomplete); 5 samples, all = 1, with H2–H4 good → `healthy`.
7. Collector running, all demo services stopped (no accepted points) → `degraded` (R3).
8. Fake source: H2 absent → `degraded` (R3). H2 with samples in the step but none in [s − 20 s, s) → `degraded` (R3, incomplete).
9. Fake source: H3 absent → `degraded` (R4). H3 increase = 5 → `degraded` (R4).
10. Fake source: H4 increase > 0 → `degraded` (R5). H4 absent → `degraded` (R5).
11. Fake source: H2 counter reset inside the step (for example 1000 → 40) → the increase is computed as non-negative and the state is decided by R2–R6, not by an error.
12. **Contract test** against the pinned Collector version, under normal operation: all four series exist with the documented names and labels **and have samples in every step**. A wrong name, label or a missing series makes the test fail.
13. **Exhaustive fail-safe test:** over every combination of {present-good, absent, incomplete} for H1–H4 (3⁴ = 81 cases), `healthy` occurs **only** when all four are present-good.
14. After the Collector recovers → `healthy` within 2 steps.
15. Each state change produces one structured log entry with the old state, the new state, the deciding rule (R1–R6) and the step.

#### FR-020 — Telemetry query caching
`Could` · **M2** · Decisions: D3 · Depends on: FR-016

**Description:** Identical queries within a short TTL shall be served from cache.

**Acceptance criteria:**
1. Two identical queries within the TTL cause exactly one backend call.
2. After the TTL, the next query hits the backend.

---

## 4.3 M3 — Identity & Access Management (Security)

### Permission Matrix 🔁 (D26)

| Action | Admin | Engineer | Viewer |
|---|:-:|:-:|:-:|
| View dashboards, services, teams, incidents, investigations, knowledge base | ✅ | ✅ | ✅ |
| Change incident status/severity/`started_at`, add notes, create incidents manually | ✅ | ✅ | ❌ |
| Trigger AI investigation; give feedback | ✅ | ✅ | ❌ |
| Record deployment markers (if FR-066 is implemented) | ✅ | ✅ | ❌ |
| **View and tune detector configuration (FR-042)** | ✅ | ✅ | ❌ |
| **Trigger GitHub sync (FR-065) and knowledge re-sync (FR-072)** | ✅ | ✅ | ❌ |
| View sync status (GitHub, knowledge) | ✅ | ✅ | ✅ |
| Manage users, teams, services, dependencies | ✅ | ❌ | ❌ |
| Configure GitHub repositories, knowledge sources, webhooks, static threshold rules | ✅ | ❌ | ❌ |
| Read audit log | ✅ | ❌ | ❌ |

#### FR-021 — Login
`Must` · **M3** · Decisions: D12 · Depends on: FR-022

**Description:** Users shall authenticate with email and password and receive an access token that expires after CFG-10.

**Acceptance criteria:**
1. Valid credentials return `200` and a token expiring at issue time + CFG-10.
2. A wrong password and an unknown email return `401` with **identical** bodies.
3. Deactivated users get `401`.
4. Credentials never appear in application logs (log capture test).

#### FR-022 — Secure password storage
`Must` · **M3** · Decisions: D12 · Depends on: —

**Description:** Passwords shall be stored only as Argon2id or bcrypt hashes. The minimum length is 12 characters.

**Acceptance criteria:**
1. The stored value is a valid Argon2id/bcrypt hash and doesn't contain the plaintext.
2. Passwords shorter than 12 characters return `422`.
3. Identical passwords produce different hashes.

#### FR-023 — Authentication enforcement
`Must` · **M3** · Decisions: D12 · Depends on: FR-021

**Description:** Every API endpoint shall require a valid token, except a documented allowlist: login, liveness, readiness, OpenAPI document.

**Acceptance criteria:**
1. A test enumerates **all registered routes**. Every route not on the allowlist returns `401` for a missing, expired, wrongly signed or malformed token.
2. A new route without authentication makes this test fail.

#### FR-024 — Backend RBAC enforcement
`Must` · **M3** · Decisions: D12, D26 · Depends on: FR-023

**Description:** Authorization shall be enforced **server-side** on every endpoint according to the Permission Matrix. UI visibility never counts as authorization.

**Acceptance criteria:**
1. A parametrized test covers **every endpoint × every role**: `2xx` where the matrix allows the action, `403` where it doesn't.
2. A `403` leaves the database unchanged (state compared before and after).
3. The role is resolved server-side on every request. A role change applies to the user's next request.
4. An endpoint not mapped to a matrix entry makes the test suite fail.

#### FR-025 — User management
`Must` · **M3** · Decisions: D12 · Depends on: FR-022, FR-024

**Description:** Admins shall create users (email, role, initial password), change roles, and deactivate or reactivate users.

**Acceptance criteria:**
1. A duplicate email returns `409`.
2. A deactivated user's existing tokens get `401` on the next request.
3. Deactivating or demoting the last active Admin returns `409`.
4. An Admin deactivating their own account gets `409`.

#### FR-026 — Initial admin bootstrap
`Must` · **M3** · Decisions: D12, D10 · Depends on: FR-022

**Description:** On startup with no users, the system shall create one Admin from environment variables.

**Acceptance criteria:**
1. Empty database + variables set: exactly one Admin exists after startup.
2. A restart creates no extra Admin and doesn't change the existing one.
3. Empty database + variables missing: startup fails with a message naming the missing variables.

#### FR-027 — Logout and session expiry
`Must` · **M3** · Decisions: D12 · Depends on: FR-021

**Description:** Logout shall invalidate the token server-side. Expired tokens are rejected.

**Acceptance criteria:**
1. After logout, the same token gets `401`.
2. A token used after its expiry gets `401`.

#### FR-028 — Change own password
`Should` · **M3** · Decisions: D12 · Depends on: FR-021, FR-022, FR-027

**Description:** Users shall change their own password by providing the current one.

**Acceptance criteria:**
1. A wrong current password returns `403` and nothing changes.
2. After a change, the old password fails and the user's other sessions are invalidated.

#### FR-029 — Login rate limiting
`Should` · **M3** · Decisions: D12 · Depends on: FR-021

**Description:** Failed logins shall be limited per account according to CFG-16.

**Acceptance criteria:**
1. After CFG-16 failures within the window, further attempts return `429`, even with the correct password, until the window has passed.
2. A successful login resets the counter.

#### FR-030 — Audit log
`Should` · **M3** · Decisions: D12, D16 · Depends on: FR-024

**Description:** The system shall record: login success and failure, user changes, role changes, incident status, severity and `started_at` changes, investigation triggers, configuration changes (including detector tuning).

**Acceptance criteria:**
1. Each listed action creates exactly one entry with actor, action, target, timestamp and outcome.
2. No endpoint can modify or delete audit entries.
3. Only Admins can read the audit log.
4. Audit data isn't used by any analytics feature (D16).

---

## 4.4 M4 — Service Catalog & Teams

#### FR-031 — Team management
`Must` · **M4** · Decisions: D14 · Depends on: FR-024

**Description:** Admins shall create, update and delete teams (unique name, description, optional webhook URL).

**Acceptance criteria:**
1. A duplicate name returns `409`.
2. A webhook URL that isn't `http`/`https` returns `422`.
3. Deleting a team leaves its services **unowned** (they aren't deleted).

#### FR-032 — Service management
`Must` · **M4** · Decisions: D14, D2 · Depends on: FR-024

**Description:** Admins shall create, update and delete services: unique name equal to the OTel `service.name`, description, environment, and GitHub attribution settings (FR-061).

**Acceptance criteria:**
1. A newly registered service is evaluated in the next detection cycle.
2. Deleting a service that has open incidents returns `409`.
3. A duplicate name returns `409`.

#### FR-033 — Ownership rule
`Must` · **M4** · Decisions: D14 · Depends on: FR-031, FR-032

**Description:** A service shall have zero or one owning team.

**Acceptance criteria:**
1. Assigning a new team replaces the previous owner.
2. Unowned services are valid and labeled "Unowned".

#### FR-034 — Catalog read access
`Must` · **M4** · Decisions: D12, D14 · Depends on: FR-024, FR-031, FR-032

**Description:** All authenticated roles shall list and view services and teams.

**Acceptance criteria:**
1. Admin, Engineer and Viewer get `200` on list and detail views.
2. No response contains webhook secrets or tokens.

#### FR-035 — Seeded catalog
`Must` · **M4** · Decisions: D2, D11 · Depends on: FR-031, FR-032, FR-033, FR-036 (optional)

**Description:** On first startup, the system shall seed the Order, Payment and Inventory services with demo teams, the GitHub attribution settings of D29, and (if FR-036 is implemented) the dependencies Order → Payment and Order → Inventory.

**Acceptance criteria:**
1. After the first startup, the three services exist, each with an owning team.
2. Seeding is idempotent: no duplicates, and Admin edits are never overwritten.

#### FR-036 — Static service dependencies
`Should` · **M4** · Decisions: D14 · Depends on: FR-032

**Description:** Admins shall declare directed dependencies between services.

**Acceptance criteria:**
1. A self-dependency returns `422`. A duplicate returns `409`.
2. Deleting a service removes its dependencies.

#### FR-037 — Dependency discovery from traces
`Could` · **M4** · Decisions: D14, D20 · Depends on: FR-018, FR-036

**Description:** The system shall suggest dependencies observed in traces.

**Acceptance criteria:**
1. With demo traffic, the suggestions include Order → Payment and Order → Inventory.
2. Suggestions take effect only after an Admin accepts them.

---

## 4.5 M5 — Anomaly Detection

> The pluggable detector interface is a technical constraint (TC-02).

### 4.5.0 Detection definitions (normative for FR-038 to FR-048) 🔁

**Step and evaluated point**
- Step length Δ = CFG-01. Steps are aligned to multiples of Δ since the Unix epoch.
- A cycle starting at time *t* evaluates the **last complete step**: [⌊t/Δ⌋·Δ − Δ, ⌊t/Δ⌋·Δ). The value for that step is *x*.

**Telemetry collection gate (D34, 🔁)**
- Before any signal is computed, the step's telemetry collection state is read (FR-117).
- If the state is `unavailable` or `degraded`, **every** (service, signal) result for that step is `missing`, with reason `telemetry_unavailable` or `telemetry_degraded`. No value is computed, and in particular no zero is inferred.
- The formulas below apply only when the state is `healthy`.

**Signal formulas (per service, per step, collection `healthy`)**
- `p95_latency`: 95th percentile of HTTP server request duration (ms). It is estimated from histogram buckets by linear interpolation within the bucket containing the 95th percentile. The demo services' bucket boundaries are documented. **Missing** (reason `no_data`) if there were no requests.
- `error_rate`: 100 × (requests with a 5xx status) / (all requests), in percentage points. **Missing** (`no_data`) if there were no requests.
- `throughput`: (all requests) / Δ, in requests per second. There are three cases:
  - **Observed zero:** the service exported samples for the step, and its request count didn't increase. Then *x* = 0 (`observation = observed`).
  - **Silent zero:** the service exported **no** samples for the step, collection is `healthy`, **and** the baseline has at least one non-missing point. Then *x* = 0 (`observation = silent_zero`). This is how a crashed or unreachable service shows up as a throughput drop.
  - **Missing:** no samples and no baseline points (`no_data`).

**Baseline *B* (frozen baseline, D34, 🔁)**
- **Onset step:** the first step whose result was `anomalous`, i.e. [onset, onset + Δ). `onset` is always step-aligned.
- **`cleared_at`:** the end of the step whose `normal` result completed clearing (FR-044). The **anomaly period** is the half-open interval [onset, `cleared_at`).
- **Window, by phase of the series:**

| Phase | Baseline window | Rule |
|---|---|---|
| No active anomaly (evaluated step starts at *e*) | **[e − CFG-02, e)** | Ends immediately before the evaluated step. |
| Anomaly active | **[onset − CFG-02, onset)** | Frozen. Ends immediately before the onset step: the last baseline step is [onset − Δ, onset). No observation from the onset step onwards enters the baseline. The window doesn't move until the anomaly clears. |
| After clearing (evaluated step starts at *e* ≥ `cleared_at`) | **[e − CFG-02, e)** minus every anomaly period | The window slides again, but steps inside [onset, `cleared_at`) of any earlier anomaly of the same series are **permanently excluded**. Observations made during an anomaly, including the normal results that led to clearing, never enter any baseline. |
| New anomaly after clearing (new onset *o₂*) | **[o₂ − CFG-02, o₂)** minus earlier anomaly periods | Same frozen rule, and the earlier exclusions still apply. |

- *B* = the non-missing values in the applicable window, minus excluded steps. *n* = |B|. If *n* < CFG-03, the result is `insufficient_data`. This can happen just after a long anomaly; detection then resumes once enough clean points exist.

**Center *c*, deviation *d*, minimum delta *δ***
- Each detector defines a center *c* (its `baseline_value`).
- Direction `up`: *d* = x − c. `down`: *d* = c − x. `both`: *d* = |x − c|.
- δ is the signal's minimum absolute deviation (CFG-20/21/22, per-service values). **A point is never anomalous if *d* < δ**, whatever the detector.

**Evaluation results**
- Each (service, signal) evaluation has one result: `anomalous`, `normal`, `insufficient_data` or `missing`. A `missing` result carries a reason: `no_data`, `telemetry_unavailable` or `telemetry_degraded`.
- Only `anomalous` and `normal` results change anomaly state. `insufficient_data` and `missing` leave the clear counter unchanged.

**Medians:** the median of an even-sized set is the mean of its two middle values.

#### FR-038 — Detection evaluation loop 🔁
`Must` · **M5** · Decisions: D9, D20, D34 · Depends on: FR-016, FR-032, FR-042, FR-117

**Description:** A new evaluation cycle shall start every CFG-01 seconds, measured from the start of the previous scheduled cycle (fixed rate). Each cycle evaluates the last complete step (§4.5.0) for every enabled signal of every registered service, using the configured detector. It applies the telemetry collection gate and builds the frozen baseline as defined in §4.5.0. Cycles never overlap. If a cycle is still running when the next one is due, the next one is skipped and logged as `cycle_skipped`.

**Acceptance criteria (controllable clock, fake metrics source):**
1. Starting at t₀ = 600 s, cycles start at 600, 660, 720 … and the cycle at 660 evaluates the step [600, 660).
2. One cycle evaluates exactly (registered services × enabled signals) combinations. Disabled signals and unregistered services are not evaluated.
3. If a cycle takes 90 s, the cycle due at +60 s is skipped (`cycle_skipped` logged) and the next one starts at +120 s.
4. A failure evaluating one service doesn't stop the others, and is logged.
5. Collection `unavailable` (metrics backend down) → every result is `missing`/`telemetry_unavailable`. No anomaly is raised or cleared, and the clear counters are unchanged.
6. **No false zero (D34):** Collector stopped while Prometheus runs, so collection is `degraded` → every result is `missing`/`telemetry_degraded`. **No throughput anomaly is raised**, and no incident is created, for the whole outage.
7. **Silent zero:** collection `healthy`, the Payment container is stopped, and the other services keep exporting → Payment throughput is *x* = 0 with `observation = silent_zero`, and a throughput anomaly is raised once the detector rules are met.
8. **Observed zero:** Payment is running and exporting, but receives no requests → *x* = 0 with `observation = observed`.
9. **Frozen baseline:** an anomaly whose onset step is [T, T+Δ), with Δ = 60 s and CFG-02 = 30 min. The evaluations of the following steps (T+Δ … T+5Δ) use exactly the same set *B* as the evaluation that detected the anomaly: the values from [T − 30 min, T). No value from step [T, T+Δ) or later is in *B*, whatever is observed meanwhile.
10. **Exclusion after clearing:** Δ = 60 s, CFG-02 = 30 min, onset T = 12:00, `cleared_at` C = 12:10. The evaluation of the step starting at 12:15 uses the window [11:45, 12:15) **minus** [12:00, 12:10): only the values of [11:45, 12:00) and [12:10, 12:15) form *B*.
11. **New anomaly after clearing:** with the same history, a new anomaly with onset 12:20 uses [11:50, 12:20) minus [12:00, 12:10) as its frozen baseline.

#### FR-039 — Z-score detector 🔁
`Must` · **M5** · Decisions: D9 · Depends on: —

**Description:** *c* = μ = arithmetic mean of *B*; σ = **population** standard deviation of *B*.
- If σ > 0: score = d/σ. Anomalous if score ≥ *k_z* (CFG-17) **and** d ≥ δ.
- If σ = 0: anomalous if d ≥ δ. Score = d/δ (or 0 if δ = 0 and d = 0).
- Expected range = [μ − k_z·σ, μ + k_z·σ].

**Acceptance criteria** (signal `p95_latency`, direction `up`, δ = 50, k_z = 3, B = [200, 220, 180, 200, 220, 180, 200, 220, 180, 200] → μ = 200, σ ≈ 15.49):
1. x = 260 → anomalous (d = 60, score ≈ 3.87).
2. x = 240 → normal (score ≈ 2.58).
3. B = ten × 200 (σ = 0): x = 240 → normal (d < δ). x = 260 → anomalous, score = 1.2. No division error.
4. x = 140 with direction `up` → normal. With direction `both` → anomalous.
5. Identical inputs always produce identical results (pure function).

#### FR-040 — Moving-average deviation detector 🔁
`Must` · **M5** · Decisions: D9 · Depends on: —

**Description:** *c* = simple moving average of the **most recent N** values of *B*, with N = CFG-23 (all of *B* if |B| < N).
- If c > 0: score = d/c. Anomalous if score ≥ *p* (CFG-24) **and** d ≥ δ.
- If c = 0: anomalous if d ≥ δ. Score = d/δ.
- Expected range = [c·(1 − p), c·(1 + p)].

**Acceptance criteria** (N = 10, p = 0.5, δ = 50, direction `up`, the same B as in FR-039 → c = 200):
1. x = 310 → anomalous (score 0.55).
2. x = 290 → normal (score 0.45).
3. With |B| = 15, only the 10 most recent values are averaged (verified with a series whose older values differ).
4. `error_rate` with B = ten × 0, δ = 1.0: x = 0.5 → normal; x = 2.0 → anomalous, score = 2.0.

#### FR-041 — Dynamic-threshold (MAD) detector 🔁
`Must` · **M5** · Decisions: D9 · Depends on: —

**Description:** *c* = m = median(*B*). MAD = median(|b − m|) over *B*. s = 1.4826 × MAD. Bounds = [m − k_d·s, m + k_d·s], with *k_d* = CFG-25.
- If s > 0: score = d/s. Anomalous if score ≥ k_d **and** d ≥ δ.
- If s = 0: anomalous if d ≥ δ. Score = d/δ.

**Acceptance criteria** (k_d = 3, δ = 50, direction `up`, the same B as in FR-039 → m = 200, MAD = 20, s = 29.652, bounds ≈ [111.04, 288.96]):
1. The computed m, MAD, s and bounds match these values (±0.01).
2. x = 300 → anomalous (score ≈ 3.37).
3. x = 280 → normal.
4. B = ten × 200 (MAD = 0): x = 240 → normal; x = 260 → anomalous.

#### FR-042 — Detection configuration 🔁
`Must` · **M5** · Decisions: D9, D26, D27 · Depends on: FR-024, FR-032

**Description:** For each service and signal, the system shall store: detector type (`zscore` / `moving_average` / `mad`), detector parameter (k_z, p or k_d), baseline window, minimum points, minimum delta δ, MA window N, direction, enabled. New services get the CFG defaults. Default direction: latency `up`, error rate `up`, throughput `both`. Default detector: `zscore`. Engineers and Admins can view and change the configuration.

**Acceptance criteria:**
1. A newly registered service gets a configuration equal to the CFG defaults.
2. Out-of-range values (the ranges in §4.0.5) return `422`.
3. A valid change applies from the next cycle, without a restart.
4. Viewer gets `403` when changing configuration. Engineer and Admin succeed.
5. Each change is audited (if FR-030 is implemented).

#### FR-043 — Anomaly record 🔁
`Must` · **M5** · Decisions: D9, D34 · Depends on: FR-038

**Description:** Each anomaly shall store:
- service, signal, detector, direction
- `baseline_value` (*c*, or null for static rules) and expected range
- observed value at onset, and its `observation` (`observed` | `silent_zero`, for throughput)
- **peak value** (the value with the largest *d*) and peak score
- onset (start of the first anomalous step), last-seen time
- status (`active` / `cleared`) and `cleared_at` (the end of the step whose `normal` result completed clearing)

**Acceptance criteria:**
1. An anomaly from a statistical detector has every listed field populated, except `cleared_at` while it is active.
2. `baseline_value` and expected range equal the values the detector used at onset. They don't change while the anomaly is active (frozen baseline).
3. A throughput anomaly raised by a silent zero has `observation = silent_zero`.

#### FR-044 — Anomaly deduplication and clearing
`Must` · **M5** · Decisions: D9, D34 · Depends on: FR-038, FR-043

**Description:** Anomalous results for a series with an active anomaly update that anomaly (last-seen, peak). The anomaly is cleared after CFG-04 consecutive `normal` results.

**Acceptance criteria:**
1. 10 consecutive anomalous cycles produce **one** anomaly, with last-seen and peak updated.
2. With CFG-04 = 3: after 2 normal results it is still `active`; after 3, it is `cleared`.
3. The sequence normal, missing, normal, normal clears the anomaly (missing doesn't reset the counter). Normal, anomalous, normal doesn't (the counter resets).
4. A new anomalous result after clearing creates a **new** anomaly.
5. A telemetry outage (`missing`/`telemetry_degraded` for 10 steps) during an active anomaly neither clears it nor raises a new anomaly.

#### FR-045 — Warm-up behavior
`Must` · **M5** · Decisions: D9 · Depends on: FR-038

**Description:** When n < CFG-03, the result shall be `insufficient_data`, and this status is reported per service and signal.

**Acceptance criteria:**
1. n = 9 (with an extreme x) → `insufficient_data`, no anomaly.
2. The service health data shows `insufficient_data` for that signal.

#### FR-046 — Log error-rate detection
`Should` · **M5** · Decisions: D20, D9 · Depends on: FR-017, FR-038, FR-042

**Description:** An additional signal `log_error_rate` (`ERROR` log lines per step / Δ) shall be evaluated with the same detectors and rules. Its default δ is 0.1 lines/s.

**Acceptance criteria:**
1. A spike in `ERROR` logs with an unchanged HTTP error rate raises an anomaly with signal `log_error_rate`.
2. FR-042 to FR-045 apply to it unchanged.

#### FR-047 — Static threshold rules
`Should` · **M5** · Decisions: D9 · Depends on: FR-024, FR-038

**Description:** Admins shall define fixed thresholds per service and signal (for example `error_rate > 10`). A static anomaly has `detector=static` and `baseline_value` null.

**Acceptance criteria:**
1. 11% → anomalous. 9% → normal.
2. A static and a statistical anomaly active at the same time on the same series are merged into one anomaly record.

#### FR-048 — Saturation signals
`Could` · **M5** · Decisions: D9 · Depends on: FR-038, FR-042

**Description:** CPU, memory and DB connection usage shall be evaluated as signals.

**Acceptance criteria:**
1. Each can be enabled per service and is evaluated as defined in §4.5.0.

---

## 4.6 M6 — Incident Management

> **Responsibility split (🔁):** FR-053 defines the incident record. FR-050 **matches** an anomaly to an existing open incident and attaches it. FR-049 **creates** an incident only when FR-050 finds no match. The dependency chain is FR-053 → FR-050 → FR-049. There are no cycles.

#### FR-053 — Incident record 🔁
`Must` · **M6** · Decisions: D11, D14, D23 · Depends on: FR-032, FR-043

**Description:** Each incident shall have:
- ID, title, `source` (`detected` | `manual`), status, affected services, linked anomalies
- owning teams (derived from the affected services)
- severity, `severity_source` (`suggested` | `override`), `severity_reason` (the matched rule ID, or `manual`)
- `started_at`, `detected_at`, `resolved_at`, `updated_at`

`detected_at` is set **only** for detected incidents. It is null for manual incidents, and stays null even if anomalies later join them.

**Acceptance criteria:**
1. Detected incidents have a non-null `detected_at`. Manual incidents have `detected_at = null`.
2. Auto-title format: `"<signal> anomaly on <service>"`, plus `" (+N services)"` when there are several affected services.
3. The owning teams equal the set of owners of the affected services.
4. A `started_at` edit is accepted only if `started_at` ≤ `detected_at` (when set) and ≤ `resolved_at` (when set). Otherwise `422`.

#### FR-054 — Incident timeline 🔁
`Must` · **M6** · Decisions: D11, D13, D22 · Depends on: FR-053

**Description:** Each incident shall have an append-only, chronological timeline of typed events:
- `incident_created`, `anomaly_added`, `anomaly_cleared`, `signals_recovered`
- `status_changed`, `severity_changed`, `started_at_changed`
- `change_correlated`
- `investigation_started`, `investigation_completed`, `investigation_failed`
- `note_added`
- `notification_sent`, `notification_failed`

Each event has a timestamp and an actor (`system` or a user ID).

**Acceptance criteria:**
1. The FR that produces each event type creates exactly one event per occurrence.
2. Events are returned in timestamp order. Ties are ordered by insertion order.
3. No endpoint modifies or deletes timeline events.

#### FR-050 — Anomaly-to-incident matching 🔁
`Must` · **M6** · Decisions: D30, D14 · Depends on: FR-043, FR-053, FR-054, FR-036 (optional)

**Description:** When an anomaly A (service *s*, onset *t*) is created, the system shall look for a matching incident I. I matches only if **all** of these hold:
- (a) I is open.
- (b) *s* is an affected service of I, **or** (if FR-036 is implemented) *s* has a declared direct dependency to or from an affected service of I.
- (c) I has an active anomaly, **or** *t* − (latest anomaly onset in I) ≤ CFG-05.

If more than one incident matches, A joins the one with the latest `updated_at`, then the highest ID. On a match, A is linked, *s* is added to the affected services if it is new, and an `anomaly_added` event is recorded. If nothing matches, FR-049 applies.

**Acceptance criteria (fixtures of existing incidents, no FR-049 needed):**
1. Two anomalies on Inventory 3 minutes apart → the second matches the first's incident.
2. An anomaly on an unrelated service → no match.
3. With Order → Inventory declared, an Order anomaly within the window → it matches the Inventory incident, which now affects both services.
4. The service's only incident is `Resolved` → no match.
5. The incident has no active anomaly and its latest onset was 30 minutes ago → no match. Latest onset 9 minutes ago → match.
6. Two matching incidents → A joins the most recently updated one.

#### FR-049 — Incident creation 🔁
`Must` · **M6** · Decisions: D11 · Depends on: FR-050, FR-053, FR-054

**Description:** When FR-050 finds no match for a new anomaly, the system shall create a detected incident with: status `Open`, `started_at` = the anomaly's onset, `detected_at` = the creation time, and the anomaly's service as the only affected service.

**Acceptance criteria:**
1. An unmatched anomaly creates exactly **one** incident in the same cycle, with an `incident_created` event.
2. The field values match the description.
3. A matched anomaly creates no incident.

#### FR-051 — Incident lifecycle
`Must` · **M6** · Decisions: D6, D12, D22 · Depends on: FR-024, FR-053, FR-054

**Description:** The statuses are `Open → Investigating → Mitigated → Resolved`. Authorized users may move forward to any later status. The only backward move allowed is `Resolved → Open` (reopen).

**Acceptance criteria:**
1. Allowed transitions succeed and create a `status_changed` event. Others return `409`.
2. `resolved_at` is set on resolve and cleared on reopen.
3. Viewer gets `403`.

#### FR-052 — Severity suggestion and override 🔁
`Must` · **M6** · Decisions: D31 · Depends on: FR-024, FR-043, FR-053, FR-054

**Description:** For detected incidents, the system shall suggest a severity by evaluating **all linked anomalies** (active and cleared) against the rule table. The highest matching severity wins.

| Rule | Severity | Condition |
|---|---|---|
| SEV1-A | SEV1 | Any `error_rate` anomaly with peak ≥ 50% |
| SEV1-B | SEV1 | Any `throughput` anomaly with (baseline − peak) / baseline ≥ 0.90 *(baseline required)* |
| SEV1-C | SEV1 | ≥ 3 affected services |
| SEV2-A | SEV2 | Any `error_rate` anomaly with peak ≥ 20% |
| SEV2-B | SEV2 | Any `p95_latency` anomaly with peak / baseline ≥ 3 *(baseline required)* |
| SEV2-C | SEV2 | Exactly 2 affected services |
| SEV3-A | SEV3 | Any anomaly on a signal other than `throughput` |
| SEV4-A | SEV4 | Only `throughput` anomalies |

**When a baseline is missing (D31):** a rule marked *baseline required* evaluates to **false** when the anomaly's `baseline_value` is null (static rules) or ≤ 0. The other rules are unaffected. SEV3-A and SEV4-A need no baseline, so every detected incident always gets a severity. The result records which rule matched.

**Overrides:** the suggestion is recalculated every time an anomaly is linked or a peak changes, unless `severity_source = override`. Any manual severity change sets `override`, and from then on recalculation never changes the severity. Manual incidents always have a user-set severity (`override`, reason `manual`).

**Acceptance criteria:**
1. A table-driven test produces the expected severity and rule ID for each row, including ties, where the highest severity wins.
2. Error-rate peak 60% → SEV1 (SEV1-A).
3. Throughput anomaly with `baseline_value` null and peak 0 → SEV4 (SEV1-B not applicable).
4. Latency anomaly with peak 5× baseline but `baseline_value` = 0 → SEV3 (SEV2-B not applicable).
5. After a manual change from SEV3 to SEV2, a new anomaly with a 70% error rate leaves the severity at SEV2.
6. Each automatic change creates a `severity_changed` event with `system` as the actor.
7. **No false SEV1 from outages (D34):** stopping the Collector for 5 minutes creates no incident and no SEV1. SEV1-B can be triggered only by an `observed` or `silent_zero` throughput value, which exist only when collection is `healthy`.

#### FR-055 — Incident list
`Must` · **M6** · Decisions: D11 · Depends on: FR-053

**Description:** Incidents shall be listable with filters (status, severity, service, team, source, time range), sorting and pagination.

**Acceptance criteria:**
1. Each filter returns only matching incidents.
2. Page size is at most 100. Across pages, every incident appears exactly once.
3. The default sort is by `started_at`, newest first.

#### FR-056 — No automatic resolution
`Must` · **M6** · Decisions: D22, D6 · Depends on: FR-044, FR-050, FR-054

**Description:** The system shall never change an incident's status automatically. Each time all linked anomalies have cleared, it shall add one `signals_recovered` event.

**Acceptance criteria:**
1. After all anomalies have cleared: status unchanged, one `signals_recovered` event.
2. Anomalies re-activate and then clear again → a second `signals_recovered` event.
3. No code path other than authorized user actions changes the status (tested with a scenario run to recovery).

#### FR-057 — Manual incident creation
`Should` · **M6** · Decisions: D11, D23 · Depends on: FR-024, FR-053, FR-054

**Description:** Authorized users shall create incidents with: title, affected services, severity (required), optional `started_at` (default: now; never in the future). `source=manual`, `detected_at = null`.

**Acceptance criteria:**
1. The created incident has `source=manual`, `detected_at = null`, `severity_source=override`.
2. A `started_at` in the future returns `422`.
3. Anomalies can later join it through FR-050, and `detected_at` stays null.

#### FR-058 — Incident notes
`Should` · **M6** · Decisions: D11 · Depends on: FR-024, FR-054

**Description:** Authorized users shall add plain-text notes to incidents.

**Acceptance criteria:**
1. A note produces a `note_added` event.
2. HTML or script content is displayed as text and never executed (XSS test).

#### FR-059 — Resolution summary
`Should` · **M6** · Decisions: D11 · Depends on: FR-051

**Description:** When resolving, users may enter a summary (cause, fix). It can be edited later.

**Acceptance criteria:**
1. The summary is optional. If provided, it is stored and shown.
2. Edits are audited (if FR-030 is implemented).

#### FR-060 — Postmortem draft
`Could` · **M6** · Decisions: D11, D16 · Depends on: FR-054, FR-059

**Description:** The system shall generate a blameless postmortem template pre-filled from the incident.

**Acceptance criteria:**
1. The template contains the timeline, impact window, affected services and resolution summary.
2. No individual is named as a cause.

---

## 4.7 M7 — Change Intelligence (GitHub)

#### FR-061 — GitHub configuration and attribution rules 🔁
`Must` · **M7** · Decisions: D1, D17, D29, D32 · Depends on: FR-032

**Description:** Each service shall have GitHub attribution settings: repository (`owner/name`) and an optional **path prefix**. The prefix is stored with a trailing `/` and paths are compared case-sensitively.

**Platform token (D32, 🔁):** the backend reads `DEVPULSE_GITHUB_TOKEN` from the environment only. It is a fine-grained token with **read-only** permissions: *Contents*, *Pull requests*, *Deployments*, *Metadata*. The backend never reads `DEMO_GITHUB_TOKEN`. If `DEVPULSE_GITHUB_TOKEN` isn't set, GitHub features are disabled, the sync status shows `not_configured`, and the rest of the platform works normally.

Items are attributed to service S (name N, prefix P) as follows:

| Item | Attributed to S when |
|---|---|
| Commit on the default branch | P is empty, **or** at least one changed file path starts with P |
| Merged pull request into the default branch | P is empty, **or** at least one changed file path starts with P |
| Release | Its tag equals `N-v<version>`, where `<version>` is a valid SemVer 2.0.0 version (case-sensitive). The prefix doesn't apply. |
| Deployment | Its environment equals N exactly (case-sensitive). The prefix doesn't apply. |

An item may be attributed to several services. Items attributed to no service aren't stored; they are counted as `unattributed` in the sync status.

**Acceptance criteria:**
1. No API response contains the token, for any role. A search of a full database dump for the token value finds nothing. The token never appears in logs.
2. Prefix `demo/inventory/`: a commit changing `demo/inventory/app.py` → inventory. A commit changing only `demo/inventory-tools/x.py` → **not** inventory. A commit changing `demo/inventory/a.py` and `demo/payment/b.py` → inventory **and** payment.
3. Empty prefix: every default-branch commit and merged PR in the repository → S.
4. A merged PR touching only `docs/` with prefix `demo/payment/` → not payment.
5. Tags `payment-v1.4.2` and `payment-v2.0.0-rc.1` → payment. Tags `payment-1.4.2`, `Payment-v1.4.2`, `payment-v1.4` and `v1.4.2` → not payment.
6. A deployment with environment `payment` → payment. `Payment` or `payment-staging` → not payment.
7. Commits on other branches and unmerged PRs are never attributed.
8. Items matching no service are counted as `unattributed` and not stored.
9. With an invalid token, the sync status shows `auth_error` and the platform keeps running.
10. The backend sends only read requests (`GET`) to GitHub. An HTTP test double rejects any other method, and the full sync test suite passes against it.
11. Without `DEVPULSE_GITHUB_TOKEN`, the sync status is `not_configured`, no GitHub request is made, and readiness (FR-114) is unaffected.

#### FR-062 — Periodic GitHub sync
`Must` · **M7** · Decisions: D17 · Depends on: FR-061

**Description:** Every CFG-06, the system shall sync default-branch commits, merged PRs, releases and deployments for each configured repository, and attribute them according to FR-061.

**Acceptance criteria:**
1. Against a mocked GitHub API, every item type is stored with type, timestamp, title/message, URL, author handle and attributed services.
2. A failure in one repository doesn't block the sync of the others.

#### FR-063 — Incremental and idempotent sync
`Must` · **M7** · Decisions: D17 · Depends on: FR-062

**Description:** Sync shall handle pagination, keep a last-sync timestamp per repository and item type, and never create duplicates.

**Acceptance criteria:**
1. 3 pages of commits → all stored.
2. A second sync with no new data adds 0 records, and its requests use the stored timestamps.
3. Processing the same items twice leaves the record count unchanged.

#### FR-064 — Rate-limit handling
`Must` · **M7** · Decisions: D17 · Depends on: FR-062

**Description:** Sync shall respect GitHub rate limits and resume automatically.

**Acceptance criteria:**
1. Remaining = 0 with reset time T → no request is sent before T.
2. After T, sync resumes without losing items.
3. The pause is visible in the sync status (`paused_until`).

#### FR-065 — Sync status and manual sync
`Must` · **M7** · Decisions: D17, D26, D33 · Depends on: FR-024, FR-062

**Description:** For each repository, all roles can see: last success, last error, `paused_until`, `unattributed` count. Engineers and Admins can trigger an immediate sync.

**Acceptance criteria:**
1. The status reflects the last success and failure with their times.
2. A manual trigger starts a sync within 5 s. A trigger while a sync is running returns `409`.
3. Viewer gets `403` when triggering.

#### FR-066 — Deployment marker API 🔁
`Should` · **M7** · Decisions: D18, D33 · Depends on: FR-024, FR-032

**Description:** Authorized users and scripts shall record deployment markers (service, version, description, timestamp; default now), for deployments outside GitHub.

**Acceptance criteria:**
1. A valid marker returns `201` and is stored as change type `deployment`, with `source=marker`.
2. An unknown service returns `422`.
3. Markers are correlated exactly like GitHub deployments (FR-067).

#### FR-067 — Change-to-incident correlation 🔁
`Must` · **M7** · Decisions: D1, D18 · Depends on: FR-053, FR-054, FR-062, FR-036 (optional), FR-066 (optional)

**Description:** When an incident is created or gains an affected service, the system shall attach every stored change that is attributed to an affected service (or, if FR-036 is implemented, a declared direct dependency of one) and whose timestamp falls in the **correlation window** [`started_at` − CFG-07, `started_at` + CFG-01).

> **Why the window extends to `started_at` + CFG-01 (🔁):** `started_at` is the *start* of the first anomalous step. A change made during that step, for example a deployment at 12:00:40 that causes an anomaly in the step [12:00, 12:01), can be its cause, so it must be included. Without this extension, the S3 demo could miss its own deployment.

**Acceptance criteria:**
1. A deployment 10 minutes before onset on an affected service is attached, with a `change_correlated` event.
2. With `started_at` = 12:00:00 and CFG-01 = 60 s: a change at 12:00:40 **is** attached. Changes at 09:59:59 or at 12:01:00 are **not** attached.
3. A change on an unrelated service isn't attached.
4. A change is attached at most once per incident.
5. When `started_at` is edited, correlation is re-evaluated: changes now outside the window are detached, new ones are attached, and the timeline records both.

#### FR-068 — Correlated change details
`Must` · **M7** · Decisions: D1, D16 · Depends on: FR-067

**Description:** Each correlated change shall show its type, title/message, time relative to onset, GitHub author handle as GitHub reports it, and link.

**Acceptance criteria:**
1. All fields are present in the incident data.
2. No endpoint aggregates, counts or ranks by author (TC-12).

#### FR-069 — Correlated change ranking
`Should` · **M7** · Decisions: D1 · Depends on: FR-067

**Description:** Ranking order: type (deployment > release > PR > commit), then direct before dependency service, then most recent first.

**Acceptance criteria:**
1. A table-driven test produces the expected order.

---

## 4.8 M8 — Knowledge Base & RAG

#### FR-070 — Knowledge source configuration
`Must` · **M8** · Decisions: D1, D29 · Depends on: FR-024

**Description:** Admins shall configure knowledge sources: repository, path patterns (for example `docs/runbooks/**/*.md`), optional service tag. Repository access uses the same environment-configured token (D29).

**Acceptance criteria:**
1. Only `.md` files matching the patterns are indexed.
2. Invalid patterns return `422`.
3. Engineer and Viewer get `403` when configuring sources.

#### FR-071 — Document ingestion and chunking
`Must` · **M8** · Decisions: D1, D5 · Depends on: FR-070

**Description:** Sync shall fetch the Markdown files, split them into heading-aware chunks, embed them, and store them with: repository, path, heading, commit SHA, URL, service tag, embedding model.

**Acceptance criteria:**
1. A file with 3 `##` sections produces at least 3 chunks, and no chunk spans two `##` sections.
2. Every chunk has all listed metadata.

#### FR-072 — Incremental re-index
`Must` · **M8** · Decisions: D1, D26 · Depends on: FR-024, FR-071

**Description:** Engineers and Admins can trigger a re-sync, which re-indexes changed files, removes deleted files and skips unchanged ones (content hash).

**Acceptance criteria:**
1. Unchanged files → 0 embedding calls.
2. A modified file → only its chunks are replaced.
3. A deleted file → its chunks can no longer be retrieved.
4. Viewer gets `403` when triggering.

#### FR-073 — Embedding model consistency
`Must` · **M8** · Decisions: D5, D33 · Depends on: FR-071

**Description:** If the configured embedding model differs from the one used for stored chunks, the knowledge base shall report `reindex_required`, and retrieval shall return a typed error instead of mixing results.

**Acceptance criteria:**
1. Changing the model configuration → status `reindex_required`.
2. In that state, retrieval returns `knowledge_reindex_required`.
3. After a full re-index, the status returns to `ok`.

#### FR-074 — Semantic retrieval
`Must` · **M8** · Decisions: D1, D5 · Depends on: FR-071, FR-073

**Description:** Retrieval shall return the top CFG-08 chunks for a query, with score and source reference, optionally filtered by service tag (untagged chunks are always eligible).

**Acceptance criteria:**
1. At most CFG-08 results, ordered by score, highest first.
2. With a service filter, chunks tagged with another service are excluded.

#### FR-075 — Demo runbooks 🔁
`Must` · **M8** · Decisions: D1, D2, D11 · Depends on: FR-074

**Description:** The repository shall contain the runbooks listed in the scenario catalog (§4.1.0), each tagged with its target service.

**Acceptance criteria:**
1. Every runbook path in §4.1.0 exists and is indexed.
2. For each scenario, retrieval with its reference query ranks its runbook's chunk in the **top 3**.

#### FR-076 — Knowledge base search UI
`Should` · **M8** · Decisions: D1 · Depends on: FR-074

**Description:** Users shall search the knowledge base from the UI.

**Acceptance criteria:**
1. Results show the heading, a snippet, the score and a GitHub link.

#### FR-077 — Hybrid search
`Could` · **M8** · Decisions: D1 · Depends on: FR-074

**Description:** Retrieval shall combine keyword and vector scores.

**Acceptance criteria:**
1. A query containing an exact error code ranks the chunk with that code first.

#### FR-078 — Similar past incidents
`Could` · **M8** · Decisions: D19 · Depends on: FR-059, FR-074

**Description:** Resolved incidents that have a resolution summary shall be retrievable as "similar past incidents".

**Acceptance criteria:**
1. After a resolved S1 incident, a new S1 run retrieves it in the top 3.

---

## 4.9 M9 — AI Investigation

> The LLM and embedding provider abstractions are technical constraints (TC-03, TC-04).

#### FR-079 — Investigation trigger
`Must` · **M9** · Decisions: D13, D6, D12 · Depends on: FR-024, FR-053

**Description:** Authorized users shall start an AI investigation for an incident manually.

**Acceptance criteria:**
1. Engineer and Admin get `202` and a new investigation with status `pending`. Viewer gets `403`.
2. A trigger while an investigation for the same incident is `pending` or `running` returns `409`.
3. No investigation is ever started without a user trigger.

#### FR-080 — Evidence collection 🔁
`Must` · **M9** · Decisions: D20, D1, D34 · Depends on: FR-016, FR-017, FR-018, FR-043, FR-053, FR-067, FR-074, FR-117

**Description:** For the incident's affected services and the window [`started_at` − CFG-26, `resolved_at` or now], the system shall collect anomaly records, metric series summaries, sampled error logs, summarized error and slow traces, correlated changes, and the top-k runbook chunks. Each **evidence item** gets:
- a stable ID (for example `EV-007`), unique within the run
- a type: `anomaly` | `metric` | `log` | `trace` | `change` | `runbook`
- a source reference: metric query + time range; log timestamp + trace ID; trace ID; change URL; or runbook path + heading + URL
- its content

**Acceptance criteria:**
1. For the S1 fixture, the pack contains at least one item of each type (anomaly, metric, log, trace, runbook).
2. Every item has a unique ID, a type, a non-empty source reference and content.
3. An unavailable source (FR-019 error, or FR-073 `reindex_required`) produces an **evidence gap** entry (source + reason), and the investigation continues.
4. 🔁 If telemetry collection was `degraded` or `unavailable` (FR-117) during part of the window, an evidence gap records those periods, so the AI doesn't interpret missing data as zero activity.

#### FR-081 — Evidence budget
`Must` · **M9** · Decisions: D5, D27, D33 · Depends on: FR-080

**Description:** The pack shall be ≤ CFG-14 characters. Items are dropped in this order of priority, lowest dropped first: anomalies > changes > runbooks > traces > logs > metrics.

**Acceptance criteria:**
1. An oversized pack is reduced to ≤ CFG-14, dropping lower-priority items first.
2. The dropped items (IDs and counts) are recorded in the run.

#### FR-082 — Evidence redaction
`Must` · **M9** · Decisions: D25 · Depends on: FR-080

**Description:** Before any evidence is sent to an LLM provider, configurable patterns shall be masked: API keys and tokens, bearer tokens, passwords in connection strings, email addresses.

**Acceptance criteria:**
1. For a fixture containing each pattern, the payload sent to a fake provider contains `[REDACTED:<type>]` and none of the original values.
2. The stored evidence snapshot is the redacted version.
3. Patterns can be extended through configuration.
4. Redaction runs on every provider path (Claude, OpenAI, Ollama). This is verified by the provider contract tests.

#### FR-083 — Structured investigation output 🔁
`Must` · **M9** · Decisions: D5, D6 · Depends on: FR-080

**Description:** The LLM output shall follow a versioned JSON Schema stored in the repository:
- `summary` (string)
- `hypotheses[]`: `rank`, `title`, `explanation`, `confidence` (`low` | `medium` | `high`), `evidence_ids[]` (**at least 1**)
- `recommended_actions[]`: `step`, `rationale`, `evidence_ids[]` (**at least 1**), optional `runbook_evidence_id`

The system adds `schema_version`, the `evidence_gaps` from FR-080, and run metadata. The LLM doesn't produce these.

**Acceptance criteria:**
1. The schema file exists, is versioned and requires `minItems: 1` for both `evidence_ids` arrays.
2. Every stored `completed` result validates against the schema.
3. Hypothesis ranks start at 1 and are unique and consecutive.

#### FR-084 — Output validation and citation integrity 🔁
`Must` · **M9** · Decisions: D5, D6 · Depends on: FR-080, FR-081, FR-083

**Description:** Each LLM output shall be validated against the schema and **against the evidence pack as sent**. An output is invalid if any of these holds:
- the schema is violated
- a hypothesis or recommended action cites an ID that isn't in the pack as sent (this includes items dropped by FR-081)
- a `runbook_evidence_id` doesn't refer to an item of type `runbook` in the pack

An invalid output gets one retry. If the retry is also invalid, the run becomes `failed`.

**Acceptance criteria (fake LLM provider):**
1. Invalid JSON, then invalid again → `failed`, reason `invalid_output`, exactly 2 LLM calls.
2. A hypothesis citing an unknown ID → invalid (`invalid_citation`).
3. A recommended action citing an unknown ID → invalid (`invalid_citation`).
4. A hypothesis **or** recommended action with an empty `evidence_ids` → invalid (`invalid_output`).
5. `runbook_evidence_id` referring to a `log` item, or to an unknown ID → invalid (`invalid_citation`).
6. Citing an item dropped by the budget → invalid (`invalid_citation`).
7. Invalid then valid → `completed`, 2 calls. Valid on the first call → `completed`, 1 call.
8. A `failed` run never exposes hypotheses or actions through the API or UI.

#### FR-085 — Evidence traceability
`Must` · **M9** · Decisions: D20, D6 · Depends on: FR-083, FR-086

**Description:** Every evidence ID cited in a completed result shall resolve to the stored evidence item and its original source.

**Acceptance criteria:**
1. For each cited ID, the API returns the item's type, content and source reference.
2. Log and trace items include a trace ID. Change items include a URL. Runbook items include path, heading and URL.
3. Resolution reads from the stored snapshot, so it still works after the telemetry has expired.

#### FR-086 — Investigation persistence and versioning
`Must` · **M9** · Decisions: D5, D13 · Depends on: FR-079, FR-080

**Description:** Each run shall store: the redacted evidence snapshot, provider, model, prompt template version, output, status, failure reason, timestamps, and the triggering user. Re-runs create new versions, and earlier versions are kept.

**Acceptance criteria:**
1. Three runs → three versions, with the latest marked current.
2. All fields are stored for both `completed` and `failed` runs.

#### FR-087 — Provider selection by configuration
`Must` · **M9** · Decisions: D5 · Depends on: FR-086

**Description:** The LLM provider (Claude, OpenAI or Ollama) and model shall be selected through configuration only (TC-03).

**Acceptance criteria:**
1. Changing the provider variable and restarting changes the provider recorded on new runs, with no code change.
2. A contract test suite runs against each adapter (with mocked or recorded responses) and passes FR-082 to FR-084.
3. An unknown provider value makes startup fail with a clear message.

#### FR-088 — Advisory-only AI 🔁
`Must` · **M9** · Decisions: D6, D24 · Depends on: FR-054, FR-083, FR-086

**Description:** AI output is advisory only. An investigation run may write **only**:
- (a) its own investigation records (snapshot, output, status, usage)
- (b) the incident timeline events `investigation_started`, `investigation_completed` and `investigation_failed`

The run, and anything in the AI output, shall **never**:
- change incident fields (status, severity, `started_at`, affected services, anomalies)
- change catalog, configuration, users or knowledge
- send notifications
- call any external system other than the configured LLM provider and DevPulse's own read-only telemetry and knowledge queries
- execute commands

The LLM is given **no tools or functions**.

**Acceptance criteria:**
1. API responses include `advisory: true`, and the UI shows an "AI-generated, verify before acting" label.
2. After a completed run whose output contains texts like "set status to Resolved" or "restart payment", the incident's fields and the catalog are unchanged, and only the allowed timeline events were added.
3. During a run, a network test double records outbound calls only to the LLM provider and the telemetry and knowledge backends.
4. Every provider request contains no tool or function definitions.
5. Lifecycle timeline events are created with actor `system`, and no webhook is sent for them.

#### FR-089 — Asynchronous execution 🔁
`Must` · **M9** · Decisions: D24, D3 · Depends on: FR-079, FR-086

**Description:** Investigations shall run in the background, in-process, without a message broker (TC-11). The status moves `pending → running → completed | failed`, and the status is stored in PostgreSQL.

**Acceptance criteria:**
1. The trigger returns within 1 s, regardless of LLM latency.
2. The status can be read at any time and only moves forward.
3. On core startup, any run in `pending` or `running` is marked `failed` with reason `interrupted`, and an `investigation_failed` event is added.

#### FR-090 — Timeout and failure handling
`Must` · **M9** · Decisions: D5, D24, D33 · Depends on: FR-089

**Description:** Provider errors and timeouts (CFG-15 per call) shall produce `failed` runs with a reason. They never affect the incident itself.

**Acceptance criteria:**
1. A provider that times out → `failed`, reason `timeout`, within CFG-15 + 5 s of the call.
2. An unavailable provider → `failed`, reason `provider_error`, with an `investigation_failed` event. The incident's fields are unchanged.

#### FR-091 — Investigation feedback
`Should` · **M9** · Decisions: D11, D16 · Depends on: FR-024, FR-086

**Description:** Authorized users shall rate an investigation as helpful or not helpful, with an optional comment.

**Acceptance criteria:**
1. One rating per user per version. A new rating replaces the old one.
2. Aggregates are available per provider and model only, never per user.

#### FR-092 — Token and cost tracking
`Should` · **M9** · Decisions: D5 · Depends on: FR-086

**Description:** Each run shall record input and output tokens, plus the estimated cost for hosted providers.

**Acceptance criteria:**
1. The token counts reported by the provider are stored.
2. Cost uses configurable per-model prices. Ollama runs cost 0.

#### FR-093 — Follow-up questions
`Could` · **M9** · Decisions: D6 · Depends on: FR-084, FR-086

**Description:** Users shall ask follow-up questions about a completed investigation. The FR-084 citation rules apply.

**Acceptance criteria:**
1. Every answer cites only IDs from the run's evidence pack.

---

## 4.10 M10 — Notifications

> **Terminology (🔁):**
> - A **notification event** is one logical occurrence, with a unique `event_id`.
> - A **delivery** is that event sent to one target.
> - An **attempt** is one HTTP request for a delivery. Attempt 1 is the **initial attempt**; attempts 2 and later are **retries** (FR-098).

#### FR-095 — Target routing
`Must` · **M10** · Decisions: D8, D14 · Depends on: FR-031, FR-033, FR-053

**Description:** The targets for an incident are the distinct webhook URLs of the owning teams of the affected services. If there are none, the global fallback URL (from environment configuration) is used. If that is also missing, there is no target.

**Acceptance criteria:**
1. Services owned by two teams → both URLs.
2. Two services owned by the same team → that team's URL once.
3. No team URL → the fallback URL. No fallback → an empty target set, logged as `notification_skipped`.

#### FR-096 — Versioned payload
`Must` · **M10** · Decisions: D8 · Depends on: FR-053

**Description:** The payload shall follow a documented JSON Schema: `schema_version`, `event_type`, `event_id`, `occurred_at`, an incident summary (ID, title, severity, status, affected services, `started_at`, `detected_at`), and a UI link. Each attempt carries its attempt number in a header.

**Acceptance criteria:**
1. Every payload validates against the schema in the repository.
2. All attempts for the same event carry the same `event_id` and an identical body.
3. No secrets or evidence content are included.

#### FR-094 — Incident notification events 🔁
`Must` · **M10** · Decisions: D8 · Depends on: FR-051, FR-052, FR-054, FR-095, FR-096

**Description:** On `incident.created`, `incident.severity_changed` and `incident.status_changed`, the system shall create **one** notification event, and make **exactly one initial attempt** per target. Further attempts happen only through FR-098. Each delivery ends as `delivered` or `failed`, and the timeline records `notification_sent` or `notification_failed` **once per delivery**, not once per attempt.

**Acceptance criteria:**
1. One incident creation with 2 targets → 1 event, 2 deliveries, 2 initial attempts (attempt number 1).
2. Receiver returns `200` → delivery `delivered`, one `notification_sent` event.
3. Without FR-098 (or with CFG-11 = 0), a receiver returning `500` → exactly 1 attempt, delivery `failed`, one `notification_failed` event.
4. Changing an incident's severity twice → 2 distinct events with different `event_id`s.

#### FR-097 — Non-blocking delivery 🔁
`Must` · **M10** · Decisions: D8, D33 · Depends on: FR-094

**Description:** Delivery shall start only after the incident change is committed, and run outside the incident-processing flow. A delivery problem never delays, blocks or rolls back incident processing. Each attempt times out after CFG-18.

**Acceptance criteria:**
1. With a receiver that never responds, the incident is created within the same cycle, and the attempt fails after CFG-18 (±1 s).
2. With a receiver returning `500`, the incident data is unchanged.

#### FR-098 — Retries with backoff and delivery log 🔁
`Should` · **M10** · Decisions: D8 · Depends on: FR-094, FR-097

**Description:**
- **Retryable outcomes:** timeout, connection error, `408`, `429`, `5xx`. Any other `4xx` fails immediately, without retries.
- **Schedule:** retry *n* (n = 1…CFG-11) is sent CFG-19 × 2^(n−1) seconds after the previous attempt fails. With defaults: 2, 4, 8, 16, 32 s.
- **Limit:** at most 1 + CFG-11 attempts per delivery.
- **Delivery log:** every attempt is logged with `event_id`, target, attempt number, status code, duration, error.
- **Restarts:** pending retries are stored in PostgreSQL and resume after a restart.

**Acceptance criteria:**
1. Fails twice, then succeeds → 3 attempts (numbers 1, 2, 3), `delivered`, one `notification_sent` event.
2. Always `503` → 6 attempts (1 initial + 5 retries), `failed`, one `notification_failed` event.
3. `400` → 1 attempt, `failed`, no retries.
4. Measured gaps between attempts (fake clock) are 2, 4, 8, 16 and 32 s.
5. Restart while a retry is pending → the retry runs after startup, at or after its scheduled time.
6. The delivery log has one entry per attempt.

#### FR-099 — Payload signing
`Should` · **M10** · Decisions: D8 · Depends on: FR-096

**Description:** Each attempt shall be signed with HMAC-SHA256 over timestamp + body, using a per-target secret.

**Acceptance criteria:**
1. A receiver using the documented algorithm verifies the signature.
2. A modified body or timestamp fails verification.

---

## 4.11 M11 — Reliability Analytics

> Analytics are never broken down by individual (TC-12, Must).

#### FR-100 — Incident counts and severity distribution
`Should` · **M11** · Decisions: D15, D16 · Depends on: FR-033, FR-053

**Description:** The system shall report incident counts and severity distribution per service and per team for a chosen period. Incidents are counted by `started_at`, and detected and manual incidents are both included.

**Acceptance criteria:**
1. Counts match the expected values for a seeded dataset.
2. An incident affecting two services counts once for each service. An incident affecting two services of the same team counts once for that team.

#### FR-101 — MTTD and MTTR 🔁
`Should` · **M11** · Decisions: D23, D15 · Depends on: FR-051, FR-053, FR-057 (optional)

**Description:**
- **MTTD** = mean(`detected_at` − `started_at`) over incidents with `source=detected`. Manual incidents (`detected_at` null) are **always excluded**.
- **MTTR** = mean(`resolved_at` − `started_at`) over incidents **currently** in status `Resolved`, both detected **and manual**. Manual incidents are included because their `started_at` and `resolved_at` are always defined.
- A reopened incident counts toward MTTR only once it is resolved again, using its latest `resolved_at`.
- Each metric is reported with its sample size *n*. If *n* = 0, the value is "no data" (not 0).

**Acceptance criteria (seeded dataset):**
1. MTTD and MTTR equal hand-calculated values (±1 s).
2. A manual resolved incident changes MTTR and doesn't change MTTD.
3. Open and reopened-but-unresolved incidents are excluded from MTTR.
4. Editing `started_at` updates both metrics.
5. A period with no resolved incidents returns MTTR "no data", with n = 0.

#### FR-102 — Reliability trends
`Should` · **M11** · Decisions: D15 · Depends on: FR-100, FR-101

**Description:** Counts, MTTD and MTTR shall be available in ISO-week buckets.

**Acceptance criteria:**
1. Weeks without incidents appear with a count of 0 and MTTD/MTTR "no data".

---

## 4.12 M12 — Web Dashboard

#### FR-103 — Login UI and session
`Must` · **M12** · Decisions: D7, D12 · Depends on: FR-021, FR-027

**Description:** The UI shall provide login, logout and session-expiry handling.

**Acceptance criteria:**
1. Invalid credentials show a generic error.
2. An expired session redirects to login on the next action, without exposing technical details.

#### FR-104 — Role-aware UI
`Must` · **M12** · Decisions: D7, D12, D26 · Depends on: FR-024, FR-103

**Description:** Navigation and controls shall follow the Permission Matrix. The backend remains the authority.

**Acceptance criteria:**
1. Viewer: no status/severity controls, no "Investigate with AI", no sync triggers, no configuration screens.
2. Engineer: sees detector configuration and sync triggers; doesn't see user, team, service, GitHub, knowledge-source or webhook administration.
3. Going directly to a forbidden URL shows "Not authorized".

#### FR-105 — Service health overview 🔁
`Must` · **M12** · Decisions: D7, D11, D34 · Depends on: FR-016, FR-034, FR-045, FR-053, FR-117

**Description:** For each registered service, show:
- status (precedence: `In incident` > `Telemetry unavailable` > `Telemetry degraded` > `Insufficient data` > `Healthy`). `Telemetry unavailable` and `Telemetry degraded` follow the FR-117 collection state
- a platform-wide banner whenever collection isn't `healthy`, showing the state and since when
- golden-signal mini-charts for the last hour
- open incident count
- owning team

**Acceptance criteria:**
1. Each status appears under its defined condition, following the precedence order (component test with mocked API).
2. Data refreshes at least every 30 s without a full page reload.
3. If the metrics backend is unavailable, the page still renders and shows `Telemetry unavailable`.
4. With the Collector stopped, every service shows `Telemetry degraded` and the banner is visible. No service shows a throughput drop or `Healthy`.
5. With the Payment container stopped and collection `healthy`, Payment's throughput chart shows 0 (a silent zero, visually marked as such), and the other services stay `Healthy`.

#### FR-106 — Incident list UI
`Must` · **M12** · Decisions: D7 · Depends on: FR-055, FR-104

**Description:** An incident list with the filters, sorting and pagination of FR-055.

**Acceptance criteria:**
1. Filter state is kept in the URL.
2. Severity and status are shown as text labels, not by color alone.

#### FR-107 — Incident detail UI
`Must` · **M12** · Decisions: D7, D1, D22 · Depends on: FR-019, FR-051, FR-052, FR-054, FR-067, FR-068, FR-104

**Description:** Incident detail: summary, status and severity controls (by role), `source`, affected services, anomalies with charts, timeline, correlated changes.

**Acceptance criteria:**
1. Each section renders from API data. A section whose data source is unavailable shows an explicit "unavailable" state, and the rest of the page still renders.
2. A status change appears in the timeline without a page reload.
3. `signals_recovered` events are visually distinct and don't look like a resolution.

#### FR-108 — Investigation UI
`Must` · **M12** · Decisions: D7, D13, D6 · Depends on: FR-079, FR-083, FR-085, FR-089, FR-104

**Description:** The investigation view shows:
- the "Investigate with AI" button (by role) and the run status
- hypotheses with confidence and clickable citations
- recommended actions with clickable citations and runbook links
- evidence gaps
- run history
- the advisory label

**Acceptance criteria:**
1. Clicking a citation shows that exact evidence item from the snapshot.
2. `pending`/`running` show progress. `failed` shows the reason and no content.
3. The advisory label is always visible on results.

#### FR-109 — Configuration screens 🔁
`Must` · **M12** · Decisions: D7, D12, D14, D26 · Depends on: FR-025, FR-031, FR-032, FR-042, FR-061, FR-065, FR-070, FR-072, FR-104

**Description:** Screens are role-restricted:

| Screen | Admin | Engineer | Viewer |
|---|:-:|:-:|:-:|
| Detector configuration (view and edit) | ✅ | ✅ | ❌ |
| Sync status + "Sync now" (GitHub, knowledge) | ✅ | ✅ | status only |
| Users | ✅ | ❌ | ❌ |
| Teams (including webhook URLs) | ✅ | ❌ | ❌ |
| Services (including GitHub attribution settings) | ✅ | ❌ | ❌ |
| Knowledge sources | ✅ | ❌ | ❌ |
| Active LLM/embedding provider (read-only) | ✅ | ❌ | ❌ |

**Acceptance criteria:**
1. Each screen performs its operations through the API and shows the API's validation errors.
2. Visibility matches the table above for each role (component test per role).
3. Secrets (tokens, webhook secrets) are never displayed.

#### FR-110 — Grafana deep links
`Should` · **M12** · Decisions: D7 · Depends on: FR-107

**Description:** Links shall open Grafana with the relevant service, trace or time range preselected.

**Acceptance criteria:**
1. A trace link opens the trace view for that ID.
2. An incident link opens a dashboard for the incident window.

#### FR-111 — Reliability overview page
`Should` · **M12** · Decisions: D15, D16 · Depends on: FR-100, FR-101, FR-102

**Description:** A page that displays FR-100 to FR-102.

**Acceptance criteria:**
1. Filters by team, service and period. No control groups by person.
2. Each MTTD/MTTR value shows its sample size *n*.

#### FR-112 — Fault control panel
`Could` · **M12** · Decisions: D2 · Depends on: FR-006, FR-104

**Description:** Admins shall enable and disable faults from the UI.

**Acceptance criteria:**
1. Actions call the fault API. Non-Admins can't see or use the panel.

#### FR-113 — Dark mode
`Could` · **M12** · Decisions: D7 · Depends on: —

**Description:** Users can switch between light and dark themes.

**Acceptance criteria:**
1. The choice persists across sessions in the same browser.

---

## 4.13 M13 — Platform Operations

> Compose, environment configuration, migrations, CI and in-process background work are technical constraints (§4.16). Structured logging, self-instrumentation and Grafana provisioning are NFR candidates (§4.17).

#### FR-114 — Liveness and readiness endpoints 🔁
`Must` · **M13** · Decisions: D21, D34 · Depends on: FR-117

**Description:** The core shall expose liveness and readiness endpoints that don't require authentication.

**Acceptance criteria:**
1. Liveness returns `200` whenever the process is running.
2. Readiness returns `200` only when the database is reachable and migrations are at the latest version. Otherwise `503`.
3. Readiness reports the database, Prometheus, Loki, Tempo and LLM provider each as `ok` or `unavailable`. It also reports the telemetry collection state (FR-117). Telemetry or LLM outages are reported but don't make readiness fail.
4. Neither endpoint exposes secrets, library versions or stack traces.

---

## 4.14 M14 — Documentation & Developer Experience

#### FR-115 — OpenAPI documentation
`Must` · **M14** · Decisions: D4, D11 · Depends on: FR-024

**Description:** The core shall publish an OpenAPI 3 specification.

**Acceptance criteria:**
1. The specification is valid (checked in CI).
2. Every endpoint documents its authentication requirement and allowed roles, consistent with the Permission Matrix.

#### FR-116 — Demo seed data
`Should` · **M14** · Decisions: D11 · Depends on: FR-035, FR-053

**Description:** An optional seed command shall create sample historical incidents.

**Acceptance criteria:**
1. After seeding, the incident list and reliability pages show data.
2. Seeded records are marked `seed=true` and can be removed with one command.

---

## 4.15 Traceability — Must Have demo path 🔁

| # | Demo step | Requirements (all Must) |
|---|---|---|
| 1 | Fault injection with preconditions (§4.1.1), including bad deploy in GitHub mode | FR-005 – FR-010 |
| 2 | Telemetry collected (logs, metrics, traces) and collection state checked | FR-003, FR-004, FR-012, FR-013, FR-014, FR-117 |
| 3 | Metric anomaly detection | FR-038 – FR-045 |
| 4 | Incident matching, creation & severity | FR-053, FR-050, FR-049, FR-052 |
| 5 | Webhook notification (initial attempt) | FR-095, FR-096, FR-094, FR-097 |
| 6 | Incident timeline | FR-054, FR-107 |
| 7 | GitHub change correlation | FR-061 – FR-065, FR-067, FR-068 |
| 8 | Manual AI investigation | FR-079 – FR-082, FR-086 – FR-090, FR-108 |
| 9 | Evidence-backed root cause and recommendations | FR-083, FR-084, FR-085 |
| 10 | RAG runbook retrieval | FR-070 – FR-075 |
| 11 | Manual resolution | FR-051, FR-056 |
| — | Security across all steps | FR-021 – FR-027, FR-104 |

Changes since v2: FR-066 (Should) is not part of the path; the bad deploy uses GitHub mode. FR-089 (Must, D24) is in step 8. FR-098 (Should) is not part of the path; step 5 relies on the initial attempt only. **v4:** FR-117 was added to step 2 (D34), and the preconditions to step 1.

---

## 4.16 Technical constraints

| ID | Constraint | Pri | Decisions | Verification |
|---|---|---|---|---|
| TC-01 | Core modules access telemetry only through M2 interfaces. Only M2 adapters call Prometheus, Loki or Tempo. | Must | D3, D4 | Import-rule check in CI |
| TC-02 | Detectors implement one common interface. Adding a detector requires no change in M6, M9 or M10. | Must | D9 | A test-only detector is added with changes only in M5 |
| TC-03 | LLM access goes through a provider abstraction (Claude, OpenAI, Ollama). Business logic doesn't import provider SDKs. | Must | D5 | Import-rule check; contract tests (FR-087) |
| TC-04 | Embeddings go through a provider abstraction (hosted + Ollama). | Must | D5 | As TC-03 |
| TC-05 | Retrieval accepts new source types without changes to its callers. | Must | D19 | A test-only source type is plugged in without changing M9 |
| TC-06 | Single deployable core (modular monolith) with explicit module boundaries. No cross-module data access outside a module's public interface. | Must | D4 | Import-rule check |
| TC-07 | `docker compose up` starts the whole stack, including the separate demo PostgreSQL container. The only manual step is creating `.env`. **`DEMO_GITHUB_TOKEN` is passed only to the demo-script container, never to the DevPulse core** (D32). | Must | D10, D21, D28, D32 | CI smoke test; check on the resolved Compose configuration |
| TC-08 | All configuration comes from environment variables, with a documented `.env.example`, no committed secrets, and range, type and unit validation that fails fast (§4.0.6). Both GitHub tokens are environment-only, listed empty in `.env.example`, ignored by Git (`.env` in `.gitignore`), and never stored in the database (D32). | Must | D21, D27, D32, D33 | Secret scan in CI; startup validation tests; database-dump token search (FR-061) |
| TC-09 | Database schema changes go through versioned migrations. | Must | D21 | CI applies migrations to an empty DB |
| TC-10 | CI runs lint, type checks, tests and image builds on every push and PR. | Must | D21 | Pipeline definition |
| TC-11 | No message broker or external job system. Background work (detection, sync, investigations, webhook delivery and retries) runs in-process, with state in PostgreSQL. | Must | D3, D4, D24 | Compose file review |
| TC-12 | No data model, API or UI aggregates, ranks or scores by individual user or commit author. | Must | D16 | Contract test: no per-person grouping parameter exists |

## 4.17 NFR candidates (Section 5)

Structured JSON logging in the core (Must, D21) · OpenTelemetry self-instrumentation (Should, D21) · Grafana provisioning (Should, D21) · performance targets · security hardening (headers, CORS, dependency scanning) · test coverage targets · usability and accessibility · portability (minimum host resources) · reliability and restart behavior.

## 4.18 Documentation deliverables

| ID | Deliverable | Pri |
|---|---|---|
| DOC-01 | README with quick start, plus a documented `.env.example` (every CFG with meaning, unit, default, range) | Must |
| DOC-02 | Architecture documentation (context, container, module diagrams) | Must |
| DOC-03 | ADRs for decisions with meaningful trade-offs (at least D3, D4, D5, D9, D17, D24, D29, TC-11) | Must |
| DOC-04 | Demo guide covering every scenario in §4.1.0, the preconditions (§4.1.1) and waiting times, and the S3 GitHub setup: creating a fork, the two fine-grained tokens and their exact permissions (D32), and the optional DevPulse demo account | Must |
| DOC-05 | Recorded demo video / GIFs | Could |

## 4.19 Excluded from v1 (scope guard)

None of these appears as an FR: Kafka/Redpanda · ML detectors · automatic AI investigation · automated remediation · Slack/email · GitHub Issues creation · GitHub webhooks · source-code analysis · SSO/OAuth · org hierarchies / on-call schedules · Kubernetes/cloud · multi-tenancy · individual developer metrics.

## 4.20 Dependency integrity and consistency checks

The validator `docs/requirements/tools/validate_fr.py` checks this file automatically:

```
python3 docs/requirements/tools/validate_fr.py docs/requirements/04-functional-requirements.md
```

It first runs self-tests on synthetic graphs: a direct cycle, an indirect 3-node cycle, a self-dependency, an unknown reference, a Must → Should dependency without `(optional)`, and a clean graph that must produce no error. It then runs 12 checks on this file:

1. Every FR heading has exactly one metadata line (priority, module, decisions, `Depends on`), and every comma-separated `Depends on` entry is parsed.
2. FR IDs are unique and contiguous (FR-001 … FR-117).
3. Every dependency refers to an existing FR (or TC).
4. There are no cycles, direct or indirect (depth-first search over the whole graph).
5. No Must FR depends on a Should/Could FR unless the dependency is marked `(optional)`.
6. Priorities match Section 3 (23 Should and 10 Could, listed explicitly; everything else Must) and the decision-mandated priorities (D18, D24, D25, D33, D34), and each such FR cites its decision.
7. Every FR's module matches the M1–M14 section it appears in.
8. Decision IDs are within D1–D34, and D22–D34 each appear exactly once in the register table (§4.0.3).
9. Every FR has exactly one Description and one Acceptance criteria block, no two FRs share a description, and criteria are numbered 1…n without gaps or repeats.
10. FR-009 and FR-010 are independent, in their dependencies and in their text.
11. No open-question marker or pending question reference remains outside the revision history, the decision register and §4.21.
12. Every FR reference in the text exists.

The exit code is 0 only if every check passes. A mutation test (faults injected into copies of this file) confirmed that each check detects its fault.

Notes:
- The scenario preconditions (§4.1.1) and the scenario catalog (§4.1.0) are shared reference definitions. FR-009 (S1, S2) and FR-010 (S3) each use them directly, and neither depends on the other.
- FR-039, FR-040 and FR-041 have no FR dependencies. They are pure functions defined by §4.5.0, used by FR-038 through its configuration (FR-042).
- Requirements appear in reading order. In M6 and M10 that differs from numeric order, so each requirement comes after the ones it depends on. FR-117 appears in M2, right after FR-019.

---

## 4.21 Open questions

**None.** All questions raised during the Section 4 reviews are resolved:

| Q | Resolved by |
|---|---|
| Q1–Q10 | D22–D31 |
| Q11 | D32 |
| Q12, Q13 | D33 |
| Detection behavior review | D34 |

### Clarifications applied in v4–v5 (included in this validation)

| Item | Where |
|---|---|
| The baseline window is [onset − CFG-02, onset) while the anomaly is active, and slides again after clearing, with anomaly periods permanently excluded. | §4.5.0, D34, FR-038 AC9–AC11 |
| The correlation window extends to the end of the onset step, so a deployment inside the first anomalous step is caught. | FR-067 |
| Optional DevPulse demo credentials, used only to trigger an immediate sync in S3. | FR-010 |
| Scenario preconditions with `--force`. | §4.1.1 |
| Fail-safe collection state (H1–H4, rules R1–R6). A simultaneous stop of all services shows as `degraded` (documented limitation). | FR-117 |
| Demo services export metrics every 10 s. | FR-003 |
