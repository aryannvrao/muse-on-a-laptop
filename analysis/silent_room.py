"""Kill test 1, the silent room: feed Muse its own copy of a function and listen where it wants to write something else. usage: silent_room.py build|step|read"""
import json, re, sys, os, pickle, numpy as np
N = os.path.dirname(os.path.abspath(__file__)) + "/../../Night research for smarter Muse/"
FIX = "Write this function again. If it contains a mistake, correct the mistake; otherwise leave it exactly as it is."
SAME = "Write this function again exactly as it is, character by character."
def pairs():
    P = {}
    for x in json.load(open(N + "analysis/bugs-yes.json", encoding="utf-8"))["score"]:
        g, n, q, s = x["id"].split("|")[:4]
        if s != "line": P.setdefault((g, n, q), {})[s] = re.search(r"```python\n(.*?)\n```", x["before"], re.S)[1]; P[g, n, q]["sys"] = x["before"].split("Does the following")[0]
    return sorted(P.items(), key=lambda t: len(t[1]["sound"]))
def seqs(M, items, frames):
    Q = {}
    for n, (k, v) in enumerate(items):
        for side in ("planted", "sound"):
            a = M.encode(v["sys"]); c = M.encode("```python\n" + v[side] + "\n```"); head = [200000] + a + c
            for f, ask in frames.items():
                if f == "same" and n >= 5: continue   # control frame only for the shortest
                h = head + M.encode("\n\n" + ask + "<|eot|><|start|>assistant to=user<|message|>"); Q[k + (side, f)] = (n, h + c, len(h), len([200000] + a))
    return Q
if __name__ == "__main__":
    import muse_cpu as M
    P = pairs()[:14]; Q = seqs(M, P, dict(fix=FIX, same=SAME)); tr = M.Tree({k: (g, s) for k, (g, s, _, _) in Q.items()}); print(len(tr.tok), "words", flush=True)
    if sys.argv[1] == "build": sys.exit()
    f = M.TMP + "/silent1.pkl"
    if not os.path.exists(f):
        o = M.run("silent1", tr)
        if o is None: sys.exit(3)
        X, rec = o; want = [[] for _ in tr.tok]
        for k, (g, s, h, h1) in Q.items():
            p = tr.path[k]
            for i in range(h1, len(p) - 1): want[p[i]].append(int(tr.tok[p[i + 1]]))
        ti, tv, w = M.head(X, want); pickle.dump(dict(Q=Q, ti=ti, tv=tv, w=w, want=want, path=tr.path, tok=tr.tok, rec=rec), open(f, "wb"))
    print("finished")
