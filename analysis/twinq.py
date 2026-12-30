"""Rival for kill test 8: the same home-made twins, but judged by the direct question ("does it contain a mistake? yes/no") asked about the original and about the twin. usage: twinq.py build|step|read [silent1|fresh1]"""
import json, os, pickle, re, sys, numpy as np
import silent_room as R
SRC = sys.argv[2] if sys.argv[2:] else "silent1"
def before():
    B, Y = {}, {}
    for x in json.load(open(R.N + "analysis/bugs-yes.json", encoding="utf-8"))["score"]:
        g, n, q, s = x["id"].split("|")[:4]
        if s != "line": B[(g, n, q), s] = x["before"]
    for l in open(R.N + "bugs.jsonl", encoding="utf-8"):
        x = json.loads(l); g, n, q, s = x["id"].split("|")[:4]
        if s != "line": Y[(g, n, q), s] = x["low"][0][1]
    return B, Y
if __name__ == "__main__":
    import muse_cpu as M, valid as V, twin as T
    d = pickle.load(open(f"{M.TMP}/{SRC}.pkl", "rb")); T.K = 1; O = T.proposals(M, d); B, Y = before(); Q, G = {}, {}
    for k, s, j, q, i, a, b, ok in O:
        if ok: continue
        ids = [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]]; old, new = ("".join(M.word(x) for x in v) for v in (ids, ids[:i] + [b] + ids[i + 1:])); old, new = (v[:-3] if v.endswith("```") else v for v in (old, new)); t = B[k, s]; assert t.count(old.rstrip("\n")) == 1, k
        Q[k, s] = (G.setdefault(k, len(G)), [200000] * (not t.startswith("<|start|>") or M.encode(t)[0] != 200000) + M.encode(t.replace(old.rstrip("\n"), new.rstrip("\n"))))
    yes = M.encode("Yes")[0]; tr = M.Tree(Q); f = f"{M.TMP}/twinq_{SRC}.pkl"
    if sys.argv[1] == "build":
        k = next(iter(Q)); print(len(tr.tok), "words,", len(Q), "questions | first words", [M.word(x) for x in Q[k][1][:6]], "| last words", [M.word(x) for x in Q[k][1][-12:]]); sys.exit()
    if sys.argv[1] == "step":
        if not os.path.exists(f):
            o = M.run(f"twinq_{SRC}", tr)
            if o is None: sys.exit(3)
            at = [int(tr.path[k][-1]) for k in Q]; ti, tv, w = M.head(o[0][:, at], [[yes]] * len(at)); pickle.dump({k: float(x[0]) for k, x in zip(Q, w)}, open(f, "wb"))
        print("finished"); sys.exit()
    e = pickle.load(open(f, "rb")); S = {"planted": [], "sound": []}; hit = 0
    for k, s, j, q, i, a, b, ok in O:
        D = Y[k, s] - (Y[k, "sound"] if ok else e[k, s]); S[s].append(D); hit += ok and D > 0; print(f"{k[1][-26:]:26} {k[2]:14} {s:8} {M.word(a)!r:>14} -> {M.word(b)!r:14} yes before {np.exp(Y[k, s]):.2f}, after {np.exp(Y[k, 'sound'] if ok else e[k, s]):.2f}  D {D:+.2f} {'RIGHT' if ok else ''}")
    P, U = np.array(S["planted"]), np.array(S["sound"]); print(f"\nquestion about both: sound text kept {(U <= 0).sum()} of {len(U)} | planted repaired exactly {hit} of {len(P)}, changed {(P > 0).sum()} | right decisions {hit + (U <= 0).sum()} of {len(P) + len(U)} | AUC {float(np.mean([(x > U).mean() + .5 * (x == U).mean() for x in P])):.2f}")
