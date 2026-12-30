"""Kill test 10, over-correct on purpose and take back: ALL of the m loudest valid one-word changes (different places, even very faint ones) are put into the text at once. The over-corrected twin is read once.
Per change: D = wish to make it (read in the original) - wish to take it back (read in the twin). Keep it if D > 0. Two readings for everything, whatever m is. usage: overdo.py build|step|read [silent1|fresh1] [m]"""
import os, pickle, sys, numpy as np
import silent_room as R
SRC = sys.argv[2] if sys.argv[2:] else "silent1"; m = int(sys.argv[3]) if sys.argv[3:] else 5
def plan(M, V, d):
    P = {}
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
        ids = {s: [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]] for s in ("planted", "sound")}; i0 = next(i for i, (x, y) in enumerate(zip(ids["planted"], ids["sound"])) if x != y)
        for s in ("planted", "sound"):
            seen, L = set(), []
            for q, i, a, b in V.repairs(d, k + (s, "fix"), 1e-7):
                if i not in seen and len(L) < m: seen.add(i); L.append((q, i, a, b, s == "planted" and i == i0 and b == ids["sound"][i0]))
            base = V.tree(ids[s])
            while L:
                new = list(ids[s])
                for q, i, a, b, ok in L: new[i] = b
                t = V.tree(new)
                if t and t != base: break
                L.pop()
            P[k, s] = L
    return P
def seqs(M, d, P):
    F = len(M.encode("```python\n")); Q, G = {}, {}
    for (k, s), L in P.items():
        g, ids, h, h1 = d["Q"][k + (s, "fix")]; t = [int(x) for x in ids]; 
        for q, i, a, b, ok in L: assert t[h1 + F + i] == a and t[h + F + i] == a; t[h1 + F + i] = b; t[h + F + i] = b
        Q[k, s] = (G.setdefault(k, len(G)), t[:h + F + max(i for _, i, _, _, _ in L)])
    return Q
if __name__ == "__main__":
    import muse_cpu as M, valid as V
    d = pickle.load(open(f"{M.TMP}/{SRC}.pkl", "rb")); f = f"{M.TMP}/overdo_{SRC}.pkl"; P = plan(M, V, d); Q = seqs(M, d, P); F = len(M.encode("```python\n"))
    if sys.argv[1] in ("build", "step"):
        tr = M.Tree(Q); print(len(tr.tok), "words,", len(Q), "over-corrected texts,", sum(map(len, P.values())), "changes,", "right repair among them in", sum(any(x[4] for x in L) for (k, s), L in P.items() if s == "planted"), "of", len(P) // 2, flush=True)
        if sys.argv[1] == "build": sys.exit()
        if not os.path.exists(f):
            o = M.run(f"overdo_{SRC}", tr)
            if o is None: sys.exit(3)
            at, want, name = [], [], []
            for (k, s), L in P.items():
                h = d["Q"][k + (s, "fix")][2]
                for q, i, a, b, ok in L: at.append(int(tr.path[k, s][h + F + i - 1])); want.append([a, b]); name.append((k, s, i))
            ti, tv, w = M.head(o[0][:, at], want); pickle.dump({n: (float(x[0]), float(x[1])) for n, x in zip(name, w)}, open(f, "wb"))
        print("finished"); sys.exit()
    e = pickle.load(open(f, "rb")); Z = {"planted": [], "sound": []}; false_ = []; right = []; hits = 0
    for (k, s), L in P.items():
        h = d["Q"][k + (s, "fix")][2]; path = d["path"][k + (s, "fix")]; line = f"{k[1][-26:]:26} {k[2]:14} {s:8}"; best = -99
        for q, i, a, b, ok in L:
            x = path[h + F + i - 1]; u = float(np.log(q)) - float(d["w"][x][d["want"][x].index(a)]); la, lb = e[k, s, i]; D = u - (la - lb); (right if ok else false_).append((D, s)); best = max(best, D); line += f" | {M.word(a)!r}->{M.word(b)!r} there {u:+.1f} back {la - lb:+.1f} D {D:+.1f}{' <<RIGHT' if ok else ''}"
        Z[s].append(best); print(line)
    a, b = np.array(Z["planted"]), np.array(Z["sound"]); fs = [x for x, s in false_ if s == "sound"]; fp = [x for x, s in false_ if s == "planted"]; r = [x for x, s in right]
    print(f"\nright repairs kept {sum(x > 0 for x in r)} of {len(r)} | false changes kept: in sound functions {sum(x > 0 for x in fs)} of {len(fs)}, in planted ones {sum(x > 0 for x in fp)} of {len(fp)} | sound functions left untouched {(b <= 0).sum()} of {len(b)} | AUC of the best D {float(np.mean([(x > b).mean() + .5 * (x == b).mean() for x in a])):.2f}; right against false changes {float(np.mean([(x > np.array(fs + fp)).mean() for x in r])):.2f}")
    print("D of right repairs", np.round(sorted(r), 1), "\nD of false changes in sound functions, the ten largest", np.round(sorted(fs)[::-1][:10], 1))
