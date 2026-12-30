"""Writes tests/processor-decisions.json: what the silent proofreader decided on the processor for the 16 fresh functions (loudest place only, all ways, border 3). Needed by tests/proofread.py check."""
import sys; sys.argv = ["nat.py", "read", "fresh1", "4"]
import json, pickle, muse_cpu as M, valid as V, propose as P
from nat import first, F
d = pickle.load(open(f"{M.TMP}/fresh1.pkl", "rb")); E = pickle.load(open(f"{M.TMP}/nat_fresh1_4.pkl", "rb")); text = lambda ids: "".join(M.word(int(x)) for x in ids).rstrip("\n"); O = []
for k in sorted({k[:3] for k in d["Q"]}, key=lambda k: d["Q"][k + ("sound", "fix")][0]):
    good = [int(x) for x in V.code_ids(d, k + ("sound", "fix"))[0]]
    for s in ("planted", "sound"):
        old = [int(x) for x in V.code_ids(d, k + (s, "fix"))[0]]; lo = first(d, k + (s, "fix")); G = []; L = P.proposals(d, k, s, 4)
        for r, (v, i, new, ok, j) in enumerate(L):
            if i != L[0][1]: continue
            at = F + i - 1; known = s == "planted" and new == good; G.append((sum(first(d, k + ("sound", "fix"))[:-1]) - sum(lo[:-1]) if known else sum(E[k, s, r]) - sum(lo[at:-1]), v, text(new)))
        g, v, new = max(G); O.append(dict(id="|".join(k) + "|" + s, code=text(old), good=text(good), gain=round(float(g), 2), changed=bool(g > 3), new=new if g > 3 else None))
json.dump(O, open("../tests/processor-decisions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for x in O: print(x["id"][:70], x["gain"], "changed" if x["changed"] else "left")
