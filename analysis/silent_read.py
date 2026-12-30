"""Evaluation of kill test 1. S of a text = largest wish to write something else, log(1-p) - log p, over the code words of the second copy. usage: silent_read.py [file.pkl]"""
import sys, pickle, json, os, difflib, numpy as np
import muse_cpu as M, silent_room as R
N = R.N
def odds(l): p = np.exp(np.minimum(l, -1e-7)); return np.log1p(-p) - l
def auc(a, b): a, b = np.array(a), np.array(b); return float(np.mean([(x > b).mean() + .5 * (x == b).mean() for x in a]))
def words(d, k, second=True):   # code words only: list of (word id, odds of "something else", three best alternatives)
    g, s, h, h1 = d["Q"][k]; p = d["path"][k]; tok = d["tok"]; o = []
    st = h if second else h1; F = M.encode("```python\n"); n = len(s) - h
    for i in range(st + len(F) - 1, st + n - 2):
        lp = d["w"][p[i]][d["want"][p[i]].index(int(tok[p[i + 1]]))]; o.append((int(tok[p[i + 1]]), float(odds(lp)), [(M.word(int(t)), round(float(np.exp(v)), 3)) for t, v in zip(d["ti"][p[i]][:3], d["tv"][p[i]][:3])]))
    return o
def spot(a, b):   # first word that differs between planted and sound text
    a, b = [x[0] for x in a], [x[0] for x in b]; i = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y); return i, b[i]
def line_of(w, i): return "".join(M.word(x[0]) for x in w[:i]).count("\n") + 1
if __name__ == "__main__":
    d = pickle.load(open(sys.argv[1] if len(sys.argv) > 1 else M.TMP + "/silent1.pkl", "rb")); ask = {}
    for l in open(N + "bugs.jsonl", encoding="utf-8"):
        x = json.loads(l); g, n, q, s = x["id"].split("|")[:4]
        if s != "line": ask[g, n, q, s] = x["low"][0][1]
    for l in open(N + "thermo.jsonl", encoding="utf-8"):
        x = json.loads(l); n, s, q = x["id"].split("|")[:3]
        if q == "Yes": ask["real", n, "real", "planted" if s == "flawed" else s] = x["low"][0][1]
    keys = sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0])
    for f in sorted({k[-1] for k in d["Q"]}):
        for second in (True, False):
            S = {"planted": [], "sound": []}; D = {"planted": [], "sound": []}; hit = rep = top3 = n = 0; print(f"\n=== frame {f}, {'second' if second else 'first'} copy")
            for k in keys:
                if k + ("planted", f) not in d["Q"]: continue
                A, B = (words(d, k + (s, f), second) for s in ("planted", "sound")); i, right = spot(A, B); n += 1; r = {}
                for s, w in (("planted", A), ("sound", B)):
                    v = [x[1] for x in w]; j = int(np.argmax(v)); r[s] = (v[j], j, w); S[s].append(v[j]); D[s].append(ask[k + (s,)])
                v, j, w = r["planted"]; ok = line_of(w, j) == line_of(w, i); hit += ok; alt = w[i][2]; r1 = alt[0][0] == M.word(right) and w[i][0] != right; r2 = M.word(right) in [a for a, _ in alt[:3]]; rep += r1; top3 += r2
                rank = 1 + sum(x[1] > w[i][1] for x in w)
                print(f"{k[1][-28:]:28} {k[2]:14} planted {v:6.2f} sound {r['sound'][0]:6.2f} {'+' if v > r['sound'][0] else '-'} | at slip {w[i][1]:6.2f} rank {rank}/{len(w)} | same place sound {B[i][1]:6.2f} | wrote {M.word(w[i][0])!r} right {M.word(right)!r} | {alt} | peak sound {M.word(r['sound'][2][r['sound'][1]][0])!r}->{r['sound'][2][r['sound'][1]][2][:2]}")
            a, b = np.array(S["planted"]), np.array(S["sound"]); print(f"planted higher {int((a > b).sum())} of {n} | AUC {auc(a, b):.2f} | peak on the planted line {hit} of {n} | right word first {rep}, in the best three {top3} of {n} || direct question: planted higher {sum(x > y for x, y in zip(D['planted'], D['sound']))} of {n}, AUC {auc(D['planted'], D['sound']):.2f}")
