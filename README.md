# DevPulse

DevPulse is an AI-powered observability and incident intelligence platform, developed as a portfolio project. It is intended to help on-call engineers and SREs detect anomalies in service telemetry, group them into incidents, correlate them with recent code changes, and investigate them with AI assistance.

> **Project status: requirements definition.** Implementation has not started. Nothing described below exists as working software yet.

## Intended capabilities

The planned v1 scope, as defined in the requirements:

- **Telemetry ingestion** through OpenTelemetry, with metrics, logs and traces stored in Prometheus, Loki and Tempo.
- **A demo environment**: e-commerce microservices (Order, Payment, Inventory) instrumented with OpenTelemetry, with fault injection.
- **Statistical anomaly detection** behind a pluggable detector interface.
- **Incident management**: anomalies grouped into incidents, with service ownership by team.
- **Change correlation** with GitHub commits, pull requests, releases and deployments.
- **AI-assisted investigation**, triggered manually and recommendation-only (no automatic remediation), with support for several LLM providers, including local models.
- **A web dashboard**, role-based access control and webhook notifications.

## Requirements status

| Section | Document | Version | Status |
|---|---|---|---|
| 4: Functional requirements | [`docs/requirements/04-functional-requirements.md`](docs/requirements/04-functional-requirements.md) | v6 | **Frozen** |
| 5: Non-functional requirements | [`docs/requirements/05-non-functional-requirements.md`](docs/requirements/05-non-functional-requirements.md) | v12 | **DRAFT, not approved** |

- **Section 4 v6 is frozen.** The document's internal status line still reads "DRAFT v6, awaiting final validation". Its v6 content was later frozen, and its raw-byte SHA-256 is recorded in Section 5 (§5.0.6). The Section 5 validator checks that hash and fails on any byte change. The hash was recorded after the freeze, not at the moment of approval (see §5.0.6).
- **Section 5 v12 is a DRAFT and has not been approved.** It records one open question, Q35 (§5.15): how to close the conflict in NFR-062 between the strict AC14 verification (D60) and the fixed 10 s export and health-scrape intervals of FR-003 and FR-117. Decision D58 is proposed and not satisfied by the current experimental evidence. Section 5 can't be approved while Q35 is open.
- **D60** is a reading of FR-117 AC14 that is used for Section 5 verification. It applies to AC14 only. FR-117 and the rest of Section 4 are unchanged.
- **Later sections and the implementation have not started.**

### Sections 1–3 are not included

Both documents refer to Sections 1–3 and to decisions D1–D21 from the Decision Register. **That material is not part of this public repository and is not available here.** The references are kept as written, because Sections 4 and 5 are recorded as they were reviewed. Section 4 lists D22–D34, and Section 5 lists D35 onwards.

## Experiment evidence

[`docs/requirements/evidence/nfr-062-ac14-restart/`](docs/requirements/evidence/nfr-062-ac14-restart/) archives the Collector-restart experiments cited by NFR-062 and D58. It contains:

- the raw Prometheus samples and trial logs
- the evaluation scripts
- the stand-in service code, plus the Compose, Collector and Prometheus configurations
- container logs, environment snapshots, and a SHA-256 manifest

The published evaluation figures can be reproduced offline with Python 3. Its [README](docs/requirements/evidence/nfr-062-ac14-restart/README.md) describes the results, how to reproduce them, their provenance and their limitations. These are throwaway experiments with stand-in services, not DevPulse code.

## Validating the requirements

Both validators use only the Python 3 standard library. Run them from the repository root:

```sh
# Section 4 (functional requirements): the document path is required
python3 docs/requirements/tools/validate_fr.py docs/requirements/04-functional-requirements.md

# Section 5 (non-functional requirements): runs its self-tests, then its checks,
# and verifies the frozen Section 4 hash
python3 docs/requirements/tools/validate_nfr.py
```

Exit code `0` means every check passed.

**Passing validators do not mean that Section 5 is approved.** The validators check structure, consistency and traceability. They can't judge whether the requirements are correct or complete. Section 5 is approved only by an explicit review decision, recorded in the document's status line.

## License

DevPulse is licensed under the [Apache License 2.0](LICENSE) (SPDX: `Apache-2.0`). See also [`NOTICE`](NOTICE).
