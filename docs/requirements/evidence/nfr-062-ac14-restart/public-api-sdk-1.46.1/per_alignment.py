import sys
src = open("ac14_eval.py").read(); head = src[:src.index("worst_all, fails, rows")]
g = {"__name__": "x"}; sys.argv = ["x", sys.argv[1], sys.argv[2]]; exec(head, g)
S, ev, trials, D, end = g["S"], g["ev"], g["trials"], g["D"], g["end"]
for i, (out, stop, t) in enumerate(trials, 1):
    nxt = trials[i][1] if i < len(trials) else end
    cells = []
    for ph in range(D):
        s, seq = t + ph, []
        while s + D <= min(nxt, t + 75): seq.append(ev(s)); s += D
        k = next(j for j, r in enumerate(seq) if r == "R6")
        cells.append(f"+{ph:<2d}:{k}nh/{ph + (k + 1) * D:>2d}s{'' if k <= 1 else '!'}({','.join(seq[:k]) or '-'})")
    print(f"T{i:02d} " + " ".join(cells))
