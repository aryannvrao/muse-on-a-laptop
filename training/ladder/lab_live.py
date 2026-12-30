"""The lab inside the thought (lab.py) with fresh thoughts, for any card that holds the small Muse file (28 December 2026, loop round 7). Needs nothing from other runs.
The problems: the 22 older contest problems that Muse failed at least once in the practice of 28 December (43 problems, four tries each). Chosen by those old tries, so nothing measured here can favour one arm.
Every round, for every problem: Muse thinks a fresh thought to its end = arm "alone". Then, from the place where the bell rang in that same thought (known only from the text before it), a second end is written with the machine = arm "lab". No bell: the thought counts for both, but only in the line "all thoughts".
MARKS, fixed on 28 December before any run: those of lab.py (WORKS 60%; ALIVE +8 points and more in 90% of the draws), but 18 problems are enough, because there are only 22. If more than 5% of the pairs are cut off by the clock, the verdict is UNSURE.
python lab_live.py fetch FOLDER
python lab_live.py run FOLDER PORT MINUTES OUT.jsonl AT_ONCE [ROUNDS]"""
import concurrent.futures as cf, json, os, random, sys, threading, time
from pathlib import Path
import lab, ladder, limit, native
from answers import code_block
KNOWN = "808/E 55/C 641/G 1821/E 1404/B 773/C 1641/C 358/E 1198/D 1667/B 1506/G 1406/D 718/C 1988/D 1753/C 1830/B 459/E 1513/D 720/A 425/D 1985/H2 1132/D".split()
PAIR, NEED = 26000, 18      # words of a long pair


def fetch(folder):
    import practise; practise.choose = lambda rows, *_: [r for r in rows if r["id"] in KNOWN]; P = practise.prepare(folder, 1900, 2300, len(KNOWN)); print("missing:", sorted(set(KNOWN) - {t["id"] for t in P}), flush=True); assert len(P) >= NEED + 2


def place(text):
    """-> where the bell rings in the thought, or None. Only what Muse wrote before its answer counts; the letters per word are those of this thought up to there."""
    t = text.split("<|eom|>")[0]; return lab.place(t, 4.) if t else None


def run(folder, port, minutes, out, at_once, rounds=12, judge=native.judge, prove=native.prove, machine=lab.machine, seed=1):
    folder, end, lock = Path(folder), time.time() + float(minutes) * 60, threading.Lock(); prove(); limit.setup(port); os.chmod(folder / "tests", 0o700); left = lambda: end - time.time(); T = json.loads((folder / "tasks.json").read_text("utf-8")); level = ladder.EFFORT
    rows, times, cut, check = [], [], [0], cf.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)); print(f"{len(T)} problems, {at_once} at once, {left() / 60:.0f} minutes", flush=True)

    def pace(): return sum(w for w, _ in times) / sum(s for _, s in times) if len(times) >= 5 else None      # words a second in one lane

    def mark(n, k, t, arm, a, bell):
        code = code_block(a["text"])
        try: ok = bool(code) and judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code)[0] == "solved"
        except Exception as ex: print("judge:", type(ex).__name__, str(ex)[:80], flush=True); return
        with lock: rows.append(dict(n=n, id=t["id"], take=k, arm=arm, ok=ok, bell=bell, always=False, **{x: a[x] for x in ("words", "runs", "good")})); open(out, "a", encoding="utf-8").write(json.dumps(rows[-1] | dict(text=a["text"], thinking=a["thinking"])) + "\n")

    def one(x):
        n, k, t = x; v = pace()
        if left() < (PAIR / v if v else .4 * 60 * float(minutes)): return
        try:
            s = limit.post(port, "/tokenize", dict(model="muse", messages=[dict(role="user", content=ladder.question(t))], add_generation_prompt=True, chat_template_kwargs=dict(reasoning_effort=level)))["tokens"]; t0 = time.time(); a = lab.think(port, "muse", s, "", False, left); e = place(a["thinking"])
            with lock: times.append((a["words"], time.time() - t0))
            b = lab.think(port, "muse", s, a["thinking"][:e], True, left, machine) if e else None
        except Exception as ex:
            print("lost:", t["id"], k, type(ex).__name__, str(ex)[:90], flush=True)
            with lock: cut[0] += 1
            return
        check.submit(mark, n, k, t, "alone", a, bool(e)); e and check.submit(mark, n, k, t, "lab", b, True)
    J = [(t, k) for k in range(int(rounds)) for t in random.Random(seed + k).sample(T, len(T))]
    with cf.ThreadPoolExecutor(int(at_once)) as pool: list(pool.map(one, [(n, k, t) for n, (t, k) in enumerate(J)]))
    check.shutdown(wait=True); return report(rows, cut[0], pace())


def report(rows, cut=0, pace=None):
    by = {}; [by.setdefault(r["n"], {}).__setitem__(r["arm"], r) for r in rows]; P = [p for p in by.values() if "alone" in p and ("lab" in p or not p["alone"]["bell"])]; rang = [p for p in P if "lab" in p]; print(f"{len(P)} thoughts, the bell rang in {len(rang)}, cut off or lost {cut}" + (f", {pace:.1f} words a second in one lane" if pace else ""), flush=True)
    if not P: print("LAB NOTHING"); return "NOTHING"
    say = lab.report([r for p in rang for r in p.values()], NEED); lab.verdict([dict(p["alone"], arm="alone") for p in P] + [dict(p.get("lab", p["alone"]), arm="lab") for p in P], "ALL THOUGHTS")
    if cut > .05 * (len(P) + cut): print("LAB UNSURE: too many pairs were cut off"); return "UNSURE"
    return say


def show(out, many=3, most=1800):
    """A few experiments to read: what Muse asked the machine, what came back and how it went on."""
    for r in [r for r in map(json.loads, open(out, encoding="utf-8")) if r["arm"] == "lab"][:many]: t = r["thinking"]; i = t.find("The machine"); print(f"\n----- {r['id']}, solved: {r['ok']}, programs {r['good']}\n" + t[max(0, i - most * 2 // 3):i + most // 2], flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "fetch": fetch(a[1])
    else: os.nice(10); run(a[1], int(a[2]), float(a[3]), a[4], int(a[5]), *map(int, a[6:7])); show(a[4]); print("LAB DONE")
