"""Is a change of the harness better? python gate.py CONTROL.jsonl DRY.jsonl OLD.jsonl NEW.jsonl
CONTROL: dry play of the unchanged harness; only runs that it repeats exactly count. DRY: dry play of the changed one (where does it fork?).
OLD, NEW: both harnesses with the model from these forks on. A run without a fork counts as a difference of exactly 0, one with a fork as mean(new) - mean(old).
The recorded result is one more draw of the old harness from the same fork, so it counts among the old ones."""
import collections, json, random, sys


def lines(f): return [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]


def judge(control, dry, old, new, say=print):
    good = {r["run"] for r in control if r["fork"] is None and r["ok"] == r["was"]}
    per = collections.defaultdict(lambda: ([], []))
    for k, rows in enumerate((old, new)):
        for r in rows:
            per[r["run"]][k].append((r["ok"], r["written"]))
    jobs, forked, lost = collections.defaultdict(list), 0, 0
    for r in dry:
        if r["run"] not in good:
            continue
        if r["fork"] is None:
            jobs[r["task"]].append((0.0, 0.0, r["was_written"], r["was"])); continue
        a, b = per[r["run"]]
        if not a or not b:
            lost += 1; continue
        forked += 1
        a = a + [(r["was"], r["was_written"])]
        mean = lambda x, i: sum(v[i] for v in x) / len(x)
        jobs[r["task"]].append((100 * (mean(b, 0) - mean(a, 0)), mean(b, 1) - mean(a, 1), mean(a, 1), mean(a, 0)))
    J = [[sum(c) / len(v) for c in zip(*v)] for v in jobs.values()]
    if not J:
        return say("nothing to judge")
    n, rnd = len(J), random.Random(1)
    avg = lambda I, k: sum(J[i][k] for i in I) / len(I)
    draws = sorted(avg([rnd.randrange(n) for _ in range(n)], 0) for _ in range(4000))
    d, words = avg(range(n), 0), 100 * avg(range(n), 1) / max(avg(range(n), 2), 1)
    result = {"jobs": n, "runs": sum(map(len, jobs.values())), "forked": forked, "lost": lost, "not_repeatable": len(dry) - len(good & {r["run"] for r in dry}), "old_ok": round(100 * avg(range(n), 3), 1),
              "points": round(d, 2), "low": round(draws[100], 2), "high": round(draws[3899], 2), "words_percent": round(words, 1)}
    result["keep"] = result["low"] > 0 and words <= 10
    say(f"{result['runs']} runs of {n} jobs, {forked} meet the change, {result['not_repeatable']} cannot be repeated, {lost} without answers | done before {result['old_ok']}% | change {d:+.2f} points (95%: {result['low']:+.2f} to {result['high']:+.2f}) | words {words:+.1f}% | {'KEEP, then confirm on new jobs' if result['keep'] else 'not proven'}")
    return result


if __name__ == "__main__":
    judge(*map(lines, sys.argv[1:5]))
