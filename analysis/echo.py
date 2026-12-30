"""Kill test 2, notes with hindsight: a question read twice, then the first copy cut out of the memory. usage: echo.py N step|read"""
import sys, os, re, json, random, pickle, numpy as np
S = "SCRATCH"; NN = os.path.dirname(os.path.abspath(__file__)) + "/../../Night research for smarter Muse/"
src = open(S + "/loop_probe.py", encoding="utf-8").read(); g = {"random": random}; exec(src[src.index("def items"):src.index("def post")], g); items = g["items"]
AGAIN = "\n\nRead the question again:\n\n"
def seqs(M, qs):
    Q = {}; big = 1000000
    for n, (kind, q, a) in enumerate(qs):
        head = [200000] + M.encode("<|start|>system<|message|>Answer with the letter only.<|eot|><|start|>user<|message|>"); one = M.encode(q); two = M.encode(AGAIN + q); end = M.encode("<|eot|><|start|>assistant to=user<|message|>The answer is (")
        Q[n, "once"] = (n, head + one + end); Q[n, "twice"] = (n, head + one + two + end); Q[n, "cut"] = (n, head + one + two + [t + big for t in end])
    return Q, len(head)
def cut(tr, Q, h, qs):
    for n in range(len(qs)):
        p, o = tr.path[n, "cut"], tr.path[n, "once"]; k = next(i for i, (x, y) in enumerate(zip(tr.path[n, "twice"], p)) if x != y); one = next(i for i, (x, y) in enumerate(zip(tr.path[n, "twice"], o)) if x != y); tr.cut(p[k:], p[h:one])
if __name__ == "__main__":
    import muse_cpu as M
    n = int(sys.argv[1]); qs = items(502, 24)[:n]; Q, h = seqs(M, qs); tr = M.Tree(Q); cut(tr, Q, h, qs); print(len(tr.tok), "words", flush=True); f = f"{M.TMP}/echo{n}.pkl"; let = {l: [i for i in range(len(M.TOKS)) if M.TOKS[i].strip("Ġ ") == l] for l in "ABCD"}
    if sys.argv[2] == "step" and not os.path.exists(f):
        o = M.run(f"echo{n}", tr)
        if o is None: sys.exit(3)
        last = [tr.path[k][-1] for k in Q]; allw = sum(let.values(), []); ti, tv, w = M.head(o[0][:, last], [allw] * len(last)); R = {}
        for k, v in zip(Q, w):
            c = 0; P = {}
            for l in "ABCD": P[l] = float(np.exp(v[c:c + len(let[l])]).sum()); c += len(let[l])
            R[k] = P
        pickle.dump(R, open(f, "wb"))
    if sys.argv[2] == "read":
        R = pickle.load(open(f, "rb")); ref = [json.loads(l) for l in open(NN + "loops-and-volume.jsonl", encoding="utf-8")]; e = next(r for r in ref if r["set"] == "search" and r["name"] == "normal"); lp = next(r for r in ref if r["set"] == "search" and r["name"] == "loop 0.7")
        sc = {w: np.array([R[i, w][a] / sum(R[i, w].values()) for i, (_, _, a) in enumerate(qs)]) for w in ("once", "twice", "cut")}; sc["engine"] = np.array(e["scores"][:n]); sc["loop"] = np.array(lp["scores"][:n]); kinds = np.array([q[0] for q in qs])
        for w, v in sc.items(): d = v - sc["once"]; print(f"{w:7} mean {v.mean():.3f} right {(v > .5).sum()} gain {d.mean():+.3f} +- {d.std(ddof=1) / n ** .5:.3f} |", {k: round(float(v[kinds == k].mean()), 3) for k in dict.fromkeys(kinds)})
