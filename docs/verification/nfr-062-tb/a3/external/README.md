# Later evidence for A3: VW analyses and their audits

These files were added after the A3 report was merged. They support §11 of `../A3_EVIDENCE_REPORT.md`. **They do not close A3.**

| Path | Contents |
|---|---|
| `vw-unequal-step-analysis/` | Base and bounded runs with unequal host and VM steps, and its audit (`FINAL_AUDIT.md`, `independent_audit.py`) |
| `public-api-vw-analysis/` | Public-API run without assuming B0 |
| `public-api-vw-audit/` | Audit of the public-API analysis |
| `public_api_evaluator_no_host.py` | Modified copy of the public-API audit script. It skips the one check that needs a private file |

The three folders are unchanged copies. Each has its own `SHA256SUMS`.

## What this does and does not show
- **Reproducible:** the VW calculations, from committed evidence.
- **Not checkable here:** the host clock evidence. The raw logs and the host clock analysis are private. §11 of the report lists the findings that depend on them.
- **Audits:** both are by the same author as the analyses. "Independent" in their names means separate code. There has been no third-party review.
- **Scope:** VW only. Nothing here applies to AC, or to VM-3 in general.

## Rerun
Run these in `sh` or `bash` from the repository root. They need Python 3 (only 3.9.6 was used) and a full clone. `$W` must be a new, empty folder. Each `cmp` prints nothing if the output is identical.

```sh
W=$(mktemp -d); X=docs/verification/nfr-062-tb/a3/external

# 1. Public-API analysis
python3 -I -B $X/public-api-vw-analysis/public_api_vw.py --repo . --out $W/pub.json
cmp $W/pub.json $X/public-api-vw-analysis/public_api_vw.json

# 2. Unequal steps. The script checks the A3 package as it was at 7aa6d30, so it needs that version
git clone -q . $W/old && git -C $W/old checkout -q 7aa6d309023a72f7d5b7864d087eecc2cecdb0d7
python3 -I -B $X/vw-unequal-step-analysis/vw_unequal_steps.py --repo $W/old --out $W/vw.json
cmp $W/vw.json $X/vw-unequal-step-analysis/vw_unequal_steps.json

# 3. Audit of the unequal steps. The script expects fixed folders under ~/Desktop, so HOME points to a temporary copy
mkdir -p $W/h/Desktop/devpulse-a3-host-logs && ln -s "$PWD" $W/h/Desktop/devpulse
cp -R $X/vw-unequal-step-analysis $W/h/Desktop/devpulse-a3-host-logs/
A="$PWD/$X/vw-unequal-step-analysis/independent_audit.py"
(cd $W && HOME=$W/h python3 -B "$A" base && HOME=$W/h python3 -B "$A" bounded)

# 4. Public-API audit, without the private host check
python3 -I -B $X/public_api_evaluator_no_host.py --repo . --logs $X --out $W/audit.json
```

**Expected results**
- Steps 1 and 2: identical files.
- Step 3: every line that compares with the published JSON reports a match.
- Step 4: 91 checks, 81 passed and 10 failed. The 10 failures are the known differences N1–N4 and S1–S6 in §5 of `PUBLIC_API_VW_AUDIT.md`. The original has 92 checks and 82 passes. `audit.json` differs from `independent_results.json` only in `host_net_change_ms`, the missing host check and the check totals.

The original audit script, `independent_public_api_evaluator.py`, stops here because it needs the private file.

## Outdated or corrected statements
The copied files are kept as written.

| File | Statement | Correction |
|---|---|---|
| `PUBLIC_API_VW_ANALYSIS.md` §9 | It "has had no separate review" | A same-author audit followed. There is still no third-party review |
| `PUBLIC_API_VW_ANALYSIS.md` §5 | Upper limit of 122.5 ms for scenario P6, restarts 9–12 | 127 ms. No result changes |
| `PUBLIC_API_VW_ANALYSIS.md` §5–§8 | Six statements that are too broad, incomplete or inexact | S1–S6 in §5.2 of `PUBLIC_API_VW_AUDIT.md` |
| `PUBLIC_API_VW_ANALYSIS.md` §8, `PUBLIC_API_VW_AUDIT.md` §7 | Edits proposed for an unpublished working document | Replaced by §11 of the report |
| `FINAL_AUDIT.md` | Quotes `VW_UNEQUAL_STEP_ANALYSIS.md` before its wording was corrected | Use its check results, not its quotations |

## Private host readings
Four host clock readings are not published as data. Some figures derived from them are still visible, in the report and in these files: the net changes of −110.4 and −2.2 ms (−2.232 ms in the audit output), two of the four clock times, and the approximate times of the other two.
