"""Verdict for machine.py by the marks in its head. python judge_machine.py MACHINE.jsonl RESULT.json TRIES.jsonl      RESULT.json: the list behind RESULT in the output of run_programs.py"""
import collections, json, random, sys
mean = lambda v: sum(v) / max(1, len(v)); load = lambda f: [json.loads(l) for l in open(f, encoding="utf-8")]


def good(r): return r["last"] or r["anywhere"] and r.get("numbers", 1) <= 10      # Muse labels what it prints ("cube-free: ..."), so the answer need not be the last number; written before any program was run


def table(runs, result, tries):
    """-> per arm: problem -> [right as shares], words; alone the same way"""
    out = {n: r for r in result for n in [r["n"]]}; T = collections.defaultdict(lambda: collections.defaultdict(list)); words = collections.defaultdict(list)
    for r in tries: T["alone"][r["id"]].append(float(r["right"])); words["alone"].append(len(r["thought"]))
    for n, r in enumerate(runs): T[r["arm"]][r["id"]].append(float(good(out[n]) if r["program"] and n in out else r["said"] == r["answer"])); words[r["arm"]].append(r["words"])
    return T, words


def main(a, b, c):
    runs, result, tries = load(a), json.load(open(b, encoding="utf-8")), load(c)[1:]; T, words = table(runs, result, tries); rng = random.Random(1); show = {}
    for arm in [k for k in T if k != "alone"]:
        ids = [i for i in T[arm] if i in T["alone"]]; D = [mean(T[arm][i]) - mean(T["alone"][i]) for i in ids]; B = sorted(mean(rng.choices(D, k=len(D))) for _ in range(4000)); easy = [d for i, d in zip(ids, D) if mean(T["alone"][i]) == 1]; hard = [d for i, d in zip(ids, D) if mean(T["alone"][i]) < 1]; L = [r for r in runs if r["arm"] == arm]
        W1 = mean([w for i in ids for w in [mean([len(r["thought"]) for r in tries if r["id"] == i])]]); W2 = mean(words[arm]); gain, lo, hi = 100 * mean(D), 100 * B[100], 100 * B[3899]; show[arm] = gain, W2; P = sum(bool(r["program"]) for r in L)
        print(f"{arm}: {len(ids)} problems, {len(L)} runs, {P} with a program | alone {100 * mean([mean(T['alone'][i]) for i in ids]):.1f}%, {arm} {100 * mean([mean(T[arm][i]) for i in ids]):.1f}% | {gain:+.1f} (95% {lo:+.1f} to {hi:+.1f}) | words {W1:.0f} -> {W2:.0f} | on {len(easy)} problems always solved alone {100 * mean(easy):+.1f}, on {len(hard)} others {100 * mean(hard):+.1f}")
        if arm == "early": print("  RIGHT TIME", "YES" if gain >= 8 and lo > 0 else "NO", "| CHEAPER", "YES" if W2 <= .5 * W1 else "NO", "| HARMLESS", "YES" if 100 * mean(easy) >= -7 else "NO")
    if len(show) == 2: print("  the app already does it" if show["offer"][0] >= show["early"][0] - 3 and show["offer"][1] <= 1.3 * show["early"][1] else "  the early call makes a difference in points or words")


if __name__ == "__main__": main(*sys.argv[1:])
