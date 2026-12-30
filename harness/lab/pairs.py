"""Two harnesses on the same jobs: python pairs.py RUNS.jsonl A B. The unit is the job (mean of its runs), so repeats don't pretend to be more jobs."""
import collections, json, random, sys


def compare(rows, a, b, title):
    per = collections.defaultdict(lambda: {a: [], b: []})
    for r in rows:
        if r["mode"] in (a, b):
            per[r["task"]][r["mode"]].append(r)
    per = [x for x in per.values() if x[a] and x[b]]
    if not per:
        return None
    mean = lambda x, k: sum(r[k] for r in x) / len(x)
    n, rnd = len(per), random.Random(1)
    ok = [100 * (mean(x[a], "ok") - mean(x[b], "ok")) for x in per]
    words = [(mean(x[a], "written"), mean(x[b], "written")) for x in per]
    ratio = lambda w: 100 * sum(p for p, _ in w) / max(sum(q for _, q in w), 1)
    drawn = [[rnd.randrange(n) for _ in range(n)] for _ in range(4000)]
    span = lambda f: (lambda s: (s[100], s[3899]))(sorted(map(f, drawn)))
    d, (lo, hi) = sum(ok) / n, span(lambda i: sum(ok[j] for j in i) / n)
    w, (wl, wh) = ratio(words), span(lambda i: ratio([words[j] for j in i]))
    print(f"{title:28} {n:3} jobs | done {a} {sum(mean(x[a], 'ok') for x in per) / n:4.0%}, {b} {sum(mean(x[b], 'ok') for x in per) / n:4.0%} | difference {d:+5.1f} points (95%: {lo:+.1f} to {hi:+.1f}) | words of {a}: {w:.0f}% of {b} ({wl:.0f} to {wh:.0f})")
    return d, lo, hi, w, wl, wh


def report(rows, a, b):
    whole = compare(rows, a, b, "all")
    for g in sorted({r["group"].split("*")[0] for r in rows}):
        compare([r for r in rows if r["group"].split("*")[0] == g], a, b, g)
    peeked = {r["task"] for r in rows if r.get("peeked")}
    for r in rows:
        if r.get("peeked"):
            print("   looked outside:", r["mode"], r["task"], r["peeked"][:160])
    if peeked:
        compare([r for r in rows if r["task"] not in peeked], a, b, "without jobs looked outside")
    return whole


if __name__ == "__main__":
    report([json.loads(l) for l in open(sys.argv[1], encoding="utf-8")], *sys.argv[2:4])
