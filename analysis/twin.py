"""Kill test 8, home-made twins: Muse is bad at judging ONE text and good at comparing TWO. So let the silent room propose the best valid one-word changes of a text, put each one in, read again and weigh both ways:
D = log p(b)/p(a) read in the original  -  log p(a)/p(b) read in the twin.  D > 0: the changed text is better. usage: twin.py build|step|read [source: silent1|fresh1] [number of proposals]"""
import os, pickle, sys, numpy as np
import silent_room as R
SRC = sys.argv[2] if sys.argv[2:] else "silent1"; K = int(sys.argv[3]) if sys.argv[3:] else 1
def proposals(M, d):
    import valid as V
    o = []
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
        ids = {s: V.code_ids(d, k + (s, "fix"))[0] for s in ("planted", "sound")}; i0 = next(i for i, (x, y) in enumerate(zip(ids["planted"], ids["sound"])) if x != y)
        for s in ("planted", "sound"):
            r = V.repairs(d, k + (s, "fix"), 1e-7)[:K]
            for j, (q, i, a, b) in enumerate(r): o.append((k, s, j, q, i, a, b, s == "planted" and i == i0 and b == int(ids["sound"][i0])))
    return o
def seqs(M, d, O):
    F = len(M.encode("```python\n")); Q = {}; G = {}
    for k, s, j, q, i, a, b, ok in O:
        g, ids, h, h1 = d["Q"][k + (s, "fix")]
        if ok: continue            # the twin is the sound function itself: already read
        t = list(ids[:h]); p1, p2 = h1 + F + i, h + F + i; assert t[p1] == a and ids[p2] == a, (t[p1], a, ids[p2]); t[p1] = b; Q[k + (s, j)] = (G.setdefault(k, len(G)), t + list(ids[h:p2]))
    return Q
if __name__ == "__main__":
    import muse_cpu as M
    d = pickle.load(open(f"{M.TMP}/{SRC}.pkl", "rb")); O = proposals(M, d); Q = seqs(M, d, O); tr = M.Tree(Q); f = f"{M.TMP}/twin_{SRC}.pkl"
    if sys.argv[1] == "build":
        print(len(tr.tok), "words,", len(Q), "twins")
        for k, s, j, q, i, a, b, ok in O: print(f"{k[1][-28:]:28} {k[2]:14} {s:8} {j} {q:.5f} {M.word(a)!r} -> {M.word(b)!r} {'RIGHT' if ok else ''}")
        sys.exit()
    if sys.argv[1] == "step":
        if not os.path.exists(f):
            o = M.run(f"twin_{SRC}", tr)
            if o is None: sys.exit(3)
            X, rec = o; at = [int(tr.path[k + (s, j)][-1]) for k, s, j, q, i, a, b, ok in O if not ok]; want = [[a, b] for k, s, j, q, i, a, b, ok in O if not ok]; ti, tv, w = M.head(X[:, at], want); nat = {}
            for x, (k, s, j) in enumerate(k3 for k3 in ((k, s, j) for k, s, j, q, i, a, b, ok in O if not ok)):     # rival: how natural is the changed text in a first reading (sum of log chances)
                g, ids, h, h1 = d["Q"][k + (s, "fix")]; n = tr.path[k + (s, j)][h1:h1 + len(ids) - h]; nat[k, s, j] = float(sum(v[0] for v in M.head(X[:, n[:-1]], [[int(tr.tok[y])] for y in n[1:]])[2]))
            pickle.dump(dict(O=O, ti=ti, tv=tv, w=w, nat=nat), open(f, "wb"))
        print("finished"); sys.exit()
    e = pickle.load(open(f, "rb")); O = e["O"]; r = iter(e["w"]); best = {}
    for k, s, j, q, i, a, b, ok in O:
        n = d["path"][k + (s, "fix")]; h = d["Q"][k + (s, "fix")][2]; F = len(M.encode("```python\n")); x = n[h + F + i - 1]; pa = float(d["w"][x][d["want"][x].index(a)]); pb = next(float(v) for t, v in zip(d["ti"][x], d["tv"][x]) if int(t) == b)
        if ok:   # the twin is the sound text: read from the recorded sound reading
            n = d["path"][k + ("sound", "fix")]; h = d["Q"][k + ("sound", "fix")][2]; x = n[h + F + i - 1]; qb = float(d["w"][x][d["want"][x].index(b)]); qa = next((float(v) for t, v in zip(d["ti"][x], d["tv"][x]) if int(t) == a), float(d["tv"][x][-1])); w = d["want"][x]; qa = float(d["w"][x][w.index(a)]) if a in w else qa
        else: qa, qb = map(float, next(r)[:2])
        D = (pb - pa) - (qa - qb); print(f"{k[1][-26:]:26} {k[2]:14} {s:8} {j} {M.word(a)!r:>14} -> {M.word(b)!r:14} wish {pb - pa:+6.2f}, back {qa - qb:+6.2f}, D {D:+6.2f} {'RIGHT' if ok else ''}")
        if D > best.get((k, s), (-99,))[0]: best[k, s] = (D, ok)
    P = np.array([v[0] for (k, s), v in best.items() if s == "planted"]); S = np.array([v[0] for (k, s), v in best.items() if s == "sound"])
    ok = sum(v[1] and v[0] > 0 for (k, s), v in best.items() if s == "planted"); A = float(np.mean([(x > S).mean() + .5 * (x == S).mean() for x in P]))
    NA = {}      # rival: naturalness in the first reading, changed text minus original
    for k, s, j, q, i, a, b, ok_ in O:
        def own(side): g, ids, h, h1 = d["Q"][k + (side, "fix")]; n = d["path"][k + (side, "fix")][h1:h1 + len(ids) - h]; return float(sum(d["w"][x][d["want"][x].index(int(d["tok"][y]))] for x, y in zip(n[:-1], n[1:])))
        v = (own("sound") if ok_ else e["nat"][k, s, j]) - own(s); NA.setdefault((k, s), []).append((v, ok_)); print(f"naturalness {v:+7.1f}  {k[1][-26:]:26} {s:8} {M.word(a)!r} -> {M.word(b)!r} {'RIGHT' if ok_ else ''}")
    np_, ns = [np.array([max(v)[0] for (k, s), v in NA.items() if s == z]) for z in ("planted", "sound")]; rr = sum(max(v)[0] > 0 and max(v)[1] for (k, s), v in NA.items() if s == "planted")
    print(f"\nrival, first reading (naturalness): sound text kept {(ns <= 0).sum()} of {len(ns)}, planted text changed {(np_ > 0).sum()} of {len(np_)}, exactly right {rr}, right decisions {rr + (ns <= 0).sum()} of {len(ns) + len(np_)}, AUC {float(np.mean([(x > ns).mean() + .5 * (x == ns).mean() for x in np_])):.2f}")
    print(f"\nsound text kept: {(S <= 0).sum()} of {len(S)} | planted mistake repaired exactly: {ok} of {len(P)}, changed elsewhere: {(P > 0).sum() - ok}, left: {(P <= 0).sum()} | right decisions {ok + (S <= 0).sum()} of {len(P) + len(S)} | AUC of D {A:.2f}")
