"""Kill test 7, the cut copy: the text is read twice, but at every word of the second copy exactly the word that is due (and w words after it) is cut out of the first copy.
So every word is judged from everything else in the text, left and right, for ALL words in ONE reading. usage: cloze.py build|step|read"""
import os, pickle, random, sys, numpy as np
import silent_room as R
BIG = 1000000; WS = (0, 1, 3)
LEAK = ["port = 8417\nretry = 392\nseed = 60518\nlimit = 7731\nwidth = 264\nkey = 'qzv7m'\ncode = 'x91kt'\nsize = 5083\nstep = 47\n", "The box with number 5521 stands in room 384. Mira paid 2,713 euros for it on the 19th. The lock opens with 9046, and the label says KRV-638. Call extension 772 before 16:35.\n"]
def seqs(M, items):
    Q = {}
    for n, (k, v) in enumerate(items):
        for side in v:
            if side == "sys": continue
            a = M.encode(v["sys"]); c = M.encode("```python\n" + v[side] + "\n```"); h = [200000] + a + c + M.encode("\n\n" + R.FIX + "<|eot|><|start|>assistant to=user<|message|>")
            for i, w in enumerate(WS): Q[k + (side, f"cut{w}")] = (n, h + [t + BIG * (i + 1) for t in c], len(h), len([200000] + a))
    return Q
def cut(tr, Q):
    for k, (g, s, h, h1) in Q.items():
        p = tr.path[k]; w = int(k[-1][3:]); n = len(s) - h
        for j in range(-1, n - 1):      # the node that predicts word j+1 of the second copy
            tr.cut([p[h + j]], p[h1 + j + 1:h1 + min(n, j + 2 + w)])
def material():
    P = R.pairs()[:8]; return P + [(("leak", str(i), "leak"), dict(sys=P[0][1]["sys"], sound=t.rstrip("\n"))) for i, t in enumerate(LEAK)]
if __name__ == "__main__":
    import muse_cpu as M
    Q = seqs(M, material()); f = M.TMP + "/cloze1.pkl"
    if sys.argv[1] in ("build", "step"):
        tr = M.Tree({k: (g, s) for k, (g, s, _, _) in Q.items()}); cut(tr, Q); print(len(tr.tok), "words", flush=True)
        if sys.argv[1] == "build":
            k = list(Q)[1]; p = tr.path[k]; g, s, h, h1 = Q[k]; b = next(i for i, (o, _) in enumerate(tr.blocks) if p[-1] in o); o, see = tr.blocks[b]; j = 20; r = list(o).index(p[h + j]); hid = [M.word(int(tr.tok[x])) for x, m in zip(see, tr.mask[b][r]) if not m and x in set(p[h1:h])]; print(k, "node", M.word(int(tr.tok[p[h + j]])), "predicts", M.word(int(tr.tok[p[h + j + 1]])), "hidden:", hid); sys.exit()
        if not os.path.exists(f):
            o = M.run("cloze1", tr)
            if o is None: sys.exit(3)
            X, rec = o; want = [[] for _ in tr.tok]
            for k, (g, s, h, h1) in Q.items():
                p = tr.path[k]; T = [x % BIG for x in s[h:]]
                for i in range(h, len(p) - 1): want[p[i]].append(int(tr.tok[p[i + 1]]))
            at = [i for i, w in enumerate(want) if w]
            for (kk, v) in material():      # at the slip: the chances of both words
                if "planted" not in v: continue
                for w in WS:
                    a, b = Q[kk + ("planted", f"cut{w}")], Q[kk + ("sound", f"cut{w}")]; A, B = a[1][a[2]:], b[1][b[2]:]; i = next(i for i, (x, y) in enumerate(zip(A, B)) if x != y)
                    for q, z in ((a, "planted"), (b, "sound")): want[tr.path[kk + (z, f"cut{w}")][q[2] + i - 1]] += [int(A[i] % BIG), int(B[i] % BIG)]
            ti, tv, w = M.head(X[:, at], [want[i] for i in at], k=8); pickle.dump(dict(Q=Q, ti=dict(zip(at, ti)), tv=dict(zip(at, tv)), w=dict(zip(at, w)), want=want, path=tr.path, tok=tr.tok, rec=rec), open(f, "wb"))
        print("finished")
    else:
        d = pickle.load(open(f, "rb"))
        for w in WS:
            print(f"\n=== cut of the word itself and {w} more")
            for i in range(len(LEAK)):
                k = ("leak", str(i), "leak", "sound", f"cut{w}"); g, s, h, h1 = d["Q"][k]; p = d["path"][k]; o = []
                for x in range(h + 3, len(s) - 3):
                    t = M.word(int(d["tok"][p[x + 1]]))
                    if any(c.isdigit() for c in t): o.append((t, round(float(np.exp(d["w"][p[x]][0])), 3)))
                print("leak", i, o, "median", np.median([q for _, q in o]))
            for k, v in material():
                if "planted" not in v: continue
                A, B = (d["Q"][k + (z, f"cut{w}")] for z in ("planted", "sound")); a, b = A[1][A[2]:], B[1][B[2]:]; i = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y); out = []
                for q, z in ((A, "planted"), (B, "sound")): n = d["path"][k + (z, f"cut{w}")][q[2] + i - 1]; pw, pr = np.exp(d["w"][n][-2:]); out.append(f"{z}: wrong {pw:.3f} right {pr:.3f}" + (" OK " if pr > pw else " -- "))
                print(f"{k[1][-26:]:26} {k[2]:14} {M.word(a[i] % BIG)!r}/{M.word(b[i] % BIG)!r} | " + " | ".join(out))
