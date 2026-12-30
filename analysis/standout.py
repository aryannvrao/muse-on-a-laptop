"""Variant 13 (looked at after all others, so only a hint): does the loudest wish STAND OUT from the other wishes of the same text? Score = loudest wish minus the middle of the next k loudest places."""
import pickle, numpy as np
import muse_cpu as M, valid as V
F = len(M.encode("```python\n")); auc = lambda a, b: np.mean([(x > np.array(b)).mean() + .5 * (x == np.array(b)).mean() for x in a])
S = {}
for f in ("silent1", "fresh1"):
    d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb"))
    for k in sorted({k[:3] for k in d["Q"]}):
        for s in ("planted", "sound"):
            ids = [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]]; g, a, h, h1 = d["Q"][k + (s, "fix")]; p = d["path"][k + (s, "fix")]; w = []
            for i, x in enumerate(ids):
                n = p[h + F + i - 1]; o = float(d["w"][n][d["want"][n].index(x)]); w.append(max(float(v) - o for b, v in zip(d["ti"][n], d["tv"][n]) if int(b) != x))
            w = np.sort(w)[::-1]; S.setdefault((f, s), []).append([w[0]] + [w[0] - np.median(w[1:1 + k]) for k in (1, 3, 5, 10, 20)])
for f in ("silent1", "fresh1"):
    p, q = np.array(S[f, "planted"]), np.array(S[f, "sound"]); print(f, {n: (round(float(auc(p[:, j], q[:, j])), 2), int((p[:, j] > q[:, j]).sum())) for j, n in enumerate(("loudest", "minus 2nd", "minus next 3", "next 5", "next 10", "next 20"))}, "of", len(p))
