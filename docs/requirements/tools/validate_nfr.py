#!/usr/bin/env python3
"""Validator for DevPulse Section 5 (non-functional requirements).

Usage (from the repository root):
    python3 -I docs/requirements/tools/validate_nfr.py
    python3 -I docs/requirements/tools/validate_nfr.py <05-non-functional-requirements.md> <04-functional-requirements.md>

With no arguments, the two files are taken from docs/requirements/ (the parent of this tools/ folder).

Runs self-tests first (each injects a known fault that its check must detect),
then the checks on the real files. Exit code 0 only if every self-test and every check passes.

Known limits (not machine-checkable from the files):
- Decisions D1-D21 and personas P1-P5 come from Sections 1-3, which exist only as
  validated conversation text. Their IDs are range-checked, not their meaning.
- Optional tests or features described WITHOUT an ID are detected only through the
  phrases in OPTIONAL_PHRASES. New wording needs a new phrase.
- A qualifier is recognized only in the patterns of qualifiers(); it must name the
  same ID, in the same sentence or list item.
- Whether a fit criterion is truly measurable is a review judgment, not a check.

Open questions (validator v2): §5.15 "### Open" holds either "None." or one table
(OPEN_TABLE_HEADER) with one row per open question: | **Qn** | question? | affected IDs | **Open.** ... |.
Check 12 verifies the rows, their IDs and references, and their consistency with the NFR texts,
the decision table and the status line, and enforces the approval gate (GATE_TEXT, ROW_GATE):
while a question is open, the status line must say DRAFT and "not approved".
Wording-based rules (OPEN_MARKER, PENDING_WORDS, MET_CLAIM) recognize the phrasings listed in
their patterns, case-insensitively; other phrasings are not recognized. A review must still read
the text. The checker can't judge whether a question is worded correctly.
"""
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

CATEGORIES = ["Performance", "Reliability", "Security", "Privacy", "Maintainability",
              "Testability", "Observability", "Usability", "Portability", "AI quality",
              "Data", "Compliance"]
SUMMARY_LABEL = {"Performance": "Performance and capacity"}

# Approved priorities. Any change must be deliberate: update these sets together with the document.
SHOULD = {4, 5, 6, 7, 12, 25, 27, 33, 34, 35, 39, 40, 43, 44, 46, 47, 49, 50, 53, 55, 56, 58, 60, 62}
COULD = {57}
MUST = set(range(1, 63)) - SHOULD - COULD

# Frozen Section 4 v6 baseline (recorded in §5.0.6), over the file's RAW BYTES.
SECTION4_SHA256 = "bb3ee522ce1d7e4cedf881a9ebae0bd0ae832c00bc2fe758afda45bc601f4c59"

FIRST_SECTION5_DECISION = 35
NEW_TCS = {"TC-13", "TC-14"}
NEW_CFGS = {"CFG-27"}
PERSONAS = {"P1", "P2", "P3", "P4", "P5"}  # Section 2 (validated in conversation; no file)

# Open questions (§5.15). Q32-Q34 were withdrawn in v8 and must never be reused.
WITHDRAWN_QUESTIONS = {"Q32", "Q33", "Q34"}
OPEN_TABLE_HEADER = "| Q | Question | Affects | Status |"
OPEN_TABLE_SEP = "|---|---|---|---|"
OPEN_ROW = re.compile(r"^\| \*\*(Q\d+)\*\* \|([^|]*)\|([^|]*)\|([^|]*)\|\s*$")
AFFECT_TOKEN = re.compile(r"^(NFR-\d{3}|FR-\d{3}(?: AC\d+)?|D\d+|TC-\d{2})$")
# Approval gate: exact texts that Section 5 and this validator share.
GATE_TEXT = ("**Approval gate.** Section 5 can't be approved while any question in this table is open. "
             "Passing the validators doesn't constitute approval: approval is an explicit review decision, "
             "recorded in the status line.")
ROW_GATE = "{q} must be resolved before Section 5 can be approved."
# An item marked open or unresolved, e.g. "(open)", "(Open, Q35 ...)", "(unresolved)", "remains open".
# "(open incident ...)" and "stay open" are other meanings and don't match.
OPEN_MARKER = re.compile(r"\((?:still\s+)?(?:open|unresolved)(?=[),:;]|\s+(?:conflict|issue|question|item|point)\b)"
                         r"|\b(?:remains|is still|still)\s+(?:open|unresolved)\b", re.I)
# A decision whose own status is not final (checked in the bold lead of its row).
PENDING_WORDS = re.compile(r"\b(?:proposed|not satisfied|pending|tentative|provisional)\b", re.I)
# An NFR text stating a decision's status, e.g. "(D58): PROPOSED, NOT SATISFIED", "D58 stays PROPOSED".
DECISION_STATUS = re.compile(r"\bD(\d+)\b[^\n.]{0,40}?\b(?:PROPOSED|NOT SATISFIED)\b")
# A claim that something is met; up to 3 words between ("is fully met", "has now been fully satisfied").
# Not a claim if "not", "never", "no", "without" or "n't" precedes it in the same clause (split at , ; : . ! ?).
MET_CLAIM = re.compile(r"\b(?:is|are|was|were|has|have|had)\b(?:\s+(?!not\b|never\b)[A-Za-z]+){0,3}?\s+"
                       r"(?:met|satisfied|fulfilled|passed|demonstrated)\b", re.I)
NEGATION = re.compile(r"\b(?:not|never|no|without)\b|n't\b", re.I)
# Question references must be written Qn: no space or hyphen, no leading zero, no suffix, upper case.
MALFORMED_Q = re.compile(r"\bQ[ -]\d+\b|\bQ0\d+\b|\bq\d+\b|\bQ\d+[A-Za-z]\b")


# Wording that designates an optional test or feature without naming its ID -> the optional ID.
OPTIONAL_PHRASES = {
    "nightly end-to-end": "NFR-039",
    "end-to-end job": "NFR-039",
    "end-to-end ui test": "NFR-039",
    "ai evaluation run": "NFR-056",
    "evaluation script": "NFR-056",
    "platform health dashboard": "NFR-044",
    "self-metric": "NFR-043",
    "delivery log": "FR-098",
    "webhook retr": "FR-098",
    "demo profile": "NFR-062",
    "incident note": "FR-058",
    "audit entr": "FR-030",
    "audit log": "FR-030",
    "login rate limit": "FR-029",
}

# Decision rows (D35-D60), including proposed decisions, and NFR-041 (exact v4 wording) are pinned by SHA-256
# in the pin table near the end of this file.

# NFR-061: texts that encode D34, D45, D48 and D52 and must stay verbatim.
NFR061_REQUIRED = [
    "| `Observed` | `observation = observed`: telemetry was received for the step, **including an observed zero** (FR-038 AC8). |",
    "| `No data received (pipeline healthy)` | `observation = silent_zero`: collection `healthy`, no samples from the service, and at least one non-missing baseline point (the frozen D34 conditions). |",
    "| `Missing (<reason>)` | The throughput input is `missing`, shown with its reason: `no_data`, `telemetry_unavailable` or `telemetry_degraded`. |",
    "each service whose `throughput` signal is enabled (FR-042) shows an indicator derived **only** from its `throughput` input for the step evaluated by the most recent completed detection cycle (FR-038, §4.5.0). It is never derived from the other signals.",
    "The FR-105 statuses and their order of precedence are unchanged.",
    "a single silent service while the pipeline is `healthy` still produces a `silent_zero` (*x* = 0), and may raise an anomaly and an incident, including SEV1 through SEV1-B (FR-052).",
]

# Control elements that must appear exactly once in Section 5.
SINGLETONS = {
    "status line": r"^> \*\*Status:\*\*",
    "scope line": r"^> \*\*Scope:\*\*",
    "version-history label": r"^\*\*Version history\*\*",
    "version-history table header": r"^\| Version \| Changes \|",
    "decision table header": r"^\| # \| Decision \| Source \|",
    "resolved-questions heading": r"^### Resolved",
    "open-questions heading": r"^### Open",
    "summary heading": r"^## 5\.16 ",
    "constraints table header": r"^\| ID \| Constraint \| Pri \| Decisions \| Verification \|",
}

HDR = re.compile(r"^#### (NFR-(\d{3})) — (.+)$", re.M)
META = re.compile(r"^`(Must|Should|Could)` · \*\*([A-Za-z ]+)\*\* · Related: (.+)$")
PRIORITY_LINE = re.compile(r"^`(Must|Should|Could)` · ", re.M)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def blocks(text):
    """Return list of (id, num, title, body) for each NFR block."""
    heads = list(HDR.finditer(text))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        nxt = re.search(r"^(## |---$)", text[m.end():end], re.M)
        if nxt:
            end = m.end() + nxt.start()
        out.append((m.group(1), int(m.group(2)), m.group(3), text[m.start():end]))
    return out


def fr_priorities(s4):
    return {m.group(1): m.group(2) for m in
            re.finditer(r"^#### (FR-\d{3}) — .*\n`(Must|Should|Could)`", s4, re.M)}


def tc_rows(s5):
    rows = {}
    for line in s5.splitlines():
        m = re.match(r"^\| (TC-\d{2}) \|(.*)\|\s*$", line)
        if m:
            rows[m.group(1)] = [c.strip() for c in m.group(2).split("|")]
    return rows


def decision_lines(s5):
    return {int(m.group(1)): m.group(0) for m in re.finditer(r"^\| \*{0,2}D(\d+)\*{0,2} \|.*$", s5, re.M)}


def qualifiers(item):
    """Patterns that explicitly qualify the optional item `item` (an ID)."""
    x = r"(?<![A-Za-z])" + re.escape(item) + r"(?!\d)"  # FR-058 must not match inside NFR-058
    return [
        rf"\bif {x} is (not )?implemented",
        rf"{x}[^.;\n]{{0,40}}?,? if (it is |they are )?implemented",
        rf"{x}\s*\((Should|Could)\)",
        rf"\({x}, (Should|Could)\)",
        rf"\bif [^.;\n]{{0,60}}{x}[^.;\n]{{0,30}} (is|are) (not )?implemented",
    ]


def is_qualified(unit, item):
    return any(re.search(p, unit, re.I) for p in qualifiers(item))


def optional_refs(unit, nfr_meta, frp, self_id=None):
    """Optional items a sentence/list item relies on without a qualifier naming that same item."""
    plain = unit.replace("*", "").replace("`", "")
    out = []
    for ref in re.findall(r"NFR-\d{3}", plain):
        if ref != self_id and nfr_meta.get(ref, ("Must",))[0] != "Must" and not is_qualified(plain, ref):
            out.append((ref, nfr_meta[ref][0]))
    for ref in re.findall(r"(?<!N)FR-\d{3}", plain):
        if frp.get(ref, "Must") != "Must" and not is_qualified(plain, ref):
            out.append((ref, frp[ref]))
    low = plain.lower()
    for phrase, item in OPTIONAL_PHRASES.items():
        if phrase in low and item != self_id and not is_qualified(plain, item):
            out.append((f'"{phrase}"', f"{item}, optional"))
    return out


def fr_acceptance_criteria(s4):
    """FR id -> set of acceptance-criterion numbers (numbered list after '**Acceptance criteria')."""
    out = {}
    for m in re.finditer(r"^#### (FR-\d{3}) — ", s4, re.M):
        nxt = re.search(r"^(#### |## |---$)", s4[m.end():], re.M)
        body = s4[m.end(): m.end() + nxt.start()] if nxt else s4[m.end():]
        k = body.find("**Acceptance criteria")
        out[m.group(1)] = {int(x) for x in re.findall(r"^(\d+)\. ", body[k:], re.M)} if k >= 0 else set()
    return out


def open_section(s5):
    """Text between the '### Open' heading and the next '---' line or '## ' heading."""
    m = re.search(r"^### Open[ \t]*\n", s5, re.M)
    if not m:
        return None
    nxt = re.search(r"^(---$|## )", s5[m.end():], re.M)
    return s5[m.end(): m.end() + nxt.start()] if nxt else s5[m.end():]


def parse_open(s5):
    """Return (mode, rows, problems). mode: 'none', 'table' or 'malformed'; rows: [(q, question, affects, status)]."""
    body = open_section(s5)
    if body is None:
        return "malformed", [], ["'### Open' section missing"]
    lines = [ln for ln in body.strip("\n").splitlines()]
    table = [ln for ln in lines if ln.startswith("|")]
    first = next((ln for ln in lines if ln.strip()), "")
    if first.strip() == "None.":
        return ("none", [], []) if not table else ("malformed", [], ["'None.' and an open-question table both present"])
    problems, rows = [], []
    if not table:
        return "malformed", [], ["'### Open' is neither 'None.' nor an open-question table"]
    if first != OPEN_TABLE_HEADER:
        problems.append(f"open-question table must start with the header {OPEN_TABLE_HEADER!r}")
    i = lines.index(table[0])
    block = []
    for ln in lines[i:]:  # the table is one contiguous block; notes may follow it, not precede or split it
        if not ln.startswith("|"):
            break
        block.append(ln)
    if len(block) != len(table):
        problems.append("open-question table is split, or table lines appear outside it")
    if len(block) < 2 or block[1] != OPEN_TABLE_SEP:
        problems.append(f"open-question table separator must be {OPEN_TABLE_SEP!r}")
    for ln in block[2:]:
        m = OPEN_ROW.match(ln)
        if not m:
            problems.append(f"malformed open-question row (bold **Qn** and 4 cells required): {ln[:60]}")
            continue
        rows.append((m.group(1), m.group(2).strip(), m.group(3).strip(), m.group(4).strip()))
    if not rows:
        problems.append("open-question table has no rows")
    return "table", rows, problems


def met_claims(text):
    """Clauses that claim something is met, without a preceding negation in the same clause."""
    out = []
    plain = text.replace("*", "").replace("`", "")
    for sent in re.split(r"(?<=[.;:!?,])\s+|\n", plain):  # clause level: "X is not met, so Y is met" flags Y
        for m in MET_CLAIM.finditer(sent):
            if not NEGATION.search(sent[:m.start()]):
                out.append(sent.strip())
    return out


def version_history(s5):
    m = re.search(r"^\*\*Version history\*\*", s5, re.M)
    if not m:
        return ""
    end = re.search(r"^---$", s5[m.end():], re.M)
    return s5[m.start(): m.end() + end.start()] if end else s5[m.start():]


def check(s5, s4, s4_bytes=None):
    """Return dict check_name -> list of failure messages (empty list = pass)."""
    if s4_bytes is None:
        s4_bytes = s4.encode("utf-8")
    r = {}
    bl = blocks(s5)
    meta = {}
    frp = fr_priorities(s4)
    ids = {b[0] for b in bl}

    # 1. metadata
    f = []
    for nid, n, _, body in bl:
        lines = body.splitlines()
        m = META.match(lines[1]) if len(lines) > 1 else None
        if not m:
            f.append(f"{nid}: missing or malformed metadata line")
            continue
        if m.group(2) not in CATEGORIES:
            f.append(f"{nid}: unknown category {m.group(2)!r}")
        meta[nid] = (m.group(1), m.group(2), n)
    r["metadata parsed for every NFR"] = f

    # 2. unique, contiguous IDs
    nums = [b[1] for b in bl]
    f = []
    dup = [k for k, v in Counter(nums).items() if v > 1]
    if dup:
        f.append(f"duplicate IDs: {dup}")
    if sorted(set(nums)) != list(range(1, max(nums, default=0) + 1)):
        f.append("IDs are not contiguous from NFR-001")
    if len(re.findall(r"^#### NFR-", s5, re.M)) != len(bl):
        f.append("some NFR headers were not parsed")
    r["unique, contiguous IDs"] = f

    # 3. fields exactly once per NFR
    f = []
    for nid, _, _, body in bl:
        n = len(PRIORITY_LINE.findall(body))
        if n != 1:
            f.append(f"{nid}: {n} priority lines")
        for field in ("Requirement", "Fit criterion", "Verification"):
            n = len(re.findall(rf"^\*\*{field}[ :*]", body, re.M))
            if n != 1:
                f.append(f"{nid}: {field} appears {n} times")
    r["priority / Requirement / Fit criterion / Verification exactly once per NFR"] = f

    # 4. expected priorities
    f = []
    for nid, (pri, _, n) in meta.items():
        exp = "Should" if n in SHOULD else "Could" if n in COULD else "Must"
        if pri != exp:
            f.append(f"{nid}: priority {pri}, approved {exp}")
    if set(nums) != MUST | SHOULD | COULD:
        f.append("NFR set differs from the approved priority sets")
    r["priorities match approved decisions"] = f

    # 5. summary table
    f = []
    cnt = {c: Counter() for c in CATEGORIES}
    for pri, cat, _ in meta.values():
        cnt[cat][pri] += 1
    tot = Counter()
    for c in CATEGORIES:
        v = cnt[c]
        tot.update(v)
        row = f"| {SUMMARY_LABEL.get(c, c)} | {v['Must']} | {v['Should']} | {v['Could']} | {sum(v.values())} |"
        if row not in s5:
            f.append(f"summary row mismatch for {c}: expected {row}")
    trow = f"| **Total** | **{tot['Must']}** | **{tot['Should']}** | **{tot['Could']}** | **{sum(tot.values())}** |"
    if trow not in s5:
        f.append(f"summary total mismatch: expected {trow}")
    r["summary table matches headers"] = f

    # 6. decision table
    f = []
    dlines = decision_lines(s5)
    dcount = Counter(int(x) for x in re.findall(r"^\| \*{0,2}D(\d+)\*{0,2} \|", s5, re.M))
    if not dlines:
        f.append("decision table missing")
    else:
        dups = sorted(k for k, c in dcount.items() if c > 1)
        if dups:
            f.append(f"duplicate decision rows: {dups}")
        if sorted(dlines) != list(range(FIRST_SECTION5_DECISION, max(dlines) + 1)):
            f.append(f"decision rows not contiguous from D{FIRST_SECTION5_DECISION}: {sorted(dlines)}")
        refs = {int(x) for x in re.findall(r"\bD(\d+)\b", s5)}
        bad = sorted(d for d in refs if d > max(dlines) or d < 1)
        if bad:
            f.append(f"references to undefined decisions: {bad}")
    d35 = dlines.get(35, "")
    if not all(k in d35 for k in ("push", "scraped", "ADR", "H1–H4")):
        f.append("D35 row missing or lost its push/scrape distinction")
    r["decision table D35.. contiguous, references defined"] = f

    # 7. FR/NFR/TC/CFG references
    f = []
    tc4 = set(re.findall(r"\| (TC-\d{2}) \|", s4))
    cfg4 = set(re.findall(r"\| (CFG-\d{2}) \|", s4))
    for kind, found, known in (
        ("FR", re.findall(r"(?<!N)FR-\d{3}", s5), set(frp)),
        ("NFR", re.findall(r"NFR-\d{3}", s5), ids),
        ("TC", re.findall(r"TC-\d{2}", s5), tc4 | NEW_TCS),
        ("CFG", re.findall(r"CFG-\d{2}", s5), cfg4 | NEW_CFGS),
    ):
        bad = sorted(set(found) - known)
        if bad:
            f.append(f"unknown {kind} references: {bad}")
    for tc in NEW_TCS:
        if tc not in tc_rows(s5):
            f.append(f"{tc} not defined in the constraints table")
    for cfg in NEW_CFGS:
        if not re.search(rf"^\| {cfg} \|", s5, re.M):
            f.append(f"{cfg} not defined in §5.0.5")
    r["FR/NFR/TC/CFG references exist"] = f

    # 8. DOC / section / module / persona references
    f = []
    docs4 = set(re.findall(r"^\| (DOC-\d{2}) \|", s4, re.M))
    bad = sorted(set(re.findall(r"DOC-\d{2}", s5)) - docs4)
    if bad:
        f.append(f"unknown DOC references: {bad}")
    heads4 = set(re.findall(r"^#+ (4\.[\d.]*\d) ", s4, re.M))
    heads5 = set(re.findall(r"^#+ (5\.[\d.]*\d) ", s5, re.M))
    for sec in sorted(set(re.findall(r"§(\d+\.[\d.]*\d)", s5))):
        if sec not in heads4 | heads5:
            f.append(f"unknown section reference §{sec}")
    mods4 = {int(x) for x in re.findall(r"^## 4\.\d+ M(\d+) — ", s4, re.M)}
    for mref in sorted(set(re.findall(r"\bM(\d+)\b", s5))):
        if int(mref) not in mods4:
            f.append(f"unknown module reference M{mref}")
    for p in sorted(set(re.findall(r"\bP\d+\b", s5)) - PERSONAS):
        f.append(f"unknown persona reference {p}")
    r["DOC / section / module / persona references exist"] = f

    # 9. Must NFRs: optional items only with a qualifier naming that same item
    f = []
    for nid, _, _, body in bl:
        if meta.get(nid, ("",))[0] != "Must":
            continue
        for line in body.splitlines()[2:]:  # header and metadata skipped: Related = relation only
            for ref, why in optional_refs(line, meta, frp, nid):
                f.append(f"{nid} relies on {ref} ({why}) without a qualifier naming it: {line.strip()[:80]}")
    r["no Must NFR relies on optional items without a same-item qualifier"] = f

    # 10. TC-13 / TC-14 rows: complete, Must, valid and Must-level
    f = []
    rows = tc_rows(s5)
    for tc in sorted(NEW_TCS):
        cols = rows.get(tc)
        if not cols or len(cols) != 4:
            f.append(f"{tc}: row missing or malformed")
            continue
        constraint, pri, _, verif = cols
        if pri != "Must":
            f.append(f"{tc}: priority {pri!r}, expected Must")
        if not verif:
            f.append(f"{tc}: empty verification")
        for col_name, col in (("constraint", constraint), ("verification", verif)):  # checked separately:
            for ref, why in optional_refs(col, meta, frp):                          # a qualifier in one column
                f.append(f"{tc}: {col_name} relies on {ref} ({why}) without a qualifier naming it")  # never covers the other
        for ref in re.findall(r"NFR-\d{3}|(?<!N)FR-\d{3}", verif):
            if ref not in ids and ref not in frp:
                f.append(f"{tc}: verification references unknown {ref}")
    r["TC-13 / TC-14 verification valid and Must-level"] = f

    # 11. decision table <-> resolved questions
    f = []
    by_source = {}
    for d, line in dlines.items():
        m = re.search(r"\|\s*(Q\d+)\s*\|\s*$", line)
        if m:
            by_source[m.group(1)] = d
    resolved = {m.group(1): int(m.group(2)) for m in re.finditer(r"^\| (Q\d+) \| D(\d+) ", s5, re.M)}
    for q, d in sorted(resolved.items()):
        if by_source.get(q) != d:
            f.append(f"{q}: resolved by D{d}, but the decision table gives {q} as source of "
                     f"{'D' + str(by_source[q]) if q in by_source else 'no decision'}")
    for q, d in sorted(by_source.items()):
        if q not in resolved:
            f.append(f"D{d} has source {q}, which is missing from the resolved-questions table")
    r["decision table consistent with resolved questions"] = f

    # 12. open questions: "None." or a well-formed table, consistent with NFRs, decisions and status
    f = []
    if "⚠️ Q" in s5:
        f.append("open-question marker present")
    if "(proposed)" in s5:
        f.append("'(proposed)' wording present")
    mode, orows, probs = parse_open(s5)
    f.extend(probs)
    resolved_q = set(re.findall(r"^\| (Q\d+) \| D\d+ ", s5, re.M))
    open_q = [q for q, _, _, _ in orows]
    open_set = set(open_q)
    for q in sorted(k for k, c in Counter(open_q).items() if c > 1):
        f.append(f"duplicate open question {q}")
    tc4_12 = set(re.findall(r"\| (TC-\d{2}) \|", s4)) | NEW_TCS
    acs = fr_acceptance_criteria(s4)
    affects = {}
    for q, question, aff, status in orows:
        if q in resolved_q:
            f.append(f"{q} is open, but {q} is also in the resolved table")
        if q in WITHDRAWN_QUESTIONS:
            f.append(f"{q} is a withdrawn question ID and can't be reused")
        if "?" not in question:
            f.append(f"{q}: question cell must state the question (no '?')")
        if not status.startswith("**Open.**"):
            f.append(f"{q}: status must start with **Open.**")
        if ROW_GATE.format(q=q) not in status:
            f.append(f"{q}: status must state '{ROW_GATE.format(q=q)}'")
        toks = [t.strip() for t in aff.split(",") if t.strip()]
        affects[q] = set()
        if not any(t.startswith("NFR-") for t in toks):
            f.append(f"{q} affects no NFR")
        for t in toks:
            if not AFFECT_TOKEN.match(t):
                f.append(f"{q}: malformed reference {t!r} in Affects")
                continue
            ok = (t in ids if t.startswith("NFR-") else
                  int(t[1:]) in dlines if t.startswith("D") else
                  t in tc4_12 if t.startswith("TC-") else
                  t.split()[0] in frp and (" AC" not in t or int(t.split(" AC")[1]) in acs.get(t.split()[0], set())))
            if not ok:
                f.append(f"{q}: unknown reference {t} in Affects")
            affects[q].add(t)
    # approval gate: Section 5 wording and status line
    if open_set:
        n = (open_section(s5) or "").count(GATE_TEXT)
        if n != 1:
            f.append(f"approval gate text must appear exactly once in §5.15 Open while questions are open ({n} found)")
        st = re.search(r"^> \*\*Status:\*\*(.*)$", s5, re.M)
        if not st or "DRAFT" not in st.group(1) or "not approved" not in st.group(1):
            f.append("status line must say DRAFT and 'not approved' while questions are open")
    # question references: well-formed everywhere; outside the version history, known
    for m in MALFORMED_Q.finditer(s5):
        f.append(f"malformed question reference {m.group(0)!r}")
    rest = s5.replace(version_history(s5), "")
    for _, _, _, body in bl:
        rest = rest.replace(body, "")
    for q in sorted(set(re.findall(r"\bQ\d+\b", rest)) - resolved_q - open_set - WITHDRAWN_QUESTIONS):
        f.append(f"{q} is cited but is neither open, resolved nor withdrawn")
    # NFR texts <-> §5.15
    listed = set().union(*affects.values()) if affects else set()
    pending = set()
    for nid, _, _, body in bl:
        cited = set(re.findall(r"\bQ\d+\b", body))
        for q in sorted(cited):
            if q not in open_set and q not in resolved_q:
                f.append(f"{nid} cites {q}, which is neither open nor resolved in §5.15")
            elif q in open_set and nid not in affects.get(q, set()):
                f.append(f"{nid} cites open {q} but isn't listed in its Affects")
        for line in body.splitlines():
            if OPEN_MARKER.search(line) and not (set(re.findall(r"\bQ\d+\b", line)) & open_set):
                f.append(f"{nid}: marked open but cites no open question in §5.15: {line.strip()[:60]}")
        pending |= {int(x) for x in DECISION_STATUS.findall(body)}
        affected_by = sorted(q for q in open_set if nid in affects.get(q, set()))
        for q in affected_by:
            if q not in cited:
                f.append(f"{q} affects {nid}, which doesn't cite {q}")
        claims = met_claims(body) if affected_by else []
        if claims:
            f.append(f"{nid} is affected by open {', '.join(affected_by)} but states it is met: {claims[0][:60]}")
    # decision table and TC rows <-> §5.15
    for d, line in sorted(dlines.items()):
        lead = re.match(r"^\| \*{0,2}D\d+\*{0,2} \| \*\*(.+?)\*\*", line)
        if "PROPOSED" in line or (lead and PENDING_WORDS.search(lead.group(1))):
            pending.add(d)
        for q in sorted(set(re.findall(r"\bQ\d+\b", line)) & (open_set | WITHDRAWN_QUESTIONS)):
            f.append(f"D{d} cites {q}, which is not a resolved question")
        if OPEN_MARKER.search(line) and not (set(re.findall(r"\bQ\d+\b", line)) & open_set):
            f.append(f"D{d}: marked open but cites no open question in §5.15")
    for tc, cols in sorted(tc_rows(s5).items()):
        if OPEN_MARKER.search(" ".join(cols)):
            f.append(f"{tc}: marked open; open items belong in NFR texts and §5.15")
    for d in sorted(pending):
        if f"D{d}" not in listed:
            f.append(f"D{d} is PROPOSED but no open question lists it")
    r["open questions documented and consistent with NFRs, decisions and status"] = f

    # 13. frozen Section 4 baseline, over raw bytes
    f = []
    actual = hashlib.sha256(s4_bytes).hexdigest()
    if actual != SECTION4_SHA256:
        f.append(f"Section 4 changed: raw-byte SHA-256 {actual} != baseline {SECTION4_SHA256}")
    if SECTION4_SHA256 not in s5:
        f.append("§5.0.6 doesn't record the baseline SHA-256 used by this validator")
    r["Section 4 raw bytes match the frozen baseline SHA-256"] = f

    # 14. control elements exactly once
    f = []
    for name, pat in SINGLETONS.items():
        n = len(re.findall(pat, s5, re.M))
        if n != 1:
            f.append(f"{name}: {n} occurrences")
    r["status, scope, version history and other control elements exactly once"] = f

    # 15. TC / CFG / resolved-question rows exactly once
    f = []
    for tc in sorted(NEW_TCS):
        n = len(re.findall(rf"^\| {tc} \|", s5, re.M))
        if n != 1:
            f.append(f"{tc} row: {n} occurrences")
    for cfg in sorted(NEW_CFGS):
        cfg_rows = [ln for ln in s5.splitlines() if ln.startswith(f"| {cfg} |")]
        defs = [ln for ln in cfg_rows if re.match(rf"^\| {cfg} \|[^|]+\|[^|]+\|[^|]+\|[^|]+\|[^|]+\|\s*$", ln)]
        sems = [ln for ln in cfg_rows if re.match(rf"^\| {cfg} \|[^|]+\|[^|]+\|[^|]+\|\s*$", ln)]
        if len(defs) != 1:
            f.append(f"{cfg} definition row: {len(defs)} occurrences")
        if len(sems) != 1:
            f.append(f"{cfg} semantics row: {len(sems)} occurrences")
        if len(cfg_rows) != len(defs) + len(sems):
            f.append(f"{cfg}: {len(cfg_rows) - len(defs) - len(sems)} malformed row(s)")
    qc = Counter(re.findall(r"^\| (Q\d+) \| D\d+ ", s5, re.M))
    dupq = sorted(q for q, c in qc.items() if c > 1)
    if dupq:
        f.append(f"duplicate resolved-question rows: {dupq}")
    r["TC-13/TC-14, CFG-27 and resolved-question rows exactly once"] = f

    # 16. pinned approved texts
    f = []
    for d, h in sorted(PINNED_DECISIONS.items()):
        line = dlines.get(d)
        if line is None:
            f.append(f"D{d}: pinned decision row missing")
        elif sha(line) != h:
            f.append(f"D{d}: approved decision text changed")
    unpinned = sorted(set(dlines) - set(PINNED_DECISIONS))
    if unpinned:
        f.append(f"decision rows without a pin: {['D%d' % d for d in unpinned]}")
    b41 = next((b for b in bl if b[0] == "NFR-041"), None)
    if b41 is None or sha(b41[3].rstrip()) != NFR041_SHA256:
        f.append("NFR-041 differs from its approved v4 wording")
    b61 = next((b for b in bl if b[0] == "NFR-061"), None)
    for text in NFR061_REQUIRED:
        if b61 is None or text not in b61[3]:
            f.append(f"NFR-061 pinned text missing or changed: {text[:70]}")
    r["decision rows (including proposed), NFR-041 and NFR-061 key texts unchanged"] = f
    return r


def selftests(s5, s4, s4_bytes):
    """Each mutation must make the named check fail. Returns (name, detected, info)."""
    def sub(pat, rep, flags=0):
        return lambda t: re.sub(pat, rep, t, count=1, flags=flags)

    def rep(a, b):
        return lambda t: t.replace(a, b, 1)

    def dup_line(pat):
        def f(t):
            m = re.search(pat, t, re.M)
            return t if not m else t[:m.end()] + "\n" + m.group(0) + t[m.end():]
        return f

    C_IDS, C_FIELDS, C_DEP = "unique, contiguous IDs", \
        "priority / Requirement / Fit criterion / Verification exactly once per NFR", \
        "no Must NFR relies on optional items without a same-item qualifier"
    C_REFS, C_DOCS = "FR/NFR/TC/CFG references exist", "DOC / section / module / persona references exist"
    C_DEC, C_TC, C_Q = "decision table D35.. contiguous, references defined", \
        "TC-13 / TC-14 verification valid and Must-level", "decision table consistent with resolved questions"
    C_SING, C_ROWS, C_PIN = "status, scope, version history and other control elements exactly once", \
        "TC-13/TC-14, CFG-27 and resolved-question rows exactly once", \
        "decision rows (including proposed), NFR-041 and NFR-061 key texts unchanged"
    C_HASH = "Section 4 raw bytes match the frozen baseline SHA-256"
    C_OPEN = "open questions documented and consistent with NFRs, decisions and status"

    def set_open(body):
        def f(t):
            m = re.search(r"^### Open[ \t]*\n", t, re.M)
            if not m:
                return t
            nxt = re.search(r"^(---$|## )", t[m.end():], re.M)
            end = m.end() + nxt.start() if nxt else len(t)
            return t[:m.end()] + "\n" + body + "\n\n" + t[end:]
        return f

    def cite(nid, q):  # append " (see Qn)" to the Requirement line of an NFR
        return lambda t: re.sub(rf"(#### {nid} — [\s\S]*?\*\*Requirement:\*\*[^\n]*)", rf"\1 (see {q})", t, count=1)

    def chain(*fs):
        def f(t):
            for g in fs:
                t = g(t)
            return t
        return f

    def table(*rows):
        return "\n".join([OPEN_TABLE_HEADER, OPEN_TABLE_SEP, *rows])

    def row(q="Q99", aff="NFR-010", question="Is x decided?", status=None):
        status = status if status is not None else "**Open.** Test. " + ROW_GATE.format(q=q)
        return f"| **{q}** | {question} | {aff} | {status} |"

    # a valid extra open question Q99 about NFR-010, cited there; keeps any existing open rows
    def add_q99(aff="NFR-010", cite_in=("NFR-010",)):
        def f(t):
            body = open_section(t) or ""
            rows = [ln for ln in body.splitlines() if OPEN_ROW.match(ln)]
            notes = [ln for ln in body.strip("\n").splitlines() if not ln.startswith("|") and ln.strip() != "None."]
            if GATE_TEXT not in "\n".join(notes):
                notes = [GATE_TEXT, ""] + notes
            new = table(*rows, row(aff=aff)) + ("\n\n" + "\n".join(notes).strip() if "".join(notes).strip() else "")
            t = set_open(new)(t)
            for n in cite_in:
                t = cite(n, "Q99")(t)
            return t
        return f

    cases = [
        # (name, mutate Section 5, mutate Section 4 bytes, target check)
        ("duplicate ID", rep("#### NFR-062 —", "#### NFR-061 —"), None, C_IDS),
        ("unknown FR reference", rep("Related: D34, D45, D48, D52,", "Related: D34, D45, D48, D52, FR-999,"), None, C_REFS),
        ("priority changed", sub(r"(#### NFR-058 — .*\n)`Should`", r"\1`Must`"), None, "priorities match approved decisions"),
        ("summary mismatch", rep("| Security | 12 |", "| Security | 11 |"), None, "summary table matches headers"),
        ("decision gap", sub(r"^\| D40 \|.*\n", "", re.M), None, C_DEC),
        ("D35 distinction lost", sub(r"(\| \*\*D35\*\* \|.*?)scraped", r"\1pushed", re.M), None, C_DEC),
        ("missing fit criterion", sub(r"(#### NFR-010 — [\s\S]*?)\*\*Fit criterion", r"\1**Fit"), None, C_FIELDS),
        ("second fit criterion in one NFR",
         rep("**Verification:** a performance test reads cycle", "**Fit criterion:** p95 ≤ 50% of CFG-01.\n\n**Verification:** a performance test reads cycle"),
         None, C_FIELDS),
        ("second priority line in one NFR", sub(r"(#### NFR-020 — .*\n)(`Must` · .*\n)", r"\1\2`Should` · **Security** · Related: x\n"), None, C_FIELDS),
        ("open question row not bold", set_open(table("| Q99 | x? | NFR-010 | **Open.** y |")), None, C_OPEN,
         "malformed open-question row"),
        ("Must relies on Should NFR",
         rep("Fit criteria 1–4 rely only on Must requirements", "Fit criteria 1–4 rely on NFR-044 and on Must requirements"), None, C_DEP),
        ("Must relies on Should FR", rep("- a service name (FR-032)", "- a service name and an incident title (FR-057)"), None, C_DEP),
        ("unrelated 'if' doesn't hide an optional FR",
         rep("- a service name (FR-032)", "- a service name (FR-032), and an incident note (FR-058) even if empty"), None, C_DEP),
        ("qualifier for another item doesn't cover",
         rep("So do audit entries, if FR-030 is implemented.", "So do audit entries and notes (FR-058), if FR-030 is implemented."), None, C_DEP),
        ("optional phrase without ID, unqualified",
         rep("6 cases, run before each release tag, and in the nightly end-to-end job if NFR-039 is implemented.",
             "6 cases, run in the nightly end-to-end job."), None, C_DEP),
        ("optional feature phrase 'audit entries' unqualified",
         rep("outbound destinations (D49). Its webhook", "outbound destinations (D49), recorded in audit entries. Its webhook"), None, C_DEP),
        ("qualifier for NFR-058 doesn't cover FR-058",
         rep("So do audit entries, if FR-030 is implemented.", "So do audit entries, if FR-030 is implemented, and notes (FR-058)."), None, C_DEP),
        ("unknown DOC reference", rep("Related: P5, D11, D44, DOC-01,", "Related: P5, D11, D44, DOC-09,"), None, C_DOCS),
        ("unknown section reference", rep("Related: §4.0.6, FR-068", "Related: §4.0.9, FR-068"), None, C_DOCS),
        ("unknown module reference", rep("for detection (M5),", "for detection (M15),"), None, C_DOCS),
        ("unknown persona reference", rep("Related: P5, D11,", "Related: P7, D11,"), None, C_DOCS),
        ("TC-14 verified by Should NFR", rep('the NFR-061 end-to-end test "all services silent"', "the NFR-043 end-to-end test"), None, C_TC),
        ("TC-13 empty verification", sub(r"(^\| TC-13 \|.*\| Must \| D35, D34, D3 \|)[^|]*\|", r"\1  |", re.M), None, C_TC),
        ("resolved question points to wrong decision", rep("| Q29 | D52 (NFR-061) |", "| Q29 | D53 (NFR-061) |"), None, C_Q),
        ("decision source missing from resolved table", sub(r"^\| Q31 \| D54 .*\n", "", re.M), None, C_Q),
        ("Section 4 content modified", None, lambda b: b.replace(b"117", b"118", 1), C_HASH),
        ("Section 4 line endings changed to CRLF", None, lambda b: b.replace(b"\n", b"\r\n"), C_HASH),
        ("second status line", rep("> **Scope:**", "> **Status:** APPROVED\n> **Scope:**"), None, C_SING),
        ("second version-history table",
         rep("---\n\n## 5.0 Decisions", "**Version history**\n\n| Version | Changes |\n|---|---|\n| v9 | x |\n\n---\n\n## 5.0 Decisions"), None, C_SING),
        ("duplicated TC-13 row", dup_line(r"^\| TC-13 \|.*$"), None, C_ROWS),
        ("duplicated CFG-27 definition row", dup_line(r"^\| CFG-27 \| Platform data retention.*$"), None, C_ROWS),
        ("duplicated CFG-27 semantics row", dup_line(r"^\| CFG-27 \| A purgeable record.*$"), None, C_ROWS),
        ("duplicated resolved-question row", dup_line(r"^\| Q31 \| D54 .*$"), None, C_ROWS),
        ("D52 weakened to 'any signal'",
         rep("based on the **throughput input of the latest evaluated detection step**", "based on **any signal of the latest evaluated detection step**"), None, C_PIN),
        ("D43 parenthetical re-added",
         rep("Data isn't retained indefinitely by default. | Q21 |", "Data isn't retained indefinitely by default. (D51 limits this.) | Q21 |"), None, C_PIN),
        ("NFR-041 wording drift", rep("manual check list", "manual checklist"), None, C_PIN),
        ("NFR-061 'Observed' row deleted", sub(r"^\| `Observed` \|.*\n", "", re.M), None, C_PIN),
        ("NFR-061 precedence sentence changed",
         rep("The FR-105 statuses and their order of precedence are unchanged.", "The FR-105 statuses are adjusted."), None, C_PIN),
    ]
    # open questions (v2): each fault must add a failure to C_OPEN whose text contains the expected phrase
    cases += [
        ("open question row with 3 cells", set_open(table("| **Q99** | x? | NFR-010 |")), None, C_OPEN,
         "malformed open-question row"),
        ("open table without header", set_open(OPEN_TABLE_SEP + "\n" + row()), None, C_OPEN, "header"),
        ("open status not 'Open.'", chain(set_open(table(row(status="Resolved."))), cite("NFR-010", "Q99")), None, C_OPEN,
         "status must start with **Open.**"),
        ("open question without '?'", chain(set_open(table(row(question="x"))), cite("NFR-010", "Q99")), None, C_OPEN,
         "question cell"),
        ("duplicate open question ID", chain(set_open(table(row(), row())), cite("NFR-010", "Q99")), None, C_OPEN,
         "duplicate open question Q99"),
        ("open ID also resolved", set_open(table(row(q="Q31"))), None, C_OPEN, "Q31 is also in the resolved table"),
        ("withdrawn ID reused", set_open(table(row(q="Q32"))), None, C_OPEN, "withdrawn"),
        ("unknown NFR in Affects", add_q99(aff="NFR-010, NFR-999"), None, C_OPEN, "unknown reference NFR-999"),
        ("unknown acceptance criterion in Affects", add_q99(aff="NFR-010, FR-117 AC99"), None, C_OPEN,
         "unknown reference FR-117 AC99"),
        ("unknown decision in Affects", add_q99(aff="NFR-010, D99"), None, C_OPEN, "unknown reference D99"),
        ("open question affects no NFR", set_open(table(row(aff="D60"))), None, C_OPEN, "Q99 affects no NFR"),
        ("affected NFR doesn't cite the question", add_q99(cite_in=()), None, C_OPEN, "NFR-010, which doesn't cite Q99"),
        ("NFR cites an unknown question", cite("NFR-010", "Q98"), None, C_OPEN, "NFR-010 cites Q98"),
        ("NFR cites open question without being listed", chain(add_q99(), cite("NFR-011", "Q99")), None, C_OPEN,
         "NFR-011 cites open Q99"),
        ("NFR marked open while §5.15 says None",
         chain(set_open("None."), lambda t: re.sub(r"(#### NFR-010 — [\s\S]*?\*\*Requirement:\*\*[^\n]*)",
                                                   r"\1 Known conflict (open).", t, count=1)), None, C_OPEN,
         "NFR-010: marked open"),
        ("PROPOSED decision not listed by an open question",
         sub(r"^(\| D59 \| \*\*)", r"\1PROPOSED. ", re.M), None, C_OPEN, "D59 is PROPOSED"),
        ("affected NFR claims to be met",
         chain(add_q99(), lambda t: re.sub(r"(#### NFR-010 — [\s\S]*?\*\*Requirement:\*\*[^\n]*)",
                                            r"\1 NFR-010 is met.", t, count=1)), None, C_OPEN, "states it is met"),
        ("approved status with an open question",
         chain(add_q99(), sub(r"^(> \*\*Status:\*\*).*$", r"\1 APPROVED v99", re.M)), None, C_OPEN,
         "status line must say DRAFT and 'not approved'"),
        ("status without DRAFT while a question is open",
         chain(add_q99(), sub(r"^(> \*\*Status:\*\*).*$", r"\1 REVIEW v99 (not approved)", re.M)), None, C_OPEN,
         "status line must say DRAFT and 'not approved'"),
        ("approval gate text missing", chain(add_q99(), lambda t: t.replace(GATE_TEXT, "Approval: later.")), None, C_OPEN,
         "approval gate text must appear exactly once"),
        ("approval gate text twice", chain(add_q99(), lambda t: t.replace(GATE_TEXT, GATE_TEXT + "\n\n" + GATE_TEXT, 1)),
         None, C_OPEN, "approval gate text must appear exactly once"),
        ("open row without its approval condition",
         chain(add_q99(), lambda t: t.replace(ROW_GATE.format(q="Q99"), "Approval may proceed.")), None, C_OPEN,
         "Q99: status must state"),
        ("NFR marked '(Open)', capitalized", chain(add_q99(), cite("NFR-011", "x) Known issue (Open")), None, C_OPEN,
         "NFR-011: marked open"),
        ("NFR marked '(unresolved)'", chain(add_q99(), cite("NFR-011", "x) Status (unresolved")), None, C_OPEN,
         "NFR-011: marked open"),
        ("NFR says 'remains open'", chain(add_q99(), cite("NFR-011", "x). The conflict remains open (y")), None, C_OPEN,
         "NFR-011: marked open"),
        ("decision row marked open", sub(r"^(\| D59 \| \*\*)", r"\1(open) ", re.M), None, C_OPEN, "D59: marked open"),
        ("TC row marked open", sub(r"^(\| TC-14 \| )", r"\1(open) ", re.M), None, C_OPEN, "TC-14: marked open"),
        ("decision lead says 'Proposed' (mixed case)", sub(r"^(\| D59 \| \*\*)", r"\1Proposed. ", re.M), None, C_OPEN,
         "D59 is PROPOSED"),
        ("decision lead says 'pending'", sub(r"^(\| D59 \| \*\*)", r"\1Pending: ", re.M), None, C_OPEN, "D59 is PROPOSED"),
        ("NFR states a decision is NOT SATISFIED", cite("NFR-010", "x); D59 is NOT SATISFIED (y"), None, C_OPEN,
         "D59 is PROPOSED"),
        ("met claim 'is fully met'", chain(add_q99(), cite("NFR-010", "x). NFR-010 is fully met (y")), None, C_OPEN,
         "states it is met"),
        ("met claim 'has been satisfied'", chain(add_q99(), cite("NFR-010", "x). It has been satisfied (y")), None, C_OPEN,
         "states it is met"),
        ("met claim after a negated clause ('X is not met, so Y is met')",
         chain(add_q99(), cite("NFR-010", "x). The test is not met, so NFR-010 is met (y")), None, C_OPEN, "states it is met"),
        ("met claim 'has now been fully satisfied'", chain(add_q99(), cite("NFR-010", "x). It has now been fully satisfied (y")),
         None, C_OPEN, "states it is met"),
        ("met claim 'is now demonstrated'", chain(add_q99(), cite("NFR-010", "x). AC1 is now demonstrated (y")), None, C_OPEN,
         "states it is met"),
        ("malformed reference 'Q 35'", cite("NFR-010", "Q 35"), None, C_OPEN, "malformed question reference 'Q 35'"),
        ("malformed reference 'Q-35'", cite("NFR-010", "Q-35"), None, C_OPEN, "malformed question reference 'Q-35'"),
        ("malformed reference 'Q035'", cite("NFR-010", "Q035"), None, C_OPEN, "malformed question reference 'Q035'"),
        ("malformed reference 'q35'", cite("NFR-010", "q35"), None, C_OPEN, "malformed question reference 'q35'"),
        ("malformed reference 'Q35a'", cite("NFR-010", "Q35a"), None, C_OPEN, "malformed question reference 'Q35a'"),
        ("unknown question cited outside NFRs",
         rep("Measurements are taken **after the warm-up**", "Measurements (see Q97) are taken **after the warm-up**"),
         None, C_OPEN, "Q97 is cited but is neither open, resolved nor withdrawn"),
        ("'None.' together with a table", set_open("None.\n\n" + table(row())), None, C_OPEN, "both present"),
        ("'(proposed)' wording", rep("**Requirement:**", "**Requirement:** (proposed)"), None, C_OPEN,
         "'(proposed)' wording present"),
        ("open-question marker", rep("### Open", "### Open\n\n⚠️ Q99"), None, C_OPEN, "open-question marker present"),
    ]
    # valid variants: each must add NO failure to ANY check
    positives = [
        ("valid extra open question", add_q99()),
        ("valid open question with FR acceptance criterion and decision", add_q99(aff="NFR-010, FR-117 AC14, D60")),
        ("valid table followed by a note",
         chain(add_q99(), lambda t: set_open((open_section(t) or "").strip("\n") + "\n\nA note.")(t))),
        ("negated status in an affected NFR ('is not met', 'isn't satisfied')",
         chain(add_q99(), cite("NFR-010", "Q99). NFR-010 is not met, and it isn't satisfied (Q99"))),
        ("negation earlier in the sentence ('not that it is met')",
         chain(add_q99(), cite("NFR-010", "Q99). This states a target, not that it is currently met (Q99"))),
        ("'open' in another sense ('stay open', '(open incident')",
         chain(add_q99(), cite("NFR-010", "Q99). Ports stay open; see (open incident view) (Q99"))),
        ("'proposed' in prose outside a decision lead", cite("NFR-010", "x). The proposed layout is documented (y")),
    ]
    baseline = check(s5, s4, s4_bytes)  # a fault counts only if it ADDS a failure to its target check
    results = []
    for case in cases:
        name, m5, m4, target = case[:4]
        expect = case[4] if len(case) > 4 else None
        t5 = m5(s5) if m5 else s5
        b4 = m4(s4_bytes) if m4 else s4_bytes
        if t5 == s5 and b4 == s4_bytes:
            results.append((name, False, "mutation did not apply"))
            continue
        res = check(t5, s4, b4)
        new = set(res[target]) - set(baseline[target])
        if expect:
            new = {x for x in new if expect in x}
        results.append((name, bool(new), target + (f" / expects: {expect}" if expect else "")))
    for name, m5 in positives:
        t5 = m5(s5)
        if t5 == s5:
            results.append(("valid: " + name, False, "mutation did not apply"))
            continue
        res = check(t5, s4, s4_bytes)
        added = sorted(x for k in res for x in set(res[k]) - set(baseline[k]))
        results.append(("valid: " + name, not added, "no new failure" if not added else "; ".join(added)[:150]))
    return results


# ---- pins: SHA-256 of each approved decision table line and of the NFR-041 block.
# Change a pin only together with an explicitly approved document change.
PINNED_DECISIONS = {
    35: "4e29b8759fa9995b93b53e67496e04d96cd538cfe035b02670e001e2fa323c03",
    36: "fd2e93bc307d6668645d10d3c7c62992daeb861965da10b427c5a4bf1dd1a153",
    37: "a89a5d3cccf09601864e11530fb39520f61b0aa90db2cbfd560f111fcc127ac3",
    38: "bb8d6830c48e7ab232c7bd8b8ffbe035e82ad8c6865374ed1670c552bd72019b",
    39: "2e34aa3997c74f922c65a18714a84a7cb43d0ee4fc1b8c51723b6b7ba4ee7c2d",
    40: "4570b1aa78b992e99cbaabe67b7d9e183871a8bb5be86c75273bd193a2e1c79b",
    41: "444eb7c8c73189dd0628bc54a16544a0b411fd4fdeb1d9af445baa2e81c7d8b4",
    42: "9b2f386111dac0f8edee9c51f836ca9b1aa5957e2536cade2b341c3b55b5e65e",
    43: "10d70540c135aa44951272d65387b37f0c4c1637165b1af4e3bc34af57a7b1ea",
    44: "9588b820fff3f430ad2b23a59e09f75da321ae33e9734593cb69fa4b0bfea1a4",
    45: "4fb303d90d6e0804a360f7abec971b2613c300ca87fff340e2a87cda4323873e",
    46: "c3c8c5b4fc3fafad634d32ee38ccb778cfd1b0a3b5807c5799bf00b6572f4af7",
    47: "8a27956f488c645952d4cdb13cb0525993c411c8e27ab0c64fcfb1d20e2f11db",
    48: "e51bd6e21afef26dbd2c0cefaae0339538f720ea3fac26f9b79c2e7e43e1179d",
    49: "232a1d273613cf9e6a89ba3f74f1f38197d1d8ea9f627adfaf67d0d5daaf53dc",
    50: "31c6f1201ca884fd983cd879b8f9663c54c8bb59d8b861d4944c5b01fa53f758",
    51: "e141ffeb13dcb8ed995e5a4227e21b3f73677af9c6492ec4b29073b2d8e9235c",
    52: "f97c06b311a9b80c92bec4e0f5d405a50eb0a86a66329603c65e9354d19499cf",
    53: "c322a53b43963eb35261eb37c5d4aa89c2e018f06fff1aadda36e2632fd1301b",
    54: "2b4485d88d7097daa7682f0d453708b26f285a5524e2f092e9d27d5fc3e046cb",
    55: "4da55186b02ee4f800981eeb7058ef0b93fa36ebf85c1d4c811f3f0469d78350",
    56: "545b21078c90fa220a068709f2c5886b190af4bc614cf2b42093e13a6157d125",
    57: "54d7cf6cd2740cb46cffee53ba40ed08675ed38f750e7417435276ebaab98980",
    58: "94077808e5fa118a873421858522991de3ffe3ffaf930cb06dbcba9fbbae1417",
    59: "34d0b83b33219e27eb2bbfe94b3f34f05cbb24bf9b16f43d032812e339593db3",
    60: "81f66080c712fed54d3096d981bb425581d5061d1636983f1441fcab0e80d1d7",
}
NFR041_SHA256 = "73b4e0327886a0e2f3ca9fa0ebe89b4007b234a07fceed90d908a690ec5e0e8d"


def main():
    here = Path(__file__).resolve().parent.parent
    if len(sys.argv) == 1:
        p5, p4 = here / "05-non-functional-requirements.md", here / "04-functional-requirements.md"
    elif len(sys.argv) == 3:
        p5, p4 = Path(sys.argv[1]), Path(sys.argv[2])
    else:
        print(__doc__)
        return 2
    s5 = p5.read_text(encoding="utf-8")
    s4_bytes = p4.read_bytes()
    s4 = s4_bytes.decode("utf-8")
    print(f"Section 5: {p5}\nSection 4: {p4}")
    ok = True
    print("Self-tests (each fault must be detected; each valid variant must add no failure):")
    st = selftests(s5, s4, s4_bytes)
    for name, detected, info in st:
        ok &= detected
        print(f"  {'PASS' if detected else 'FAIL'}  {name}  [{info}]")
    print("Checks:")
    res = check(s5, s4, s4_bytes)
    for name, fails in res.items():
        ok &= not fails
        print(f"  {'PASS' if not fails else 'FAIL'}  {name}")
        for x in fails:
            print(f"        - {x}")
    bl = blocks(s5)
    pri = Counter(META.match(b[3].splitlines()[1]).group(1) for b in bl if META.match(b[3].splitlines()[1]))
    print(f"Summary: {len(bl)} NFRs (Must {pri['Must']}, Should {pri['Should']}, Could {pri['Could']}); "
          f"{sum(1 for v in res.values() if not v)}/{len(res)} checks passed; "
          f"{sum(1 for x in st if x[1])}/{len(st)} self-tests passed")
    print(f"Section 4 raw-byte SHA-256: {hashlib.sha256(s4_bytes).hexdigest()}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
