"""The simplest rival, worked out from the recorded pen: Muse writes the function again at temperature 0. It copies until the first place where another word is more likely than the written one.
Right = that first place is the slip and the word is the right one (assuming that it goes on copying afterwards). usage: greedy.py silent1 fresh1"""
import pickle, sys, numpy as np
import muse_cpu as M, valid as V
F = len(M.encode("```python\n")); R = {}
for f in sys.argv[1:]:
    d = pickle.load(open(f"{M.TMP}/{f}.pkl", "rb")); r = dict(repaired=0, wrong_place=0, left=0, sound_changed=0)
    for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
        ids = {s: [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]] for s in ("planted", "sound")}; slip = next(i for i, (x, y) in enumerate(zip(ids["planted"], ids["sound"])) if x != y)
        for s in ("planted", "sound"):
            g, a, h, h1 = d["Q"][k + (s, "fix")]; p = d["path"][k + (s, "fix")]; first = next(((i, int(d["ti"][n][0])) for i, w in enumerate(ids[s]) for n in [p[h + F + i - 1]] if int(d["ti"][n][0]) != w), None)
            if s == "sound": r["sound_changed"] += first is not None; note = "SOUND TEXT CHANGED" if first else ""
            else: ok = first and first[0] == slip and first[1] == ids["sound"][slip]; r["repaired" if ok else "wrong_place" if first else "left"] += 1; note = "repaired" if ok else "changed elsewhere" if first else "slip copied"
            if note: print(f"{f} {k[1][-30:]:30} {s:8} {note} {[M.word(ids[s][first[0]]), M.word(first[1])] if first else ''}")
    R[f] = r
for f, r in R.items(): print(f, r)
