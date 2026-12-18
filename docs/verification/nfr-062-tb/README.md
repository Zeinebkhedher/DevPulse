# NFR-062 timing-boundary test (TB): review baseline

> **Status: PROPOSED, NOT APPROVED.** This folder documents a test protocol under review. The TB test has **not** been run, and
> it can't be run as documented: 15 execution blockers are open (protocol §13). Nothing here changes Section 4 v6, Section 5 v12,
> NFR-062, D58, D60 or the archived evidence. Implementation of DevPulse has not started.

## Purpose

Section 5 v12 records open question **Q35** (§5.15): the conflict in NFR-062 between the strict AC14 verification (D60) and the
fixed 10 s export and health-scrape intervals of FR-003 and FR-117. The TB ("timing-boundary") test is a proposed experiment that
measures, with a host-side probe, how long after a Collector restart request the first OTLP metric is actually accepted. Its
protocol also contains a forensic re-analysis of the archived restart experiments in
[`docs/requirements/evidence/nfr-062-ac14-restart/`](../../requirements/evidence/nfr-062-ac14-restart/) (protocol §7).

The protocol has been through several review rounds (rev2 to rev5.5) and two independent reviews. Revision 5.5 is the current
proposal. Its open blockers (§13), open analysis items (§14) and finding-resolution matrix (§15) state exactly what remains.

## Contents

| Path | What it is | Provenance |
|---|---|---|
| `PROTOCOL_TB_rev5_5_PROPOSED.md` | The proposed protocol, revision 5.5 | Review document; one absolute path removed (see below) |
| `checks/math_checks_rev5_5.py`, `.stdout` | Exact-decimal checks of the rev5.5 corrections on the archived evidence (protocol §7.6) | [D]; script path-adjusted, output byte-identical |
| `checks/r1_logic_check.py`, `.stdout` | Synthetic logic check of the V-W witness assumptions (K1–K6, protocol §7.6 R1) | [D] |
| `recovered/audit_points_v8b_verdict_points.txt` | The 34 float/decimal verdict-changing points (protocol §7.7) | [R✓] |
| `sources/PROTOCOL_TB_rev2.md`, `sources/PROTOCOL_TB_rev3.md` | Earlier protocol revisions, the basis of the procedure in §10 | [R✓] |
| `sources/tb_run.py`, `sources/otlp_probe.py`, `sources/compose.tb.yaml` | The TB harness | [R✓]; **not to be run**; not reviewed as code (blocker B3) |
| `sources/SOURCE_VERIFICATION.txt` | Source-verification notes behind the timestamp semantics (protocol §4, V6) | [R?] |
| `sources/RECOVERY_REGISTER.md` | Per-artifact recovery register written during the rev5.4 review | Review document; two absolute paths removed |
| `PROVENANCE.tsv` | Every file: published hash, source archive and path, source hash, transformation, label | — |
| `SHA256SUMS` | Hashes of every other file in this folder | — |

Provenance labels (protocol §12): **[A]** committed evidence; **[D]** derived calculation; **[R✓]** reconstructed from a session
record, byte-identical to a recorded SHA-256; **[R?]** reconstructed, no recorded hash; **[T]** transcript-only. A reconstruction is
never an original, and a matching hash shows equal bytes, not correctness or approval.

Not included: protocol revisions rev4 to rev5.4, build and validation scripts, diffs and review notes. They depend on private local
review archives, which are preserved unchanged outside this repository. Revision 5.5 carries the change notes of every earlier
revision. Where the protocol refers to the "rev5.5 review folder" (`checks/`, `recovered/`), the same relative paths apply here;
the "rev5.4 review folder"'s `recovery/RECOVERY_REGISTER.md` is `sources/RECOVERY_REGISTER.md` here.

## Transformations for publication

Ten files are byte-identical to their archived sources. Three were changed only to remove absolute local paths:

1. `PROTOCOL_TB_rev5_5_PROPOSED.md`, line 307: the absolute path of the (deleted) temporary directory that held the 2026-12-17
   audit artifacts is replaced by "a temporary scratchpad directory (absolute path withheld in the published copy)". No other change.
   The archived original (SHA-256 `346bc22b…dc2dc`) passed its documentation validator (103/103 checks) before publication.
2. `checks/math_checks_rev5_5.py`: the hard-coded absolute evidence path is replaced by a path derived from the script's location
   in this repository (one import and one assignment line). Its output is byte-identical to the archived
   `math_checks_rev5_5.stdout` (`1e942850…`). Protocol §12 (d) cites the archived original's hash (`51042230…`); the published
   copy's hash is in `PROVENANCE.tsv`.
3. `sources/RECOVERY_REGISTER.md`: the local path of the session transcript and of the deleted temporary directory are withheld.

`PROVENANCE.tsv` lists the source and published SHA-256 of every file.

## Verifying this folder

From this folder:

```sh
shasum -a 256 -c SHA256SUMS                     # every file matches its recorded hash
python3 -I -B checks/math_checks_rev5_5.py | shasum -a 256   # expect 1e94285029780342022c578b774bb5c1236c15683b6a558b9e842535823d4d69
python3 -I -B checks/r1_logic_check.py | shasum -a 256       # expect 0f61783d8b9b1938ad106e1bfae4ade5c1baf1ab90781925d852351e57ce7356
```

Both checks use only the Python 3 standard library, read the archived evidence and write nothing. They don't run Docker or any
experiment.

## What happens next

The open items are tracked in the protocol: blockers B1–B15 (§13) and analysis items A1–A3 (§14). The next planned step is an
offline re-analysis of the archived data (A1, A2 and the reproducibility of the earlier audit chain, B12). It needs no Docker and
no experiment. Any change to a conclusion will be published as a new protocol revision; revision 5.5 is never edited in place.
