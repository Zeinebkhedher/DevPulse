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
| 5: Non-functional requirements | [`docs/requirements/05-non-functional-requirements.md`](docs/requirements/05-non-functional-requirements.md) | v11 | **DRAFT, not approved** |

- Section 4 is frozen. Its raw-byte SHA-256 is recorded in Section 5 (§5.0.6) and checked by the Section 5 validator.
- Section 5 is under review. It records one open item: decision D58 is proposed and not satisfied by the current experimental evidence (see NFR-062).
- Later sections and the implementation have not started.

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
