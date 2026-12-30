"""Can the cut copy be the judge for ALL proposals of the pen at once? For the pen's 4 loudest replacements in each of the 16 functions of test 7: log p(new word) - log p(old word) in the cut copy."""
import pickle, numpy as np
import muse_cpu as M, valid as V
d = pickle.load(open(M.TMP + "/silent1.pkl", "rb")); c = pickle.load(open(M.TMP + "/cloze1.pkl", "rb")); F = len(M.encode("```python\n")); keys = [k for k in dict.fromkeys(k[:3] for k in c["Q"]) if k + ("planted", "cut3") in c["Q"]]; Z = {}
for k in keys:
    ids = {s: [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]] for s in ("planted", "sound")}; i0 = next(i for i, (x, y) in enumerate(zip(ids["planted"], ids["sound"])) if x != y)
    for s in ("planted", "sound"):
        seen = set()
        for q, i, a, b in V.repairs(d, k + (s, "fix"), 1e-7):
            if i in seen or len(seen) >= 4: continue
            seen.add(i); ok = s == "planted" and i == i0 and b == ids["sound"][i0]; line = f"{k[1][-26:]:26} {s:8} {M.word(a)!r:>13} -> {M.word(b)!r:13} pen {np.log(q):+5.1f} {'RIGHT' if ok else '     '}"
            for w in (0, 1, 3):
                gg, aa, hh, hh1 = c["Q"][k + (s, f"cut{w}")]; n = c["path"][k + (s, f"cut{w}")][hh + F + i - 1]; T = dict(zip(map(int, c["ti"][n]), map(float, c["tv"][n]))); la = float(c["w"][n][c["want"][n].index(a)]); lb = T.get(b, float(c["tv"][n][-1])); m = lb - la; Z.setdefault((w, ok), []).append(m); line += f" | cut{w} {m:+5.1f}{'' if b in T else '<'}"
            print(line)
for w in (0, 1, 3): r, f = np.array(Z[w, True]), np.array(Z[w, False]); print(f"cut {w}: right repairs accepted {(r > 0).sum()} of {len(r)}, wrong proposals accepted {(f > 0).sum()} of {len(f)}, AUC {np.mean([(x > f).mean() for x in r]):.2f}")
