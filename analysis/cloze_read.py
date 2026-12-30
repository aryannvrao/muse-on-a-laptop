"""second evaluation of the cut copy: every word of the code, not only the slip. usage: cloze_read.py [file]"""
import sys, ast, pickle, numpy as np
import muse_cpu as M, silent_read as R
BIG = 1000000
def rows(d, k):   # (word id, log chance of the written word, [(other word, log chance)...]) for the code words of the second copy
    g, s, h, h1 = d["Q"][k]; p = d["path"][k]; F = len(M.encode("```python\n")); o = []
    for x in range(h + F - 1, len(s) - 2):
        n = p[x]; t = int(d["tok"][p[x + 1]]); lp = float(d["w"][n][d["want"][n].index(t)]) if t in d["want"][n] else float(d["w"][n][0]); o.append((t, lp, [(int(a), float(b)) for a, b in zip(d["ti"][n], d["tv"][n]) if int(a) != t]))
    return o
def tree(ids):
    try: return ast.dump(ast.parse("".join(M.word(i) for i in ids)))
    except (SyntaxError, ValueError, RecursionError): return None
def margins(r):    # per word: how much better is the best valid one-word replacement than the written word
    ids = [x[0] for x in r]; base = tree(ids); o = []
    for i, (t, lp, alt) in enumerate(r):
        best = None
        for a, b in alt:
            if b - lp < -4 or b < -5: break
            x = tree(ids[:i] + [a] + ids[i + 1:])
            if x and x != base: best = (b - lp, i, t, a, b); break
        if best: o.append(best)
    return sorted(o, reverse=True)
if __name__ == "__main__":
    f = sys.argv[1] if sys.argv[1:] else "cloze1"; d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb")); frames = sorted({k[-1] for k in d["Q"]}); keys = [k for k in dict.fromkeys(k[:3] for k in d["Q"]) if k + ("planted", frames[0]) in d["Q"]]
    for fr in frames:
        Z = {"planted": [], "sound": []}; hit = near = 0; print("\n===", fr)
        for k in keys:
            A, B = rows(d, k + ("planted", fr)), rows(d, k + ("sound", fr)); i0 = next(i for i, (x, y) in enumerate(zip(A, B)) if x[0] != y[0]); right = B[i0][0]; line = f"{k[1][-26:]:26} {k[2]:13}"
            for s, r in (("planted", A), ("sound", B)):
                m = margins(r); Z[s].append(m[0][0] if m else -9.0); line += f" | {s}: " + ", ".join(f"{v:+.1f} {M.word(t)!r}->{M.word(a)!r}" + ("<<" if s == "planted" and i == i0 and a == right else "") for v, i, t, a, _ in m[:3])
                if s == "planted": hit += bool(m) and m[0][1] == i0 and m[0][3] == right; near += any(i == i0 and a == right for _, i, _, a, _ in m[:3])
            print(line); print("      mean surprise of all words", round(-np.mean([x[1] for x in A]), 2), round(-np.mean([x[1] for x in B]), 2))
        a, b = np.array(Z["planted"]), np.array(Z["sound"]); print(f"pairs {(a > b).sum()} of {len(a)}, AUC {R.auc(a, b):.2f}, loudest is the right repair {hit}, among the loudest three {near} of {len(a)}; above 0: {(a > 0).sum()} / {(b > 0).sum()}")
