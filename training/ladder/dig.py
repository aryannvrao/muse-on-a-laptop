"""Round 1 of the practice, looked at from every side that decides the next steps. python dig.py FOLDER (practice.jsonl, relay.jsonl, bench.jsonl)"""
import collections as C, itertools, json, re, statistics as st, sys
F = sys.argv[1]; L = lambda n: [json.loads(l) for l in open(f"{F}/{n}.jsonl", encoding="utf-8")]; P = [r for r in L("practice") if r["cls"] != "late"]; R = L("relay"); ok = lambda r: r["cls"] == "solved"; by = C.defaultdict(list); [by[r["id"]].append(r) for r in P]
for lo in range(1900, 2301, 100): v = [x for x in by.values() if x[0]["rating"] == lo]; print("height", lo, "problems", len(v), "right per problem", sorted(sum(map(ok, x)) for x in v), "cut", sum(r["end"] != "stop" for x in v for r in x))
A = C.defaultdict(list); [A[k].extend(v) for k, v in by.items()]; [A[r["id"]].append(r) for r in R if r["arm"] == "again" and r.get("cls") != "late"]; s = lambda v: sum(map(ok, v)); edge = [k for k, v in A.items() if 0 < s(v) < len(v)]; print("with the fresh tries of the relay test: sometimes", len(edge), "always", sum(s(v) == len(v) for v in A.values()), "never", sum(s(v) == 0 for v in A.values()))
two = C.Counter(); later = C.Counter()
for v in by.values():
    if len(v) < 4: continue
    for a, b in itertools.combinations(v, 2):
        k = s([a, b]); rest = [x for x in v if x is not a and x is not b]; two[k] += 1; later[k] += s(rest)
print("after two tries (0, 1, 2 right): cases", dict(two), "| chance of a third try:", {k: round(later[k] / two[k] / 2, 2) for k in two})
W = [(min(w), max(w), k) for k, v in by.items() if len(w := [r["tokens"] for r in v if ok(r)]) > 1]; print("problems with two right tries", len(W), "| shortest at most 0.7 of longest", sum(a <= .7 * b for a, b, _ in W), "| at most 0.5", sum(a <= .5 * b for a, b, _ in W))
think = lambda r: r["thinking"] or ""; marks = {"wait": r"\bwait\b", "alternatively": r"\balternatively\b", "hmm": r"\bhmm\b", "let me check": r"\b(?:let me|let's) (?:check|verify|test)\b", "example": r"\bexample\b", "code in thinking": r"```"}
for name, V in (("right", [r for r in P if ok(r)]), ("cut off", [r for r in P if r["end"] != "stop"]), ("wrong", [r for r in P if r["end"] == "stop" and not ok(r)])):
    print(name, len(V), "| middle words", round(st.median(r["tokens"] for r in V)), "| per 1,000 words:", {m: round(1000 * sum(len(re.findall(x, think(r), re.I)) for r in V) / sum(r["tokens"] for r in V), 2) for m, x in marks.items()})
print("words of the answer itself (after the thinking), share:", round(st.median(len(r["text"]) / max(1, len(r["text"]) + len(think(r))) for r in P if ok(r)), 2))
X = [r for r in P if ok(r)]; pos = []
for r in X:       # how early does the final idea stand? first time that a line of the final program's core shows up in the thinking
    code = re.findall(r"```(?:cpp|c\+\+)?\n(.*?)```", r["text"], re.S); lines = [l.strip() for l in (code[-1] if code else "").splitlines() if len(l.strip()) > 25 and not l.strip().startswith(("#", "using", "int main", "ios", "cin", "//"))]; hit = [think(r).find(l) for l in lines]; hit = [h for h in hit if h >= 0]; pos.append(min(hit) / max(1, len(think(r))) if hit else None)
Q = [p for p in pos if p is not None]; print("first line of the final program appears in the thinking of", len(Q), "of", len(X), "right tries, at", [round(st.quantiles(Q, n=4)[i], 2) for i in range(3)] if len(Q) > 3 else Q)
print("seconds per try", round(st.median(r["seconds"] for r in P)), "| words per second and lane", round(st.median(r["tokens"] / r["seconds"] for r in P if r["seconds"]), 1))
print("edge problems:", [(k, int(A[k][0]["rating"]), f"{s(A[k])}/{len(A[k])}") for k in edge])
