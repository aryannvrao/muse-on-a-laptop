"""What the practice shows. python learn.py practice.jsonl [more.jsonl]"""
import collections, json, statistics as st, sys
R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]; R = [r for r in R if r["cls"] != "late"]; by = collections.defaultdict(list); [by[r["id"]].append(r) for r in R]; ok = lambda r: r["cls"] == "solved"
mid = lambda x: round(st.median(x)) if x else None; share = lambda a, b: f"{a} of {b} = {a / b:.0%}" if b else "0 of 0"
print("ANSWERS", len(R), dict(collections.Counter(r["cls"] for r in R)), "| problems", len(by), "| right", share(sum(map(ok, R)), len(R)))
full = {k: v for k, v in by.items() if len(v) > 1}; edge = {k: v for k, v in full.items() if 0 < sum(map(ok, v)) < len(v)}
print("MARK right answers >= 150:", sum(map(ok, R)), "| MARK sometimes >= 35:", len(edge), "| always", sum(all(map(ok, v)) for v in full.values()), "| never", sum(not any(map(ok, v)) for v in full.values()), "| tries per problem", dict(collections.Counter(map(len, by.values()))))
for lo in range(1900, 2301, 100): x = [r for r in R if lo <= r["rating"] < lo + 100]; print(" height", lo, share(sum(map(ok, x)), len(x)), "right | finished", share(sum(r["end"] == "stop" for r in x), len(x)))
F = [r for r in R if r["end"] == "stop"]; print("FINISHED answers right:", share(sum(map(ok, F)), len(F)), "| words: right", mid([r["tokens"] for r in R if ok(r)]), "wrong or slow", mid([r["tokens"] for r in F if not ok(r)]))
print("right within a word limit:", {n: sum(ok(r) and r["tokens"] <= n for r in R) for n in range(2000, 16001, 2000)})
S = [(min(w), max(w)) for v in by.values() if len(w := [r["tokens"] for r in v if ok(r)]) > 1]; print("same problem solved more than once:", len(S), "| shortest / longest right try, middle value", round(st.median(a / b for a, b in S), 2) if S else None)
P = {k: (sum(map(ok, v)), len(v)) for k, v in edge.items()}; print("material: problems with right AND failed tries", len(P), "| their right tries", sum(a for a, _ in P.values()), "failed", sum(b - a for a, b in P.values()), "| failed by cut-off", sum(r["end"] != "stop" for v in edge.values() for r in v if not ok(r)), "| finished but failed", sum(r["end"] == "stop" and not ok(r) for v in edge.values() for r in v))
print("words in all:", sum(r["tokens"] for r in R), "| right tries together", sum(r["tokens"] for r in R if ok(r)), "| no thinking stored", sum(not r["thinking"] for r in R))
if len(sys.argv) > 2:
    import room; M = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8")]; room.summary(M, len({r["id"] for r in M}))
