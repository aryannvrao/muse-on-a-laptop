"""How good is the pen as a PROPOSER compared with a first reading? Rank of the right one-word repair (replace, insert or drop a word) among all valid ones, one per place. usage: propose.py silent1 [fresh1]"""
import pickle, sys, numpy as np
import muse_cpu as M, valid as V
F = len(M.encode("```python\n"))
def edits(ids, i, b): return [ids[:i] + [b] + ids[i + 1:], ids[:i] + [b] + ids[i:]] + ([ids[:i] + ids[i + 1:]] if i + 1 < len(ids) and ids[i + 1] == b else [])
def ranking(d, k, s, copy, most=12):     # [(log odds, place, new word list, right?)] loudest valid change per place
    ids = [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]]; good = [int(x) for x in V.code_ids(d, k + ("sound", "fix"))[0]]; g, a, h, h1 = d["Q"][k + (s, "fix")]; p = d["path"][k + (s, "fix")]; base = V.tree(ids); goal = V.tree(good); C = []
    for i, w in enumerate(ids):
        n = p[(h if copy == "pen" else h1) + F + i - 1]; o = float(d["w"][n][d["want"][n].index(w)])
        C += [(float(v) - o, i, int(b)) for b, v in zip(d["ti"][n], d["tv"][n]) if int(b) != w]
    L, seen = [], set()
    for v, i, b in sorted(C, reverse=True):
        if i in seen: continue
        for new in edits(ids, i, b):
            t = V.tree(new)
            if t and t != base: seen.add(i); L.append((v, i, new, t == goal)); break
        if len(L) >= most: break
    return L
def proposals(d, k, s, most, copy="pen"):     # like ranking, but a wish that can be read in several valid ways (instead of the word, before the word, or dropping the word) gives one proposal per way; j = 0 is the way that ranking takes
    ids = [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]]; good = [int(x) for x in V.code_ids(d, k + ("sound", "fix"))[0]]; g, a, h, h1 = d["Q"][k + (s, "fix")]; p = d["path"][k + (s, "fix")]; base = V.tree(ids); goal = V.tree(good); C = []
    for i, w in enumerate(ids):
        n = p[(h if copy == "pen" else h1) + F + i - 1]; o = float(d["w"][n][d["want"][n].index(w)]); C += [(float(v) - o, i, int(b)) for b, v in zip(d["ti"][n], d["tv"][n]) if int(b) != w]
    L, seen = [], set()
    for v, i, b in sorted(C, reverse=True):
        if i in seen: continue
        got = []
        for new in edits(ids, i, b):
            t = V.tree(new)
            if t and t != base and all(t != x[0] for x in got): got.append((t, new))
        if got: seen.add(i); L += [(v, i, new, t == goal, j) for j, (t, new) in enumerate(got)]
        if len(seen) >= most: break
    return L
if __name__ == "__main__":
    for f in sys.argv[1:]:
        d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb")); R = {"pen": [], "first": []}
        for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
            for c in R: R[c].append(next((r + 1 for r, x in enumerate(ranking(d, k, "planted", c)) if x[3]), 99))
        for c, r in R.items(): print(f"{f} {c:6} rank of the right repair {r} | first {sum(x == 1 for x in r)}, among 2: {sum(x <= 2 for x in r)}, among 4: {sum(x <= 4 for x in r)}, among 8: {sum(x <= 8 for x in r)}, among 12: {sum(x <= 12 for x in r)} of {len(r)}")
