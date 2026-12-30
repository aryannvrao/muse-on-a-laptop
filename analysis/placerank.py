"""Rank (counted in PLACES) of the right repair when every valid way to read a wish is a proposal of its own, and how many texts the judge has to read. usage: placerank.py silent1 fresh1"""
import pickle, sys, numpy as np
import muse_cpu as M, propose as P
T = []
for f in sys.argv[1:]:
    d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb")); R, n = [], {m: [] for m in (1, 2, 3, 4, 6)}
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
        for s in ("planted", "sound"):
            L = P.proposals(d, k, s, 12); places = list(dict.fromkeys(x[1] for x in L))
            for m in n: n[m].append(sum(x[1] in places[:m] for x in L))
            if s == "planted": R.append(next((places.index(x[1]) + 1 for x in L if x[3]), 99))
    T += R; print(f, "place rank", R, "| texts per function for 1, 2, 3, 4, 6 places:", [round(float(np.mean(n[m])), 1) for m in n])
print("together", len(T), {m: sum(x <= m for x in T) for m in (1, 2, 3, 4, 6, 12)})
