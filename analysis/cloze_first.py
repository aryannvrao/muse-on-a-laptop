"""Does the cut copy know more than a plain first reading (left side only)? Same 8 pairs, same words."""
import pickle, numpy as np
import muse_cpu as M
BIG = 1000000; d = pickle.load(open(M.TMP + "/silent1.pkl", "rb")); c = pickle.load(open(M.TMP + "/cloze1.pkl", "rb")); F = len(M.encode("```python\n"))
def lp(e, n, w):
    if w in e["want"][n]: return float(e["w"][n][e["want"][n].index(w)])
    for t, v in zip(e["ti"][n], e["tv"][n]):
        if int(t) == w: return float(v)
    return float(e["tv"][n][-1])
keys = [k for k in dict.fromkeys(k[:3] for k in c["Q"]) if k + ("planted", "cut3") in c["Q"]]; tot = {}
for k in keys:
    line = f"{k[1][-26:]:26} {k[2]:14}"
    for s in ("planted", "sound"):
        g, a, h, h1 = d["Q"][k + (s, "fix")]; p = d["path"][k + (s, "fix")]; o = "planted" if s == "sound" else "sound"; b = d["Q"][k + (o, "fix")][1]; n = len(a) - h; i = next(i for i in range(n) if a[h + i] != b[d["Q"][k + (o, "fix")][2] + i])
        x, y = a[h + i] % BIG, b[d["Q"][k + (o, "fix")][2] + i] % BIG; wrong, right = (x, y) if s == "planted" else (y, x); r = {}
        r["first"] = lp(d, p[h1 + i - 1], right) - lp(d, p[h1 + i - 1], wrong); r["pen"] = lp(d, p[h + i - 1], right) - lp(d, p[h + i - 1], wrong)
        for w in (0, 1, 3): gg, aa, hh, hh1 = c["Q"][k + (s, f"cut{w}")]; q = c["path"][k + (s, f"cut{w}")]; r[f"cut{w}"] = lp(c, q[hh + i - 1], right) - lp(c, q[hh + i - 1], wrong)
        line += f" | {s}: " + " ".join(f"{z} {v:+5.1f}" for z, v in r.items())
        for z, v in r.items(): tot.setdefault((s, z), []).append(v)
        # mean surprise of the code words
        if s == "sound":
            f = [-lp(d, p[j - 1], a[j] % BIG) for j in range(h1 + F, h1 + n - 2)]; m = {w: [-lp(c, c["path"][k + (s, f"cut{w}")][c["Q"][k + (s, f"cut{w}")][2] + j - 1], a[h + j] % BIG) for j in range(F, n - 2)] for w in (0, 1, 3)}
            tot.setdefault("first", []).extend(f); [tot.setdefault(f"cut{w}", []).extend(v) for w, v in m.items()]
    print(line)
for (s, z) in [(s, z) for s in ("planted", "sound") for z in ("first", "pen", "cut0", "cut1", "cut3")]: v = np.array(tot[s, z]); print(f"{s:8} {z:6} right word ahead {(v > 0).sum()} of {len(v)}, median {np.median(v):+.1f}")
print("mean surprise per word of the sound code:", {z: round(float(np.mean(tot[z])), 3) for z in ("first", "cut0", "cut1", "cut3")}, "words", len(tot["first"]), "| share guessed first or better than .5:", {z: round(float(np.mean(np.array(tot[z]) < .693)), 3) for z in ("first", "cut0", "cut1", "cut3")})
