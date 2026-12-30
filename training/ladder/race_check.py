"""Does the race of thoughts hold on fresh problems? (28 December 2026, loop round 5) Costs nothing: reads the practice file that every round writes anyway.
Only the first two tries of each problem count (more tries were asked for only where the two differed, that would flatter the race). Race = the shorter of the two that came to its own end; one lane = the average of the two.
MARK, fixed on 28 December before the practice of round 44: the race holds if it solves at least 4 points more and the 95% interval over the problems leaves out 0.
Round 9, also before that practice: a thought that was cut off is not lost, it is asked for its answer (last calls of demand.py). Its share of right answers counts for the single thought, and for the race if no thought ended (then one of the two by lot).
python race_check.py TRIES.jsonl [EARLY.jsonl]"""
import collections, json, sys
import ladder


def last_calls(rows, asked):
    """Every cut-off try gets "called": the share of right answers at its last place. asked = lines of demand.py, n = number of the try in the file."""
    at = collections.defaultdict(lambda: collections.defaultdict(list)); [at[s["n"]][s["place"]].append(s["ok"]) for s in asked if s["first"] == "open"]
    for n, p in at.items(): v = p[max(p)]; rows[n]["called"] = sum(v) / len(v)
    return rows


def worth(r): return float(r["cls"] == "solved") or r.get("called", 0.) * (r["cls"] == "open")


def race(two):
    f = sorted((r["tokens"], r["cls"] == "solved") for r in two if r["cls"] != "open"); return float(f[0][1]) if f else sum(map(worth, two)) / 2


def report(rows):
    by = collections.defaultdict(list); [by[r["id"]].append(r) for r in rows if r["take"] < 2 and r["cls"] != "late"]; V = [v for v in by.values() if len(v) == 2]
    if len(V) < 20: print("RACE: too few problems:", len(V)); return None
    one = [sum(map(worth, v)) / 2 for v in V]; D = [100 * (race(v) - o) for v, o in zip(V, one)]; s = sorted(sum(D[i] for i in d) / len(D) for d in ladder.draws(len(D), 4000)); m = sum(D) / len(D); ok = m >= 4 and s[100] > 0
    print(f"RACE: {len(V)} problems | one thought {100 * sum(one) / len(V):.1f}%, first of two {100 * sum(map(race, V)) / len(V):.1f}% | {m:+.1f} (95% {s[100]:+.1f} to {s[3899]:+.1f}) -> {'HOLDS' if ok else 'DOES NOT HOLD'}", flush=True); return ok


if __name__ == "__main__": read = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]; rows = read(sys.argv[1]); report(last_calls(rows, read(sys.argv[2])) if len(sys.argv) > 2 else rows)
