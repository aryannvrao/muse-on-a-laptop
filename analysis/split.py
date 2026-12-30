"""The critic's question: how much of the gain of the sound version comes from the word itself and how much from the words after it? (For Muse's own mistakes the first part may be missing, because Muse chose the word itself.)"""
import sys; sys.argv = ["nat.py", "read", "silent1", "1"]
import pickle, numpy as np, muse_cpu as M, valid as V
from nat import first, F
T = []
for f in ("silent1", "fresh1"):
    d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb"))
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
        ids = {s: [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]] for s in ("planted", "sound")}; i = next(i for i, (x, y) in enumerate(zip(ids["planted"], ids["sound"])) if x != y); p, q = first(d, k + ("planted", "fix")), first(d, k + ("sound", "fix")); at = F + i - 1; same = len(p) == len(q)
        T.append((k[0], q[at] - p[at], sum(q[at + 1:-1]) - sum(p[at + 1:-1]), np.exp(p[at]), k[2], same))
v = np.array([t[1:4] for t in T], float); print("at the word: median", round(np.median(v[:, 0]), 1), "| after it: median", round(np.median(v[:, 1]), 1), "above 0:", (v[:, 1] > 0).sum(), "above 3:", (v[:, 1] > 3).sum(), "of", len(v), "| chance of the slip word from the left: median", f"{np.median(v[:, 2]):.2%}, below 20%: {(v[:, 2] < .2).sum()}")
r = np.array([t[5] for t in T]); print("replacements only:", r.sum(), "pairs, after it above 0:", (v[r, 1] > 0).sum(), "median", round(np.median(v[r, 1]), 1), "| lost words:", (~r).sum(), "pairs, after it above 0:", (v[~r, 1] > 0).sum())
e = v[:, 2] > .05; print("slips that Muse itself could well have written (chance above 5%):", e.sum(), "gains", [tuple(np.round(x[:2], 1)) for x in v[e]])
