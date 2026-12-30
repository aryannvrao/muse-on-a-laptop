"""expectation (first reading) and wish (second reading) together: per word the best other word b by  a*log p1(b)/p1(x) + log p2(b)/p2(x)"""
import pickle, sys, numpy as np
import muse_cpu as M, silent_read as R
def table(d, k):
    g, s, h, h1 = d["Q"][k]; p = d["path"][k]; F = len(M.encode("```python\n")); n = len(s) - h; o = []
    for j in range(F - 1, n - 2):
        a, b = p[h1 + j], p[h + j]; x = int(d["tok"][p[h + j + 1]]); L = []
        for q in (a, b): L.append((float(d["w"][q][d["want"][q].index(x)]), dict(zip(map(int, d["ti"][q]), map(float, d["tv"][q]))), float(d["tv"][q][-1])))
        o.append((x, L))
    return o
def score(T, lam):
    S = []
    for x, ((x1, t1, f1), (x2, t2, f2)) in T:
        best = max(((lam * (t1.get(b, f1) - x1) + (t2.get(b, f2) - x2), b) for b in set(t1) | set(t2) if b != x and b in t2), default=(-99, 0)); S.append(best)
    return S
if __name__ == "__main__":
    for f in sys.argv[1:]:
        d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb")); keys = sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]); T = {k + (s,): table(d, k + (s, "fix")) for k in keys for s in ("planted", "sound")}
        for lam in (0, .25, .5, 1, 2):
            a, b, hit, rep = [], [], 0, 0
            for k in keys:
                A, B = (score(T[k + (s,)], lam) for s in ("planted", "sound")); i = next(i for i, (x, y) in enumerate(zip(T[k + ("planted",)], T[k + ("sound",)])) if x[0] != y[0]); j = max(range(len(A)), key=lambda t: A[t][0]); a.append(A[j][0]); b.append(max(B)[0]); hit += j == i; rep += j == i and A[j][1] == T[k + ("sound",)][i][0]
            a, b = np.array(a), np.array(b); print(f, "weight of the first reading", lam, "| pairs", (a > b).sum(), "of", len(a), "| AUC", round(R.auc(a, b), 2), "| place exact", hit, "| right word there", rep, "| planted", np.round(np.sort(a)[::-1], 1)[:9], "sound", np.round(np.sort(b)[::-1], 1)[:5])
