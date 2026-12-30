"""Judges knows.py by marks.md. python judge.py knows.jsonl"""
import json, math, random, re, sys
WAYS = ("deaf", "same", "alien")


def mean(x): return sum(x) / len(x) if x else 0.0


def load(path):
    """One entry per problem: its checkpoints, each {way: [(chance, would say it), ...] per thought}, and per checkpoint whether the number already stands in the thoughts."""
    out = []
    for l in open(path, encoding="utf-8"):
        d = json.loads(l)
        for g in (0, 1):
            lanes, points = range(4 * g, 4 * g + 4), []
            for rows in d["steps"]:
                p = {w: [None] * 4 for w in WAYS}; n = [0] * 4
                for r in rows:
                    if r["lane"] in lanes: p[r["way"]][r["lane"] % 4] = (math.exp(r["log"]), r["first"]); n[r["lane"] % 4] = r["words"]
                p["said"] = [stands(d["texts"][4 * g + k], d["answers"][g], n[k], max(x["words"] for s in d["steps"] for x in s if x["lane"] == 4 * g + k)) for k in range(4)]; points.append(p)
            out.append(dict(id=d["ids"][g], answer=d["answers"][g], points=points))
    return out


def stands(text, number, words, all_words):
    """Did this thought already contain the number when it was `words` long? (place by letters, good to a few words)"""
    return re.search(rf"(?<!\d){number}(?!\d)", text[:round(len(text) * words / max(1, all_words))]) is not None


def interval(x, n=10000):
    r = random.Random(1); d = sorted(mean(r.choices(x, k=len(x))) for _ in range(n)); return d[int(.025 * n)], d[int(.975 * n)]


def gap(problems, way): return [100 * mean([p[way][k][0] - p["deaf"][k][0] for p in q["points"] for k in range(4)]) for q in problems]


def joint(problems, way):
    """Problems with a checkpoint at which no deaf thought says the number but two hearing ones do; and the other way round."""
    says = lambda p, w: sum(x[1] for x in p[w]); return sum(any(says(p, "deaf") == 0 and says(p, way) >= 2 for p in q["points"]) for q in problems), sum(any(says(p, "deaf") >= 2 and says(p, way) == 0 for p in q["points"]) for q in problems)


def copied(problems):
    """Of the cases in which hearing makes the number likelier by 10 points or more: how often did it already stand in the text of ANOTHER thought?"""
    c = [any(p["said"][j] for j in range(4) if j != k) for q in problems for p in q["points"] for k in range(4) if p["same"][k][0] - p["deaf"][k][0] >= .1]; return mean(c), len(c)


def verdict(problems):
    s, a = gap(problems, "same"), gap(problems, "alien"); (lo, hi), n = interval(s), len(problems); js, ja = joint(problems, "same"), joint(problems, "alien"); c, nc = copied(problems)
    print(f"{n} problems | chance of the right number: " + ", ".join(f"{w} {100 * mean([p[w][k][0] for q in problems for p in q['points'] for k in range(4)]):.1f}%" for w in WAYS)); print(f"same - deaf {mean(s):+.1f} points (95% {lo:+.1f} to {hi:+.1f}) | alien - deaf {mean(a):+.1f} (95% {interval(a)[0]:+.1f} to {interval(a)[1]:+.1f})")
    for i in range(max(len(q["points"]) for q in problems)):
        x = [q["points"][i] for q in problems if len(q["points"]) > i]; print(f"  checkpoint {i + 1}: " + ", ".join(f"{w} {100 * mean([p[w][k][0] for p in x for k in range(4)]):.1f}%" for w in WAYS) + f" | number stands in {100 * mean([v for p in x for v in p['said']]):.0f}% of the thoughts")
    print(f"none alone, two hearing: same {js[0]} problems, alien {ja[0]} | the other way round: same {js[1]}, alien {ja[1]}\ngains of 10 points or more: {nc}, the number already stood in another thought in {100 * c:.0f}%")
    if n < 16: return "TOO FEW"
    if mean(s) < 2 or mean(a) < -8: return "DEAD"
    out = []
    if mean(s) >= 5 and lo > 0 and mean(s) - mean(a) >= 2: out.append("HEARING HELPS")
    if mean(a) >= -3: out.append("HARMLESS")
    if js[0] - ja[0] >= 3 and js[0] > js[1]: out.append("TOGETHER MORE THAN ANY ALONE")
    if nc and c >= .8: out.append("ONLY COPYING")
    return ", ".join(out) or "UNSURE"


if __name__ == "__main__": print(verdict(load(sys.argv[1])))
