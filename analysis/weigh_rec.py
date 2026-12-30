"""double weighing from the recorded pairs: D = log p(right)/p(wrong) in the text with the mistake  -  log p(wrong)/p(right) in the sound text. D > 0: Muse prefers the right version.
usage: weigh_rec.py silent1 real1"""
import pickle, sys, numpy as np
import muse_cpu as M, silent_read as R
def at(d, k):
    g, s, h, h1 = d["Q"][k]; return d["path"][k], s, h
for f in sys.argv[1:]:
    d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb")); keys = sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]); L1, L2, D = [], [], []
    for k in keys:
        (p, s, h), (q, t, g) = at(d, k + ("planted", "fix")), at(d, k + ("sound", "fix")); a, b = s[h:], t[g:]; i = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y); wrong, right = a[i] % 1000000, b[i] % 1000000
        def lp(n, w):
            if w in d["want"][n]: return float(d["w"][n][d["want"][n].index(w)]), ""
            for x, y in zip(d["ti"][n], d["tv"][n]):
                if int(x) == w: return float(y), ""
            return float(d["tv"][n][-1]), "<"      # not among the recorded: upper bound
        n, m = p[h + i - 1], q[g + i - 1]; (pr, e1), (pw, _), (sw, e2), (sr, _) = lp(n, right), lp(n, wrong), lp(m, wrong), lp(m, right); u, v = pr - pw, sw - sr; L1.append(u); L2.append(v); D.append(u - v)
        print(f"{f:8}{k[1][-24:]:25}{k[2]:14}{M.word(wrong)!r:>14} -> {M.word(right)!r:14} wish to repair {u:+6.2f}{e1}  wish to spoil {v:+6.2f}{e2}  D {u - v:+6.2f}")
    print(f, "right sign", sum(x > 0 for x in D), "of", len(D), "| median D", round(float(np.median(D)), 2), "\n")
