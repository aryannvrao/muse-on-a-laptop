"""The race of thoughts, replayed on finished practice thoughts (several per problem, everyone is asked for an answer at the limit). Reads only.
python race_replay.py TRIES.jsonl"""
import collections, itertools, json, random, sys
mean = lambda v: sum(v) / len(v); size = lambda r: len(r["thought"])


def race(g):
    """The first that ends by itself; if none ends, the most frequent answer at the limit, the surest breaks a tie."""
    e = [r for r in g if r["over"]]
    if e: return min(e, key=size)["right"]
    c = collections.Counter(r["said"] for r in g); top = max(c.values()); return max((r for r in g if c[r["said"]] == top), key=lambda r: r["sure"] or 0)["right"]


if __name__ == "__main__":
    by = collections.defaultdict(list); [by[r["id"]].append(r) for r in [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")][1:]]; by = {k: v for k, v in by.items() if len(v) >= 2}; ids, rng = list(by), random.Random(1)
    one = {i: mean([float(r["right"]) for r in v]) for i, v in by.items()}; L = [r for v in by.values() for r in v]; print(f"{len(ids)} problems, {len(L)} thoughts; one thought alone {mean(list(one.values())):.1%}; ended by themselves {sum(r['over'] for r in L)}, of these right {sum(r['right'] for r in L if r['over'])}; cut {sum(not r['over'] for r in L)}, of these right {sum(r['right'] for r in L if not r['over'])}")
    for name, k, f in (("first of two", 2, race), ("first of four", 4, race), ("the surest of four", 4, lambda g: max(g, key=lambda r: (r["over"], r["sure"] or 0))["right"]), ("any of four", 4, lambda g: any(r["right"] for r in g))):
        d = {i: mean([float(f(g)) for g in itertools.combinations(by[i], min(k, len(by[i])))]) for i in ids}; D = [d[i] - one[i] for i in ids]; B = sorted(mean(rng.choices(D, k=len(D))) for _ in range(4000)); print(f"{name:20} {mean(list(d.values())):.1%}   {mean(D):+.1%} (95% {B[100]:+.1%} to {B[3899]:+.1%})")
