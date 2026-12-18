# TB recovery register (2026-12-18; documentation and recovery phase only)

Status codes:
- **O** original bytes, copied from a surviving file.
- **R✓** reconstructed, matching a SHA-256 recorded on 2026-12-17.
- **R?** reconstructed, with no recorded hash to check against.
- **L** lost; the hash is known only from the record.
- **L-** lost; no hash recorded.
- **N** never existed: no file was ever written.

Reconstructed files are not originals. A matching hash shows the bytes equal the original's recorded hash; it does not
show that the original was correct, reviewed or approved.

Sources:
- T1 = session transcript `14d49d68-3951-4621-bd44-1e317ed1718a.jsonl` (local session store; path withheld in the published copy).
- Replay = `replay_tb.py` applied to T1 (log in `replay_log.txt`).
- Original location of everything lost: a temporary scratchpad directory (absolute path withheld in the published copy), cleared by a reboot on 2026-12-18.

## Protocols
| File (under replay_root/) | Status | SHA-256 | Source | Cannot be verified |
|---|---|---|---|---|
| tb/PROTOCOL_TB_rev2.md | R✓ | 4ca035c4ae62145c42d54539a788fe324635b84d7314603cdbd90afe2cadd45b | T1 Write 09:44 | — |
| tb/PROTOCOL_TB_rev3.md | R✓ | b6f6837c55ef7d8d9e7b2004723b4abe775df7eb22b40165356ea86e203c0773 | T1 Write 10:18 | — |
| rev4–rev5.2 | R✓ | in the rev5.3 archive | rebuilt 2026-12-18 | — |

## TB harness (state at rev4, 2026-12-17 10:27)
| File | Status | SHA-256 | Source | Cannot be verified |
|---|---|---|---|---|
| tb/tb_run.py | R✓ | b3e777cdc8b01d57352fdee39a53394511206e615530c8330b374d0b8f8d36d8 | Write 09:37, Edit 10:18, Python edits 10:18 and 10:27 | that this is what would run; never executed at rev4 |
| tb/otlp_probe.py | R✓ | c3a123b3968848b3348885f7ade0e6d62c03c499220de21ea092ab21b0749a0d | Write 09:36, Edit 10:26, Python edit 10:27 | as above |
| tb/compose.tb.yaml | R✓ | bc096cee215821324e06cc3becc63209fc001022e5ab40a1a6d07506d569229d | Write 09:24, Python edit 09:37 | the images it names exist locally (Docker not started) |
| tb/rev2/{tb_run.py, otlp_probe.py, compose.tb.yaml, PROTOCOL_TB_rev2.md} | R✓ | fea3f5e8…, 253a325f…, bc096cee…, 4ca035c4… (full values in MANIFEST_rev5_4.sha256) | cp snapshot 10:18 | — |
| tb/rev3/{tb_run.py, otlp_probe.py, compose.tb.yaml, PROTOCOL_TB_rev3.md} | R✓ | b59729a2…, 253a325f…, bc096cee…, b6f6837c… | cp snapshot 10:26 | — |
| tb/pilot_v1/{tb_run.py, otlp_probe.py, compose.tb.yaml, probe_vm.py} | R✓ | a1c764d6…, e7f8ca55…, 2b3e3b63…, 785fbc7e… | pilot code (the pilot ran this) | pilot outputs are lost |
| tb/proxy_server.py | R✓ | cb2e9f88247c81986dd56aa455fdc46cfb9560db0d45a456fe443dd1f7733fd8 | validation helper | validation outputs are lost |
| tb/validate_concurrency.py | R✓ | 123ce1e3ce9f598463d7e0189b884088385c718165e18bd753ff16f9fee024ca | validation | outputs are lost |
| tb/validate_concurrency_v2.py | R✓ | 569aca6eedc5540b90bf27688a9ca9b7806a33796903f10e4534b965c453fae1 | validation | outputs are lost |
| tb/r2_jump_verification.py | R? | 6326e676fe68ba9e54489242dbbed31ec0454337e316e979f356f0b7db20eb8e | T1 Write 10:22 | no recorded hash; the output r2_jump_verification.json is lost (L-) |
| config_from_evidence/collector.yaml | O | 70923a94568baf526e87dfab347930354b3f0eeaefcb655ed933bd1c5ffa0667 | committed evidence public-api-sdk-1.46.1/ | — |
| config_from_evidence/prometheus.yml | O | e247dbae3fc1dfc75f892c77435da95f2b756a79a32e0a8fbe01cbdd46ca2956 | committed evidence public-api-sdk-1.46.1/ | — |
| tb_analyze.py (post-run Prometheus check, statistics) | N | — | named in rev2 and tb_run.py:7; never written | — |
| R2 post-run cross-check script | N | — | described in rev3/rev4 §2; never written | — |
| .venv (uv; ~/.local/bin/python3.12; grpcio 1.86.1, opentelemetry-proto 1.46.1; protobuf 7.37.0 resolved) | L- | — | T1 09:25 command and output | no lockfile and no wheel hashes; other transitive versions unknown |

## Analysis scripts and records
| File | Status | SHA-256 | Cannot be verified |
|---|---|---|---|
| offset_sweep.py | R? | c2748365a218a96a6c78b48e609daa5ae579c57213233587a1bc4c47cdb04880 | no recorded hash; used by every audit v5–v8c |
| audit_recheck_v5.py | R? | 6cdefb0e07536e47b7c0075d5ac10fb1cebf7b5d46ee2ea51edf567d175fbeb1 | no recorded hash; its JSON (input to v6) is lost |
| audit_exact_v6.py | R✓ | 0bc6f3316fb81f28c1fd65ae7bf6ea917a00f86f818475a27be832ce05ed4959 | outputs are lost |
| audit_exact_v7.py | R✓ | 8b28470c9876f70e20c28dbb37f4951775a39e04aa918ee314fda4a1ceac548c | outputs are lost |
| audit_points_v8/v8b/v8c.py | R✓ | in the rev5.3 archive | outputs are lost (hashes recorded) |
| REVIEW_A3_historical.md | R✓ | 5d2b862adf7f9850edfea0ada4f27b31f3caec1c88760df42a603a5c3c3edd79 | — |
| src/SOURCE_VERIFICATION.txt (rev3 §4 basis) | R? | c98aa2fec40c15be794e47cff0faffc632169a4361c078bcc6322685bdfc29e8 | no recorded hash; the source and binary it cites cannot be re-checked without Docker or a network |

## Lost and not recoverable
- Outputs of every pilot, validation, audit and R2-simulation run: tb/out/*.jsonl, Docker log captures, r2_jump_verification.json,
  r2_worked_example_pilot01_v3.txt, audit_*.json and .stdout, theta.json.
- Manifests MANIFEST_pilot, rev2, rev3, rev4, rev5, rev5_1, rev5_2 and the audit manifests. The full hashes of the rev4–rev5.2 and audit manifests
  are listed in the rev5.3 archive's UNAVAILABLE.md.
- Their contents survive only where the transcript quoted them.

## Not done in this phase
No script was executed, apart from the replay's string-edit bodies. No audit was re-run, Docker was not started, and the repository was not changed.
