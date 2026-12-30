"""Who proposes best? Rank of the right repair among all valid one-word changes: pen (copy in view), cut copy, first reading, and mixtures. The 8 pairs of test 7."""
import pickle, numpy as np
import muse_cpu as M, valid as V
d = pickle.load(open(M.TMP + "/silent1.pkl", "rb")); c = pickle.load(open(M.TMP + "/cloze1.pkl", "rb")); F = len(M.encode("```python\n"))
keys = [k for k in dict.fromkeys(k[:3] for k in c["Q"]) if k + ("planted", "cut3") in c["Q"]]
def tops(e, n): return dict(zip(map(int, e["ti"][n]), map(float, e["tv"][n]))), float(e["tv"][n][-1])
def own(e, n, w): return float(e["w"][n][e["want"][n].index(w)])
ways = {"pen": (1, 0, 0), "cut3": (0, 1, 0), "first": (0, 0, 1), "pen+.25 cut3": (1, .25, 0), "pen+.5 cut3": (1, .5, 0), "pen+cut3": (1, 1, 0), "pen+.25 first": (1, 0, .25), "pen+.5 first": (1, 0, .5)}
R = {w: [] for w in ways}
for k in keys:
    ids = {s: [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]] for s in ("planted", "sound")}; i0 = next(i for i, (x, y) in enumerate(zip(ids["planted"], ids["sound"])) if x != y); right = ids["sound"][i0]; base = V.tree(ids["planted"]); C = []
    g, a, h, h1 = d["Q"][k + ("planted", "fix")]; p = d["path"][k + ("planted", "fix")]; gg, aa, hh, hh1 = c["Q"][k + ("planted", "cut3")]; q = c["path"][k + ("planted", "cut3")]
    for i, w in enumerate(ids["planted"]):
        n = (p[h + F + i - 1], q[hh + F + i - 1], p[h1 + F + i - 1]); T = [tops(d, n[0]), tops(c, n[1]), tops(d, n[2])]; O = [own(d, n[0], w), own(c, n[1], w), own(d, n[2], w)]
        for b in set(T[0][0]) | set(T[1][0]) | set(T[2][0]):
            if b != w: C.append((i, b, [t.get(b, lo) - o for (t, lo), o in zip(T, O)]))
    line = f"{k[1][-26:]:26} {k[2]:14}"
    for w, z in ways.items():
        L = sorted(C, key=lambda x: -sum(u * v for u, v in zip(z, x[2]))); r = 0; seen = set()
        for i, b, v in L:
            if i in seen: continue
            if i == i0 and b == right: r += 1; break
            t = V.tree(ids["planted"][:i] + [b] + ids["planted"][i + 1:])
            if t and t != base: seen.add(i); r += 1
            if r > 40: break
        else: r = 99
        R[w].append(r); line += f" | {w} {r}"
    print(line)
for w, r in R.items(): print(f"{w:14} rank of the right repair {r}  first {sum(x == 1 for x in r)}, among 4: {sum(x <= 4 for x in r)}, among 8: {sum(x <= 8 for x in r)} of {len(r)}")
