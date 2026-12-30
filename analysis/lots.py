"""How faithful is Muse's copying when words are drawn by lot (daily work: temperature 1.0, llama.cpp defaults top_k 40, top_p .95, min_p .05) instead of always taking the likeliest word? From the recorded pen readings: the text is fed as its own rewriting ("If it contains a mistake, correct the mistake; otherwise leave it exactly as it is.").
At every word: chance that the drawn word is not the word of the text, given that everything before was copied rightly. Sum over a text = expected number of changes (first ones; what follows a change is not known)."""
import pickle, sys, numpy as np
import muse_cpu as M, pen as X
def draw(own, alts, T, top_p=.95, min_p=.05):      # chance of leaving the text at this word. own = ln chance of the fed word, alts = ln chances of the best words (fed word included if among them)
    L = sorted(alts, reverse=True); L = [x for x in L if x > -50]; p = np.exp(np.array(L)); keep = [i for i in range(len(p)) if i == 0 or (p[:i].sum() < top_p and p[i] >= min_p * p[0])] if top_p < 1 else list(range(len(p)))
    if T == 0: return float(own < L[0] - 1e-9)
    q = np.exp(np.array([L[i] for i in keep]) / T); inside = [i for i in keep if abs(L[i] - own) < 1e-9]
    return 1. if not inside else float(1 - q[keep.index(inside[0])] / q.sum())
for src in ("silent1", "fresh1"):
    d = pickle.load(open(f"{M.TMP}/{src}.pkl", "rb"))
    for side in ("sound", "planted"):
        R = {s: [] for s in ("lots", "lots, no cut", "half", "zero")}; n = 0; per = []
        for k in d["Q"]:
            if k[3] != side or k[4] != "fix": continue
            g, s, h, h1 = d["Q"][k]; p = d["path"][k]; F = len(M.encode("```python\n")); N = len(s) - h; e = {x: 0. for x in R}
            for i in range(h + F - 1, h + N - 2):
                own = d["w"][p[i]][d["want"][p[i]].index(int(d["tok"][p[i + 1]]))]; own = float(own); a = [float(v) for v in d["tv"][p[i]]]; a = a if any(abs(x - own) < 1e-6 for x in a) else a + [own]; j = int(np.argmin([abs(x - own) for x in a])); own = a[j]; n += 1
                e["lots"] += draw(own, a, 1.); e["lots, no cut"] += 1 - np.exp(min(0, own)); e["half"] += draw(own, a, .5); e["zero"] += draw(own, a, 0)
            [R[x].append(e[x]) for x in R]
        print(f"{src:8} {side:8} {len(R['lots'])} functions, {n} words |", " | ".join(f"{x}: {sum(v):.2f} changes = {1000 * sum(v) / n:.1f} per 1,000 words, functions left whole {np.mean(np.exp(-np.array(v))):.0%}" for x, v in R.items()))
