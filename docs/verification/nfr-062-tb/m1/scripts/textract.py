"""Read-only on the transcript: write the first Write-tool content (or Bash heredoc body) for a tool id to a NEW file (mode x)."""
import json, sys, re
path, tid, out, mode = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]   # mode: write | heredoc
for n, line in enumerate(open(path, encoding="utf-8")):
    try: o = json.loads(line)
    except Exception: continue
    msg = o.get("message") or {}; content = msg.get("content") if isinstance(msg, dict) else None
    if not isinstance(content, list): continue
    for c in content:
        if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("id", "").endswith(tid):
            if mode == "write": data = c["input"]["content"]
            else:
                cmd = c["input"]["command"]; m = re.search(r"<<'EOF'[^\n]*\n(.*?)\nEOF(\n|$)", cmd, re.S); data = m.group(1) + "\n"
            with open(out, "x", encoding="utf-8") as f: f.write(data)
            print(f"L{n} {o.get('timestamp')} id={c['id']} -> {out} ({len(data.encode())} bytes)"); sys.exit(0)
sys.exit("not found")
