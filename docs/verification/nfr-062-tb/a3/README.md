# A3 offline analysis: clock-stamp shifts and H-C / H-X

Analysis of rev5.5 §14 item A3 on the committed evidence. **A3 remains open; rev5.5 remains PROPOSED / NOT APPROVED.**
Start with [`A3_EVIDENCE_REPORT.md`](A3_EVIDENCE_REPORT.md).

| Path | Contents |
|---|---|
| `A3_EVIDENCE_REPORT.md` | Findings, reconciliation, impact, limits, missing criteria, recommendation, corrections (§10) |
| `scripts/a3_clock_events.py` | Step 1: detects and locates the stamp shifts; service-log check; reconciliation |
| `scripts/a3_impact.py` | Step 2 (corrected): effect of the shifts on VW, VM-3 and AC results; tolerance; random tests |
| `scripts/a3_compare.py` | Step 3: original against corrected results, entry by entry |
| `scripts/a3_validate.py` | Step 4: validates this package, its inputs, M1 and the frozen requirements |
| `results/a3_impact.json` | Full **corrected** impact output, generated once |
| `results/a3_clock_events.json` | Full event output. **Unchanged** from the first version; not a corrected result |
| `results/*.log.txt` | Each script's stdout, followed by an `exit N` line |
| `superseded/` | The **original** impact script, JSON and log, unchanged. Kept only for the comparison; do not cite its numbers |
| `SHA256SUMS` | Checksums of every file here except itself (`shasum -a 256 -c SHA256SUMS`) |

## Reproduction
These commands are intended to regenerate the files in `results/`. **The corrected impact result was generated exactly once and has not been independently reproduced**, so they are not yet confirmed for it.
They run offline with the Python 3.9 standard library (only 3.9.6 was used) and do not change their inputs. `--out` must be a new file. Run from the repository root:

```sh
EV=docs/requirements/evidence/nfr-062-ac14-restart; M1=docs/verification/nfr-062-tb/m1; A3=docs/verification/nfr-062-tb/a3; W=<new empty folder>
python3 -I -B $A3/scripts/a3_clock_events.py --evidence $EV --out $W/a3_clock_events.json                                          # seconds
python3 -I -B $A3/scripts/a3_impact.py --evidence $EV --m1 $M1 --events $W/a3_clock_events.json --out $W/a3_impact.json             # about 1 minute, 8 processes
python3 -I -B $A3/scripts/a3_compare.py --old $A3/superseded/a3_impact.json --new $W/a3_impact.json                                # seconds
python3 -I -B $A3/scripts/a3_validate.py                                                                                          # under 1 minute; exit 0 = all checks pass
```

## Input verification
`a3_clock_events.py` and `a3_impact.py` verify their inputs before calculating and stop with `INPUT HASH MISMATCH` (exit 1) otherwise:
- the evidence `MANIFEST.tsv`, against the SHA-256 recorded in rev5.5, and every evidence file used, against `MANIFEST.tsv`;
- M1's `SHA256SUMS`, against a pinned SHA-256, and the three M1 files used, against it;
- the event list from step 1, against a pinned SHA-256.

`a3_impact.py` executes the archived rules through M1's `Run` class, unchanged. It writes nothing if its own evaluator disagrees with them, or with M1's published value sets (VW, VM-3, AC) or witness sets.
`a3_validate.py` does not repeat the impact calculation; it checks the published output's hashes, its agreement with its log, and its stated results.
The published validation log predates a later wording-only edit of the report and this README. The validator was not rerun after that edit; `SHA256SUMS` was regenerated and checked separately.
