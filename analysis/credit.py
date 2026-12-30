"""Hindsight credit: how much does the REST of a text (what comes later) raise or lower the chance of every word? c = ln P(word | left, right; cut copy, w = 3) - ln P(word | left; first reading). Recorded values of tests 1 and 7."""
import pickle, numpy as np
import muse_cpu as M, valid as V
d = pickle.load(open(M.TMP + "/silent1.pkl", "rb")); c = pickle.load(open(M.TMP + "/cloze1.pkl", "rb")); F = len(M.encode("```python\n")); keys = [k for k in dict.fromkeys(k[:3] for k in c["Q"]) if k + ("planted", "cut3") in c["Q"]]
lo = {"planted": [], "sound": []}; at = []; share = []; allc = []
for k in keys:
    ids = {s: [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]] for s in ("planted", "sound")}; i0 = next(i for i, (x, y) in enumerate(zip(ids["planted"], ids["sound"])) if x != y)
    for s in ("planted", "sound"):
        g, a, h, h1 = d["Q"][k + (s, "fix")]; p = d["path"][k + (s, "fix")]; gg, aa, hh, hh1 = c["Q"][k + (s, "cut3")]; q = c["path"][k + (s, "cut3")]; C = []
        for i, w in enumerate(ids[s][:-4]):
            n, m = p[h1 + F + i - 1], q[hh + F + i - 1]; C.append(float(c["w"][m][c["want"][m].index(w)]) - float(d["w"][n][d["want"][n].index(w)]))
        C = np.array(C); o = np.argsort(C); lo[s].append(C.min()); allc += list(C)
        if s == "planted": at.append(int(np.where(o == i0)[0][0]) if i0 < len(C) else 999)
        t = np.sort(np.abs(C))[::-1]; share.append(t[:len(t) // 10].sum() / t.sum())
        if s == "sound": print(f"{k[1][-28:]:28} most credit {[M.word(ids[s][i]) for i in o[::-1][:9]]} | least {[(M.word(ids[s][i]), round(C[i], 1)) for i in o[:4]]}")
allc = np.array(allc); print(f"{len(allc)} words: middle credit {np.median(allc):+.2f}, above +1: {(allc > 1).mean():.0%}, below -1: {(allc < -1).mean():.0%}, the loudest tenth of the words carries {np.mean(share):.0%} of all credit")
print("slip = word with the least credit? rank per text", at, "| least credit, planted against sound: AUC", round(float(np.mean([(x < np.array(lo['sound'])).mean() for x in lo['planted']])), 2))
