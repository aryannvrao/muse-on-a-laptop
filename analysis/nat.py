"""Kill test 11, the pen proposes, a PLAIN reading decides. For the K loudest valid one-word changes (replace, insert or drop a word; one per place) of a function: put the change in, read the changed function plainly
(no question, no rewriting frame). Delta = log chance of the changed text - log chance of the original = (Bayes) log odds of the change given EVERYTHING else in the text, left and right. Accept the largest Delta if it is above 0.
usage: nat.py build|step|read source K"""
import os, pickle, sys, numpy as np
import muse_cpu as M, valid as V, propose as P
SRC, K = sys.argv[2], int(sys.argv[3]); NAME = f"nat_{SRC}_{K}"; F = len(M.encode("```python\n"))
def first(d, k):   # recorded log chances of the first copy: value j belongs to word j+1 of the copy
    g, ids, h, h1 = d["Q"][k]; n = d["path"][k][h1:h1 + len(ids) - h]; return [float(d["w"][x][d["want"][x].index(int(d["tok"][y]))]) for x, y in zip(n[:-1], n[1:])]
if __name__ == "__main__":
    d = pickle.load(open(f"{M.TMP}/{SRC}.pkl", "rb")); f = f"{M.TMP}/{NAME}.pkl"; O, Q, G, J = [], {}, {}, {}
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
        good = [int(x) for x in V.code_ids(d, k + ("sound", "fix"))[0]]
        for s in ("planted", "sound"):
            old = [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]]; g, ids, h, h1 = d["Q"][k + (s, "fix")]; tail = [int(x) for x in ids[h + F + len(old):]]
            for r, (v, i, new, ok, j) in enumerate(P.proposals(d, k, s, K)):
                known = s == "planted" and new == good; O.append((k, s, r, v, i, old, new, bool(ok) and s == "planted", known)); J[k, s, r] = j
                if not known: Q[k, s, r] = (G.setdefault(k, len(G)), ([int(x) for x in ids[:h1 + F]] + new + tail)[:-1])
    if sys.argv[1] in ("build", "step"):
        tr = M.Tree(Q); print(len(tr.tok), "words,", len(Q), "changed texts,", len(O), "proposals, right repair among them in", sum(x[7] for x in O), flush=True)
        if sys.argv[1] == "build": sys.exit()
        if not os.path.exists(f):
            o = M.run(NAME, tr)
            if o is None: sys.exit(3)
            want = {}; span = {(k, s, r): d["Q"][k + (s, "fix")][3] + F + i - 1 for k, s, r, v, i, old, new, ok, known in O if not known}
            for q, a in span.items():
                p = tr.path[q]
                for x, y in zip(p[a:-1], p[a + 1:]):
                    w = want.setdefault(int(x), []); t = int(tr.tok[y]); w.append(t) if t not in w else None
            at = list(want); L = {}
            for z in range(0, len(at), 1500):
                for n, x in zip(at[z:z + 1500], M.head(o[0][:, at[z:z + 1500]], [want[n] for n in at[z:z + 1500]])[2]): L[n] = dict(zip(want[n], map(float, x)))
            pickle.dump({q: [L[int(x)][int(tr.tok[y])] for x, y in zip(tr.path[q][a:-1], tr.path[q][a + 1:])] for q, a in span.items()}, open(f, "wb"))
        print("finished"); sys.exit()
    E = pickle.load(open(f, "rb")); B = {}; false_, right = [], []; show = lambda t: "".join(M.word(x) for x in t)
    for k, s, r, v, i, old, new, ok, known in O:
        lo = first(d, k + (s, "fix")); at = F + i - 1       # lo[at] = chance of the word at the place of change; the tree leaves out the last word of the copy
        D = sum(first(d, k + ("sound", "fix"))[:-1]) - sum(lo[:-1]) if known else sum(E[k, s, r]) - sum(lo[at:-1])
        (right if ok else false_).append((D, s, r, J[k, s, r])); B.setdefault((k, s), []).append((D, ok, r)); n = 0
        while n < min(len(old), len(new)) - i and old[-1 - n] == new[-1 - n]: n += 1
        print(f"{k[1][-26:]:26} {k[2]:14} {s:8} {r} {show(old[i:len(old) - n])!r:>14} -> {show(new[i:len(new) - n])!r:16} wish {v:+5.1f}  Delta {D:+7.1f} {'RIGHT' if ok else ''}")
    A = B
    for rule in ("one way per place (rule of 21:21)", "all valid ways"):
        B = {}
        for (k, s), v in A.items(): B[k, s] = [(D, ok) for D, ok, r in v if rule == "all valid ways" or J[k, s, r] == 0]
        F_ = [(D, s, r) for D, s, r, j in false_ if rule == "all valid ways" or j == 0]; R_ = [x for x in right if rule == "all valid ways" or x[3] == 0]; print("RULE:", rule)
        P_ = [max(v) for (k, s), v in B.items() if s == "planted"]; S = np.array([max(v)[0] for (k, s), v in B.items() if s == "sound"]); fs = [D for D, s, r in F_ if s == "sound"]
        for th in (0, 3, 5, 7): print(f"border {th}: planted {len(P_)}: exactly repaired {sum(ok and D > th for D, ok in P_)}, changed elsewhere {sum(not ok and D > th for D, ok in P_)} | sound {len(S)}: untouched {(S <= th).sum()} | false proposals accepted in sound functions {sum(D > th for D in fs)} of {len(fs)}")
        a = np.array([D for D, _ in P_]); print("AUC planted against sound", round(float(np.mean([(x > S).mean() + .5 * (x == S).mean() for x in a])), 2), "| right against false changes", round(float(np.mean([(x[0] > np.array([y[0] for y in F_])).mean() for x in R_])), 3))
