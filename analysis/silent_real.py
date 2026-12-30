"""Kill test 3, the silent room on REAL flaws: functions of Python's library with and without the check that was added because of a real security hole. usage: silent_real.py build|step"""
import json, re, sys, os, pickle
import silent_room as R
SEC = "Write this function again. If it has a security hole, close it; otherwise leave it exactly as it is."
def real(M, n):
    Q = {}
    for x in json.load(open(R.N + "analysis/thermo-yes.json", encoding="utf-8"))["score"]:
        k, s = x["id"].split("|")[:2]; m = re.search(r"```python\n(.*?)\n```", x["before"], re.S)
        if m and s in ("flawed", "sound"): Q.setdefault(k, {})["planted" if s == "flawed" else "sound"] = m[1]; Q[k]["sys"] = x["before"].split("Does the following")[0]
    return [(("real", k, "real"), v) for k, v in sorted(Q.items(), key=lambda t: len(M.encode(t[1]["sound"])))][:n]
def go(M, job, P, frames):
    Q = R.seqs(M, P, frames); tr = M.Tree({k: (g, s) for k, (g, s, _, _) in Q.items()}); print(len(tr.tok), "words", flush=True)
    if sys.argv[1] == "build": return
    f = f"{M.TMP}/{job}.pkl"
    if not os.path.exists(f):
        o = M.run(job, tr)
        if o is None: sys.exit(3)
        X, rec = o; want = [[] for _ in tr.tok]
        for k, (g, s, h, h1) in Q.items():
            p = tr.path[k]
            for i in range(h1, len(p) - 1): want[p[i]].append(int(tr.tok[p[i + 1]]))
        at = [i for i, w in enumerate(want) if w]; ti, tv, w = M.head(X[:, at], [want[i] for i in at]); T, V, W = {}, {}, {}
        for j, i in enumerate(at): T[i], V[i], W[i] = ti[j], tv[j], w[j]
        pickle.dump(dict(Q=Q, ti=T, tv=V, w=W, want=want, path=tr.path, tok=tr.tok, rec=rec), open(f, "wb"))
    print("finished")
if __name__ == "__main__":
    import muse_cpu as M
    go(M, "real1", real(M, 17), dict(fix=SEC))
