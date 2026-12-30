"""True pairs: how much more natural is the sound version, code of this lab (never in a training set) against the famous standard library?"""
import sys; sys.argv = ["nat.py", "read", "silent1", "1"]
import pickle, numpy as np, muse_cpu as M, propose as P
from nat import first
O = {}
for f in ("silent1", "fresh1"):
    d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb"))
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
        D = sum(first(d, k + ("sound", "fix"))[:-1]) - sum(first(d, k + ("planted", "fix"))[:-1]); n = len(d["Q"][k + ("sound", "fix")][1]) - d["Q"][k + ("sound", "fix")][2]; m = -np.mean(first(d, k + ("sound", "fix"))[:-1])
        L = P.proposals(d, k, "planted", 12); pl = list(dict.fromkeys(x[1] for x in L)); r = next((pl.index(x[1]) + 1 for x in L if x[3]), 99); O.setdefault(k[0], []).append((D, m, r)); print(f"{f} {k[0]:8} {k[1][-34:]:34} {k[2]:14} gain of the sound version {D:+6.1f} | surprise per word {m:.2f} | pen rank {r}")
for g, v in O.items(): v = np.array(v); print(f"{g}: {len(v)} pairs, sound version more natural {(v[:, 0] > 0).sum()}, above 3 nats {(v[:, 0] > 3).sum()}, median gain {np.median(v[:, 0]):.1f}, surprise per word {v[:, 1].mean():.2f}, right repair at the loudest place {(v[:, 2] == 1).sum()}")
