"""Kill test 9, the cut copy on MISSING checks: at every word Muse sees the whole function except the word that is due and the 3 after it. Does it expect a check where one is missing, and is it content where the check exists?
usage: cloze_real.py build|step|read"""
import os, pickle, sys, numpy as np
import silent_room as R, silent_real as S
BIG = 1000000; W = 3; GUARD = (" if", " raise", " assert", " not", " elif")
def material(M):
    P = S.real(M, 17); o = []
    for k, v in P:
        a, b = (M.encode("```python\n" + v[s] + "\n```") for s in ("planted", "sound")); i = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
        if M.word(b[i]) == " if": o.append((k, v))
    return o
def seqs(M, P):
    Q = {}
    for n, (k, v) in enumerate(P):
        for side in ("planted", "sound"):
            a = M.encode(v["sys"]); c = M.encode("```python\n" + v[side] + "\n```"); h = [200000] + a + c + M.encode("\n\n" + S.SEC + "<|eot|><|start|>assistant to=user<|message|>"); Q[k + (side, "cut3")] = (n, h + c, len(h), len([200000] + a))
    return Q
if __name__ == "__main__":
    import muse_cpu as M, cloze as C
    P = material(M); Q = seqs(M, P); f = M.TMP + "/cloze_real.pkl"
    if sys.argv[1] in ("build", "step"):
        tr = M.Tree({k: (g, s) for k, (g, s, _, _) in Q.items()}); C.cut(tr, Q); print(len(tr.tok), "words,", len(P), "pairs", flush=True)
        if sys.argv[1] == "build": sys.exit()
        if not os.path.exists(f):
            o = M.run("cloze_real", tr)
            if o is None: sys.exit(3)
            g_ = [M.encode(x)[0] for x in GUARD]; at, want = [], []
            for k, (g, s, h, h1) in Q.items():
                p = tr.path[k]
                for i in range(h, len(p) - 1): at.append(int(p[i])); want.append([int(tr.tok[p[i + 1]])] + g_)
            ti, tv, w = M.head(o[0][:, at], want, k=8); pickle.dump(dict(Q=Q, path=tr.path, tok=tr.tok, ti=dict(zip(at, ti)), tv=dict(zip(at, tv)), w=dict(zip(at, w))), open(f, "wb"))
        print("finished")
    else:
        import silent_read as Z
        d = pickle.load(open(f, "rb")); F = len(M.encode("```python\n")); E = {"planted": [], "sound": []}; near = 0; r = pickle.load(open(M.TMP + "/real1.pkl", "rb")); G1 = {"planted": [], "sound": []}; near1 = 0
        for k, v in P:
            line = f"{k[1]:10}"; toks = {s: Q[k + (s, "cut3")][1][Q[k + (s, "cut3")][2]:] for s in ("planted", "sound")}; i0 = next(i for i, (x, y) in enumerate(zip(toks["planted"], toks["sound"])) if x != y)
            for s in ("planted", "sound"):
                g, a, h, h1 = d["Q"][k + (s, "cut3")]; p = d["path"][k + (s, "cut3")]; n = len(a) - h; lines = np.cumsum([0] + [M.word(t % BIG).count("\n") for t in toks[s]]); m = []
                for j in range(F, n - 2):      # chance of " if" where the text has another word, against the written word
                    x = d["w"][p[h + j - 1]]
                    if M.word(toks[s][j] % BIG) not in GUARD: m.append((float(x[1] - x[0]), j))
                m.sort(reverse=True); E[s].append(m[0][0]); 
                # the same in the first reading (left side only)
                q = r["path"][k + (s, "fix")]; hr1 = r["Q"][k + (s, "fix")][3]; m1 = []; iff = M.encode(" if")[0]
                for j in range(F, n - 2):
                    x = q[hr1 + j - 1]; pw = float(r["w"][x][r["want"][x].index(int(toks[s][j] % BIG))]); pi = next((float(v_) for t, v_ in zip(r["ti"][x], r["tv"][x]) if int(t) == iff), float(r["tv"][x][-1]))
                    if M.word(toks[s][j] % BIG) not in GUARD: m1.append((pi - pw, j))
                m1.sort(reverse=True); G1[s].append(m1[0][0])
                if s == "planted": ok = abs(lines[m[0][1]] - lines[i0]) <= 1; near += ok; ok1 = abs(lines[m1[0][1]] - lines[i0]) <= 1; near1 += ok1; at0 = next((x for x, j in m if j == i0), None); line += f" at the hole {at0 if at0 is None else round(at0, 1)}, rank {1 + sum(x > (at0 or -99) for x, _ in m)}"
                line += f" | {s}: " + ", ".join(f"{x:+.1f} before {M.word(toks[s][j] % BIG)!r}" for x, j in m[:3])
            print(line)
        for name, e, nn in (("cut copy", E, near), ("first reading", G1, near1)):
            a, b = np.array(e["planted"]), np.array(e["sound"]); print(f"{name}: hole louder {(a > b).sum()} of {len(a)}, AUC {Z.auc(a, b):.2f}, loudest place within a line of the hole {nn} of {len(a)}; medians {np.median(a):+.1f} / {np.median(b):+.1f}")
