"""How hard are the puzzles really, how much room do the small models need, and how fast is a T4 with quickpick? (43c; no training)      python look.py FOLDER SECONDS
One model per card, every kind at levels 0 to 2, easy school maths as a check of the marking: a small Qwen that solves almost no school maths here would mean that WE read its answers wrongly."""
import collections, json, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "one"), str(HERE.parent)]
import games, loop
CUTS, MOST = (1000, 1500, 2000, 2500, 3000, 4000), 4000


def report(name, rows):
    ok = lambda V, c=MOST: 100 * loop.mean([r["cls"] == "solved" and r["tokens"] <= c for r in V]); by = collections.defaultdict(list); [by[r["kind"], r["level"]].append(r) for r in rows if r["kind"] != "math"]
    P = [r for r in rows if r["kind"] != "math"]; M = [r for r in rows if r["kind"] == "math"]; print(f"\nMODEL {name}: {loop.mean([r['tokens'] for r in rows]):.0f} words a try")
    for t, V in (("puzzles", P), ("school maths", M), *((f"level {l}", [r for r in P if r["level"] == l]) for l in (0, 1, 2))): print(f"   {t:13} {len(V)} tries, solved within", " ".join(f"{c}: {ok(V, c):.0f}%" for c in CUTS), "|", dict(collections.Counter(r["cls"] for r in V)))
    for k in dict.fromkeys(r["kind"] for r in P): print(f"   {k:11}", " | ".join(f"level {l}: {ok(by[k, l], 1500):3.0f} {ok(by[k, l], 2500):3.0f} {ok(by[k, l]):3.0f} of {len(by[k, l])}" for l in (0, 1, 2)), "   (within 1500, 2500, 4000)")
    for c in ("wrong", "open"):
        for r in [r for r in P if r["cls"] == c][:3]: print(f"   {c.upper()} {r['id']} {r['tokens']} words, key {r['key']!r}: thought ends {r['thinking'][-160:]!r}, answer {r['text'][-160:]!r}")
    sys.stdout.flush()


def main(folder, seconds, each=6):
    F = Path(folder); F.mkdir(parents=True, exist_ok=True); loop.OTHER = "look43c "; maths = loop.school(24, True)[0]; key = {}
    kinds = list(games.LEARN | games.NEW); by = {(k, l): loop.tasks(f"look{l}", [k], {k: [l]}, each) for k in kinds for l in (0, 1, 2)}; T = []
    for i in range(each): T += [by[k, l][i] for l in (0, 1, 2) for k in kinds] + maths[4 * i:4 * i + 4]      # any first part of the list is well mixed
    key = {t["id"]: t["key"] for t in T}; models = os.environ.get("MODELS", "Qwen/Qwen3-0.6B Qwen/Qwen3-1.7B").split()

    def one(m):
        def go(card):
            n = m.split("/")[1]; out = F / f"{n}.jsonl"; loop.shell(HERE / "play.py", dict(model=m, longest=MOST + 1600, out=str(out), loras={}, seqs=64, budget=seconds, ask=[dict(set="look", who="", most=MOST, takes=1, tasks=T)]), f"play-{n}", F, os.environ.get("PLAYER", sys.executable), card); return n, [r | dict(key=key[r["id"]]) for r in map(json.loads, open(out, encoding="utf-8"))]
        return go
    for n, rows in loop.spread([one(m) for m in models]): report(n, rows)
    print("LOOK DONE", flush=True)


if __name__ == "__main__": main(sys.argv[1], float(sys.argv[2]))
