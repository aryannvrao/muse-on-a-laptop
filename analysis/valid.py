"""One-word repairs only: a wish counts if the text with the wished word in place is still a valid program and a different one. usage: valid.py file.pkl [frame]"""
import sys, ast, pickle, numpy as np
import muse_cpu as M, silent_read as R
def code_ids(d, k):
    g, s, h, h1 = d["Q"][k]; F = len(M.encode("```python\n")); n = len(s) - h; return s[h + F:h + n - 1], h + F
def tree(ids):
    t = "".join(M.word(int(i)) for i in ids)
    if t.endswith("```"): t = t[:-3]
    try: return ast.dump(ast.parse(t))
    except (SyntaxError, ValueError, RecursionError): return None
def repairs(d, k, floor=.003):
    ids, st = code_ids(d, k); p = d["path"][k]; base = tree(ids); o = []
    assert base, k
    for i in range(len(ids)):
        n = p[st + i - 1]
        for t, v in zip(d["ti"][n], d["tv"][n]):
            q = float(np.exp(v))
            if int(t) != int(ids[i]) and q >= floor:
                x = tree(list(ids[:i]) + [int(t)] + list(ids[i + 1:]))
                if x and x != base: o.append((q, i, int(ids[i]), int(t)))
    return sorted(o, reverse=True)
if __name__ == "__main__":
    d = pickle.load(open(sys.argv[1] if "/" in sys.argv[1] else f"{M.TMP}/{sys.argv[1]}.pkl", "rb")); f = sys.argv[2] if sys.argv[2:] else "fix"; Z = {"planted": [], "sound": []}; hit = 0
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", f)][0]):
        a, b = code_ids(d, k + ("planted", f))[0], code_ids(d, k + ("sound", f))[0]; i0 = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y); line = f"{k[1][-30:]:30} {k[2]:14}"
        for s in ("planted", "sound"):
            r = repairs(d, k + (s, f)); Z[s].append(r[0][0] if r else 0.0); line += f" | {s} " + ", ".join(f"{q:.3f} {M.word(x)!r}->{M.word(y)!r}" + ("<<" if i == i0 and s == "planted" and y == int(b[i0]) else "") for q, i, x, y in r[:2])
        r = repairs(d, k + ("planted", f)); hit += bool(r) and r[0][1] == i0 and r[0][3] == int(b[i0]); print(line)
    a, b = np.array(Z["planted"]), np.array(Z["sound"]); print(f"pairs {(a > b).sum()} of {len(a)}, AUC {R.auc(a, b):.2f}, best valid repair is the right one in {hit} of {len(a)}; at .10: {(a >= .1).sum()} found, {(b >= .1).sum()} false; at .05: {(a >= .05).sum()}, {(b >= .05).sum()}")
