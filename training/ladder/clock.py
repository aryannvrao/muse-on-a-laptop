"""The knowing clock (28 December 2026): not only WHETHER Muse solves a problem, but AFTER HOW MANY WORDS its answer stands.
Why: our 171 practice answers (42 problems with 4 tries each). Tries made 10% faster are noticed by an exam of 125 problems in 75% of the cases with the clock, in 11% by counting solved problems; no change at all: 3% false alarms with both.
total clock   = words until the right answer is there. A model that only worries less gets better here, too.
knowing clock = the thought is stopped at fixed places, the answer demanded and tested; the first place where it is right counts. Only this one says "thinks better" and not just "talks less".
python clock.py know FOLDER PORT MINUTES LADDER.jsonl ARMS.json KNOWN.jsonl [OVER]      runs beside the exam and follows its book; ends when the file OVER exists and all is measured
python clock.py read LADDER.jsonl [KNOWN.jsonl]"""
import collections, concurrent.futures as cf, json, math, os, random, sys, threading, time
from pathlib import Path
import ladder, limit, native
from answers import code_block
GRID, CAP, NEVER, MOST = (1500, 2100, 3000, 4200, 6000, 8500), 12000, 1.25, 3000      # places (words); the app's limit; an unsolved try counts as 1.25 times the limit; longest demanded answer


def first(length, end, right):
    """Halving: the earliest place of GRID from which on the answer stands, with the words of that answer; `end` = words of the whole right try. right(place) -> (right?, words) or None if there was no time."""
    places = [g for g in GRID if g <= length - 300]; low, high, best = -1, len(places), end
    while high - low > 1:
        m = (low + high) // 2; r = right(places[m])
        if r is None: return None
        if r[0]: high, best = m, min(best, places[m] + r[1])
        else: low = m
    return best


def read(rows, known=None, seed=1):
    """Paired by problem, all tries of a problem together. -> {arm: (share sooner, low, high, problems)}"""
    arms = sorted(dict.fromkeys(r["arm"] for r in rows), key=lambda a: a not in ("app", "Muse")); out, T, holes = {}, collections.defaultdict(lambda: collections.defaultdict(list)), set()
    for n, r in enumerate(rows):
        if r["cls"] == "late": continue
        t = NEVER * CAP if r["cls"] != "solved" else r["tokens"] if known is None or not r.get("thinking") else known.get(n)
        if t is None: holes.add(r["id"]); continue
        T[r["id"]][r["arm"]].append(math.log(max(1, min(t, NEVER * CAP))))
    V = [{a: sum(x) / len(x) for a, x in v.items()} for i, v in T.items() if i not in holes and set(v) >= set(arms)]; name = "KNOWING CLOCK" if known is not None else "TOTAL CLOCK"
    if len(V) < 5: print(name, "too few problems:", len(V)); return out
    share = lambda x: 100 * (1 - math.exp(-x)); D = ladder.draws(len(V), 4000, seed)
    for a in arms[1:]:
        d = [v[arms[0]] - v[a] for v in V]; s = sorted(sum(d[i] for i in x) / len(d) for x in D); lo, hi = s[100], s[3899]; out[a] = tuple(map(share, (sum(d) / len(d), lo, hi))) + (len(V),)
        print(f"{name} {a} against {arms[0]}: right answer {out[a][0]:+.1f}% sooner (95% {out[a][1]:+.1f} to {out[a][2]:+.1f}), {len(V)} problems, {sum(x != 0 for x in d)} of them say something ->", "SOONER" if lo > 0 else "LATER" if hi < 0 else "no difference shown", flush=True)
    return out


def book(path): return [json.loads(l) for l in Path(path).read_text("utf-8").split("\n")[:-1]] if Path(path).exists() else []      # only finished lines, the exam may be writing


def know(folder, port, minutes, exam, arms, out, over=None, at_once=16, judge=native.judge, pause=5):
    limit.setup(port); folder, end, lock = Path(folder), time.time() + float(minutes) * 60, threading.Lock(); left = lambda: end - time.time(); T = {t["id"]: t for t in json.loads((folder / "tasks.json").read_text("utf-8"))}; begun, known, starts = set(), {}, {}

    def one(n, r):
        arm, t = arms[r["arm"]], T[r["id"]]
        try:
            if left() < 60: return
            q = [dict(role="system", content=arm["line"])] * bool(arm.get("line")) + [dict(role="user", content=ladder.question(t))]
            start = limit.post(port, "/tokenize", dict(model="muse", messages=q, add_generation_prompt=True, chat_template_kwargs=arm["chat_template_kwargs"]))["tokens"]; head = limit.words(port, r["head"]) if r.get("head") else []; ids = head + limit.words(port, r["thinking"]); tests = json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8"))

            def right(place):
                if left() < 45: return None
                more, text, why = limit.write(port, arm["model"], start + ids[:len(head) + place] + limit.TURN, MOST, left()); code = code_block(limit.answer("to=user<|message|>" + text)) if why == "stop" else None
                return bool(code) and judge(t, tests, code)[0] == "solved", len(more)
            k = first(len(ids) - len(head), r["tokens"], right)
            if k is not None:
                with lock: known[n] = k; open(out, "a", encoding="utf-8").write(json.dumps(dict(n=n, id=r["id"], arm=r["arm"], tokens=r["tokens"], known=k)) + "\n")
        except Exception as e: print("clock:", r["id"], r["arm"], type(e).__name__, str(e)[:100], flush=True)
    with cf.ThreadPoolExecutor(at_once) as pool:
        jobs = []
        while left() > 60:
            done = over is None or Path(over).exists(); rows = book(exam); have = collections.defaultdict(set); [have[r["id"]].add(r["arm"]) for r in rows if r["cls"] != "late"]      # a problem is measured only when every arm has answered: never one side alone
            for n, r in enumerate(rows):
                if n not in begun and r["cls"] == "solved" and r.get("thinking") and have[r["id"]] >= set(arms): begun.add(n); jobs.append(pool.submit(one, n, r))
            if done and all(j.done() for j in jobs): break
            time.sleep(pause)
    print(f"CLOCK: {len(known)} of {len(begun)} right tries measured", flush=True); return known


def loaded(path): return {r["n"]: r["known"] for r in book(path)}


if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "know": know(a[0], int(a[1]), a[2], a[3], json.loads(Path(a[4]).read_text()), a[5], *a[6:7])
    else: rows = book(a[0]); read(rows); len(a) > 1 and Path(a[1]).exists() and read(rows, loaded(a[1])); print("CLOCK READ")
