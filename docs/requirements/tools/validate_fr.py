"""Consistency validator for DevPulse Section 4 (04-functional-requirements.md).

Usage: python3 docs/requirements/tools/validate_fr.py docs/requirements/04-functional-requirements.md
Exit code 0 = every check passed, 1 = at least one check failed.
"""
import re
import sys
from collections import Counter

# Expected priorities (Section 3 MoSCoW + D18, D24, D25, D33, D34). Everything not listed is Must.
SHOULD = {15, 28, 29, 30, 36, 46, 47, 57, 58, 59, 66, 69, 76, 91, 92, 98, 99,
          100, 101, 102, 110, 111, 116}
COULD = {11, 20, 37, 48, 60, 77, 78, 93, 112, 113}
# Decision-mandated priorities: FR -> (priority, decision that must be cited)
DECISION_PRIORITIES = {
    "FR-089": ("Must", "D24"), "FR-082": ("Must", "D25"), "FR-066": ("Should", "D33"),
    "FR-015": ("Should", "D33"), "FR-065": ("Must", "D33"), "FR-073": ("Must", "D33"),
    "FR-081": ("Must", "D33"), "FR-090": ("Must", "D33"), "FR-097": ("Must", "D33"),
    "FR-117": ("Must", "D34"),
}
MAX_DECISION = 34
REGISTER_ROWS = range(22, MAX_DECISION + 1)  # D1-D21 live in Sections 1-3; D22+ in this file


def expected_priority(fid):
    n = int(fid[3:])
    return "Should" if n in SHOULD else "Could" if n in COULD else "Must"


def graph_errors(frs):
    """frs: {id: {'pri': str, 'deps': [(id, optional)]}} -> list of errors."""
    errs = []
    for k, f in frs.items():
        for d, opt in f["deps"]:
            if d.startswith("TC-"):
                continue
            if d not in frs:
                errs.append(f"unknown dependency {k} -> {d}")
                continue
            if d == k:
                errs.append(f"self dependency {k}")
            if f["pri"] == "Must" and frs[d]["pri"] != "Must" and not opt:
                errs.append(f"Must {k} depends on {frs[d]['pri']} {d} without (optional)")
    # Cycle detection: DFS with white/grey/black colouring. A grey target = back edge = cycle
    # (direct A->B->A or indirect A->B->C->A). Every connected component is visited.
    color = {}

    def dfs(n, path):
        color[n] = 1
        for d, _ in frs[n]["deps"]:
            if d not in frs or d == n:
                continue
            if color.get(d) == 1:
                errs.append("cycle " + " -> ".join(path[path.index(d):] + [d]))
            elif color.get(d) is None:
                dfs(d, path + [d])
        color[n] = 2

    for n in sorted(frs):
        if color.get(n) is None:
            dfs(n, [n])
    return errs


def self_test():
    M, S = "Must", "Should"
    cases = {
        "cycle A -> B -> A": {"A": {"pri": M, "deps": [("B", False)]}, "B": {"pri": M, "deps": [("A", False)]}},
        "cycle A -> B -> C -> A": {"A": {"pri": M, "deps": [("B", False)]}, "B": {"pri": M, "deps": [("C", False)]},
                                   "C": {"pri": M, "deps": [("A", False)]}},
        "self dependency A": {"A": {"pri": M, "deps": [("A", False)]}},
        "unknown dependency A -> Z": {"A": {"pri": M, "deps": [("Z", False)]}},
        "Must A depends on Should B": {"A": {"pri": M, "deps": [("B", False)]}, "B": {"pri": S, "deps": []}},
    }
    for expected, g in cases.items():
        errs = graph_errors(g)
        assert any(expected in e for e in errs), f"self-test failed: '{expected}' not detected ({errs})"
    ok = {"A": {"pri": M, "deps": [("B", False), ("C", True)]}, "B": {"pri": M, "deps": []},
          "C": {"pri": S, "deps": [("B", False)]}}
    assert graph_errors(ok) == [], "self-test failed: false positive on a clean graph"
    print("[PASS] validator self-tests 6/6 (direct cycle, indirect cycle, self-dependency, "
          "unknown reference, Must->Should, clean graph)")


def parse(lines):
    frs, blocks, errs = {}, {}, []
    section_module, cur = None, None
    for i, l in enumerate(lines):
        m = re.match(r"^## 4\.\d+ (M\d+) — ", l)
        if m:
            section_module = m.group(1)
        elif l.startswith("## "):
            section_module = None
        h = re.match(r"^#### (FR-\d{3}) — ", l)
        if h:
            fid = h.group(1)
            if fid in frs:
                errs.append(f"duplicate ID {fid}")
            meta = lines[i + 1]
            pri = re.match(r"^`(Must|Should|Could)`", meta)
            mod = re.search(r"\*\*(M\d+)\*\*", meta)
            dec = re.search(r"Decisions: ([^·]*)·", meta)
            dep = re.search(r"Depends on: (.*)$", meta)
            if not (pri and mod and dec and dep):
                errs.append(f"{fid}: malformed metadata line: {meta}")
                continue
            deps = []
            for tok in dep.group(1).split(","):
                tok = tok.strip()
                if tok in ("—", ""):
                    continue
                mm = re.fullmatch(r"(FR-\d{3}|TC-\d{2})( \(optional\))?", tok)
                if not mm:
                    errs.append(f"{fid}: unparseable dependency token '{tok}'")
                    continue
                deps.append((mm.group(1), bool(mm.group(2))))
            frs[fid] = {"pri": pri.group(1), "deps": deps, "mod": mod.group(1),
                        "dec": re.findall(r"D\d+", dec.group(1)), "section": section_module}
            cur = fid
            blocks[fid] = []
            continue
        if l.startswith("#### ") or l.startswith("## ") or l.startswith("---"):
            cur = None
        if cur:
            blocks[cur].append(l)
    return frs, blocks, errs


def main(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    text = "\n".join(lines)
    frs, blocks, parse_errs = parse(lines)
    results = []

    def check(name, errs):
        results.append((name, errs))

    # 1. Parsing completeness
    depends_fields = sum(1 for l in lines if "Depends on:" in l and l.startswith("`"))
    headers = sum(1 for l in lines if re.match(r"^#### FR-\d{3} — ", l))
    e = list(parse_errs)
    if not (depends_fields == headers == len(frs)):
        e.append(f"headers={headers}, 'Depends on' fields={depends_fields}, parsed={len(frs)}")
    check(f"every FR header has one parsed metadata line ({headers} headers, "
          f"{depends_fields} 'Depends on' fields, {sum(len(v['deps']) for v in frs.values())} edges)", e)

    # 2. IDs unique and contiguous
    nums = [int(f[3:]) for f in frs]
    e = [f"duplicate {k}" for k, c in Counter(nums).items() if c > 1]
    if sorted(nums) != list(range(1, len(nums) + 1)):
        e.append("IDs not contiguous")
    check(f"FR IDs unique and contiguous (FR-001..FR-{len(nums):03d})", e)

    # 3-5. Graph
    g = graph_errors(frs)
    check("all dependencies exist", [x for x in g if x.startswith("unknown") or x.startswith("self")])
    check("no direct or indirect cycles", [x for x in g if x.startswith("cycle")])
    check("no Must -> Should/Could dependency unless (optional)", [x for x in g if x.startswith("Must ")])

    # 6. Priorities vs Section 3 / decisions
    e = [f"{f}: {v['pri']} != expected {expected_priority(f)}" for f, v in frs.items()
         if v["pri"] != expected_priority(f)]
    for f, (p, d) in DECISION_PRIORITIES.items():
        if frs[f]["pri"] != p:
            e.append(f"{f}: {frs[f]['pri']} but {d} requires {p}")
        if d not in frs[f]["dec"]:
            e.append(f"{f}: does not cite {d}")
    check("priorities match Section 3 and D18/D24/D25/D33/D34", e)

    # 7. Modules
    e = [f"{f}: module {v['mod']} in section {v['section']}" for f, v in frs.items()
         if v["mod"] != v["section"] or not re.fullmatch(r"M([1-9]|1[0-4])", v["mod"])]
    check("module of every FR matches its M1-M14 section", e)

    # 8. Decisions
    e = [f"{f}: unknown {d}" for f, v in frs.items() for d in v["dec"]
         if not 1 <= int(d[1:]) <= MAX_DECISION]
    reg = text[text.index("### 4.0.3"):text.index("### 4.0.4")]
    for n in REGISTER_ROWS:
        c = len(re.findall(rf"^\| (\*\*)?D{n}(\*\*)? \|", reg, flags=re.M))
        if c != 1:
            e.append(f"decision D{n} appears {c} times in the register table")
    check(f"decision IDs within D1-D{MAX_DECISION}; D22-D{MAX_DECISION} each recorded once", e)

    # 9. Description / acceptance criteria hygiene
    e, desc_seen = [], {}
    for f, body in blocks.items():
        nd = sum(1 for l in body if l.startswith("**Description"))
        na = sum(1 for l in body if l.startswith("**Acceptance criteria"))
        if nd != 1 or na != 1:
            e.append(f"{f}: {nd} Description / {na} Acceptance criteria blocks")
            continue
        d_start = next(i for i, l in enumerate(body) if l.startswith("**Description"))
        start = next(i for i, l in enumerate(body) if l.startswith("**Acceptance criteria"))
        # full description = everything from the Description line up to the Acceptance block
        d_key = " ".join(l.strip() for l in body[d_start:start] if l.strip())
        d_key = re.sub(r"^\*\*Description[^*]*\*\*\s*", "", d_key)
        if d_key in desc_seen:
            e.append(f"{f}: same description as {desc_seen[d_key]}")
        desc_seen[d_key] = f
        acs = [(int(m.group(1)), m.group(2).strip()) for l in body[start:]
               for m in [re.match(r"^(\d+)\. (.*)", l)] if m]
        if [n for n, _ in acs] != list(range(1, len(acs) + 1)) or not acs:
            e.append(f"{f}: criteria numbering {[n for n, _ in acs]}")
        dup = [t for t, c in Counter(t for _, t in acs).items() if c > 1]
        if dup:
            e.append(f"{f}: repeated criteria {dup}")
    check("one Description + one Acceptance block per FR, no duplicated descriptions, "
          "criteria numbered 1..n without repeats", e)

    # 10. FR-009 / FR-010 independence (dependencies and text)
    e = []
    if any(d == "FR-010" for d, _ in frs["FR-009"]["deps"]):
        e.append("FR-009 depends on FR-010")
    if any(d == "FR-009" for d, _ in frs["FR-010"]["deps"]):
        e.append("FR-010 depends on FR-009")
    if any("FR-010" in l for l in blocks["FR-009"]):
        e.append("FR-009 text mentions FR-010")
    if any("FR-009" in l for l in blocks["FR-010"]):
        e.append("FR-010 text mentions FR-009")
    check("FR-009 and FR-010 independent (dependencies and text)", e)

    # 11. Open questions closed
    e = []
    if "⚠️" in text:
        e.append("open-question marker present")
    allowed = [(text.index("### Revision history"), text.index("## 4.0 How to read")),
               (text.index("### 4.0.3"), text.index("### 4.0.4")),
               (text.index("## 4.21 Open questions"), len(text))]
    for m in re.finditer(r"\bQ\d+\b", text):
        if not any(a <= m.start() < b for a, b in allowed):
            e.append(f"question reference at line {text.count(chr(10), 0, m.start()) + 1}")
    sec = text[text.index("## 4.21 Open questions"):]
    if "**None.**" not in sec:
        e.append("§4.21 does not state that no question is open")
    check("all open questions closed", e)

    # 12. Cross-references
    e = [f"reference to non-existent {r}" for r in sorted(set(re.findall(r"FR-\d{3}", text))) if r not in frs]
    check("every FR reference in the text exists", e)

    failed = 0
    for name, errs in results:
        print(f"[{'PASS' if not errs else 'FAIL'}] {name}")
        for x in errs:
            print(f"        - {x}")
        failed += bool(errs)
    counts = Counter(v["pri"] for v in frs.values())
    print(f"\nSummary: {len(frs)} FRs (Must {counts['Must']}, Should {counts['Should']}, "
          f"Could {counts['Could']}); {len(results) - failed}/{len(results)} checks passed")
    print("FR-009 depends on:", ", ".join(d for d, _ in frs["FR-009"]["deps"]))
    print("FR-010 depends on:", ", ".join(d + (" (optional)" if o else "") for d, o in frs["FR-010"]["deps"]))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    self_test()
    main(sys.argv[1])
