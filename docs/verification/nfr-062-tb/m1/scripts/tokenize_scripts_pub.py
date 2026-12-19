"""M1: make path-neutral copies of the archived audit-chain scripts (B12). Read-only on the sources; writes new files only (mode x).
Each absolute path literal is replaced by a token; the replay driver substitutes the tokens at run time. Counts are asserted."""
import hashlib, os, sys
SRC, DST, SCRATCH, EVID = sys.argv[1:5]   # SCRATCH / EVID: the two absolute path prefixes of the 2026-12-17 session (not
# published; see the M1 report). The result is checked by the asserted counts below and by the tokenized hashes in tokenization.tsv.
EVID = EVID.rstrip("/") + "/"
EXPECT = {  # file: (scratchpad-prefix occurrences, evidence-path occurrences), counted in the archived originals
    "offset_sweep.py": (2, 0), "aggregate.py": (2, 0), "audit_recheck_v5.py": (2, 1), "audit_exact_v6.py": (3, 1),
    "audit_exact_v7.py": (3, 0), "audit_points_v8.py": (3, 0), "audit_points_v8b.py": (5, 0), "audit_points_v8c.py": (5, 0),
    "v8b_verdict_points_extract.py": (0, 0)}
os.makedirs(DST, exist_ok=False)
print("file\tsource_sha256\ttokenized_sha256\t@SCRATCHPAD@\t@EVIDENCE@/")
for name, (ns, ne) in sorted(EXPECT.items()):
    b = open(os.path.join(SRC, name), "rb").read(); s = b.decode("utf-8")
    assert s.count(SCRATCH) == ns and s.count(EVID) == ne, name
    t = s.replace(EVID, "@EVIDENCE@/").replace(SCRATCH, "@SCRATCHPAD@")
    assert SCRATCH not in t and EVID not in t and not any(p in t for p in ("/Users/", "/home/", "/private/", "/tmp/")), name
    nb = t.encode("utf-8")
    with open(os.path.join(DST, name), "xb") as f: f.write(nb)
    print(f"{name}\t{hashlib.sha256(b).hexdigest()}\t{hashlib.sha256(nb).hexdigest()}\t{ns}\t{ne}")
