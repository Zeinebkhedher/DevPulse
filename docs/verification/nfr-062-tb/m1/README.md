# M1: offline re-analysis of A1, A2 and B12 (NFR-062 TB rev5.5 review)

**M1 analysis only.**
- rev5.5 (`../PROTOCOL_TB_rev5_5_PROPOSED.md`) is unchanged and remains **PROPOSED / NOT APPROVED**.
- No rev5.6 is created; A3 remains open.
- Nothing here changes Section 4, Section 5, NFR-062, D58, D60, Q35, the M0 folder, the committed evidence or any archive.

Start with [`M1_ANALYSIS_REPORT.md`](M1_ANALYSIS_REPORT.md).

## Contents

| Path | Contents |
|---|---|
| `M1_ANALYSIS_REPORT.md` | Methodology, sources and hashes, A1/A2/B12 results, [FLT-H] vs [DEC], assumptions, limitations, unrecoverable evidence, next steps |
| `PROVENANCE.tsv` | Every published file: SHA-256, provenance class (report §3), source and transformation |
| `SHA256SUMS` | Checksums of every file in this folder except itself (`shasum -a 256 -c SHA256SUMS`) |
| `chain_tokenized/` | Path-neutral copies of the archived audit-chain scripts and the §5 simulation (classes K-R✓, K-R?, K-T) |
| `scripts/` | M1 scripts (class N) and `tokenization.tsv` |
| `results/chain/` | Regenerated v5–v8c outputs (G-H, G-Q, G-0), the replay log and the claims check |
| `results/sim/` | Regenerated §5 simulation outputs (G-Q stdout, G-0 JSON) |
| `results/a1a2/` | A1/A2 summary tables, the full results as `.json.gz`, small JSON results, `JSON_HASHES.tsv`, logs |

## Path transformation
- The archived scripts contain two absolute path prefixes from the 2026-12-17 session: its scratch directory and the local evidence directory. `scripts/tokenize_scripts_pub.py` replaces them with `@SCRATCHPAD@` and `@EVIDENCE@/`, with asserted per-file counts.
- The prefixes are passed as arguments and are not published.
- The source and tokenized SHA-256 of each file are in `scripts/tokenization.tsv`. The two transcript-recovered scripts are tokenized the same way.
- No other byte is changed.
- Logs are published as `*.log.txt`, because the repository `.gitignore` excludes `*.log`. Their content is unchanged.

## Reproduction
Offline and read-only on its inputs. Every command writes only new files and uses the same interpreter as the original runs (Python 3.9.6). In the commands:
- `EV` is `docs/requirements/evidence/nfr-062-ac14-restart`;
- `M1` is this folder;
- `W` is a new, empty working directory.

```sh
# B12: audit chain v5 -> v8c (about 20 min), compared with the recorded hashes; then the 46 claims
python3 -I -B $M1/scripts/replay_chain.py --scripts $M1/chain_tokenized --evidence $EV --work $W/chain
python3 -I -B $M1/scripts/claims_check.py $W/chain
# B12: section 5 simulation
python3 -I -B $M1/scripts/run_r2_jump_sim.py $M1/chain_tokenized/r2_jump_verification.py $W/sim
# A1/A2 (about 5 + 7 min, then seconds)
python3 -I -B $M1/scripts/m1_a1_a2_dec.py --evidence $EV --out $W/a1a2 --v6json $M1/results/chain/audit_exact_v6.json
python3 -I -B $M1/scripts/m1_a1_coverage.py --evidence $EV --dec $M1/scripts/m1_a1_a2_dec.py --out $W/m1_a1_coverage.json
python3 -I -B $M1/scripts/m1_a1_tcheck.py --evidence $EV --dec $M1/scripts/m1_a1_a2_dec.py --a1 $W/a1a2/m1_a1_a2_dec.json --out $W/m1_a1_tcheck.json
python3 -I -B $M1/scripts/m1_a2_detail.py --evidence $EV --dec $M1/scripts/m1_a1_a2_dec.py --out $W/m1_a2_detail.json
python3 -I -B $M1/scripts/m1_vp_anchor.py --evidence $EV --dec $M1/scripts/m1_a1_a2_dec.py --points $M1/results/chain/audit_points_v8b_verdict_points.txt --out $W/verdict_points_anchor.tsv
# Summary tables: verify the published hashes and tables (no evaluator needed)
python3 -I -B $M1/scripts/m1_summarize.py --results $M1/results/a1a2 --check
```

Each regenerated JSON should equal the SHA-256 in `results/a1a2/JSON_HASHES.tsv`. Each regenerated chain output should equal the file in `results/chain/`.

The transcript is not published. `scripts/textract.py` documents how the two transcript-recovered scripts were extracted from it.
