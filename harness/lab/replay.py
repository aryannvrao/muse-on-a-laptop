"""Plays recorded runs again with this copy of the harness: python replay.py OUT.jsonl TAPES dry|live [FORKS.json|-] [TIMES] [LANES as a:b] [HOURS]
dry   no model: at which question does this harness ask something else? Without a fork the result is known.
live  from the forks in FORKS.json ({run: question}) the model goes on, TIMES times each. The unchanged harness gets the same forks, so both start from the same point.
Two harnesses: one copy of the folder each, started with its own PYTHONPATH."""
import json, os, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue

HERE = Path(__file__).parent
if (HERE.parent / "agent.py").exists():  # on the laptop; there lab/job.py, made for Linux, must not hide the harness's own
    sys.path[:0] = [str(HERE.parent), str(HERE.parent / "bench")]
else:
    sys.path.insert(0, str(HERE / "bench"))
import engine as eng
import fair  # its jobs join TASKS
import practice
import tape
from run import one
from tasks import TASKS


def jobs_of(file):
    """The practice jobs under the names lab.py gave them."""
    for i, j in enumerate(json.loads(Path(file).read_text("utf-8"))):
        practice.fetch(j["package"], j["version"])
        TASKS[f"{j['package']}-{i}"] = practice.Job(j, Path(file).name)


def go(name, file, out, lane=None, at=None, n=0, limit=2700):
    """One recorded run with this harness -> {run, task, fork, why, was, ok, ...}"""
    t, held = tape.load(file), []
    a, was = t["start"], t["end"]["result"]
    row = {"run": name, "n": n, "task": a["task"], "was": was["ok"], "was_written": was["written"]}

    def play(engine, folder, state):
        held.append(tape.Player(engine, t, folder, state, at=at, dry=lane is None))
        return held[0]
    try:
        r = one(a["mode"], a["task"], 0, out, None if lane is None else eng.Engine(lane=lane), limit, a["web"], play)
        row |= {k: r[k] for k in ("ok", "why", "steps", "written", "log")}
    except tape.Fork:
        pass
    p = held[0]
    return row | {"fork": p.fork, "asks": len(t["asks"]), "fork_why": p.why, "saved_words": sum(q["reply"]["timings"].get("predicted_n", 0) for q in t["asks"][:p.fork] if "reply" in q)}


def main():
    out, tapes, kind = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    forks = json.loads(Path(sys.argv[4]).read_text("utf-8")) if sys.argv[4:] and sys.argv[4] != "-" else None
    times, (first, last) = int((sys.argv[5:] or ["1"])[0]), map(int, (sys.argv[6:] or ["0:4"])[0].split(":"))
    end = time.time() + float((sys.argv[7:] or ["6"])[0]) * 3600
    for f in sorted(tapes.rglob("gym*.json"), key=lambda f: f.stat().st_size):  # of two with one name the larger holds the bug reports, too
        jobs_of(f)
    files = {f.parent.relative_to(tapes).as_posix(): f for f in sorted(tapes.rglob("tape.jsonl")) if not any(p == "copies" or p.endswith("-logs") for p in f.relative_to(tapes).parts)}  # not the replays themselves
    whole = {n for n, f in files.items() if f.read_text("utf-8").rstrip().rsplit("\n", 1)[-1].startswith('{"kind": "end"')}
    print(len(files), "recorded runs,", len(files) - len(whole), "of them not finished and left out", flush=True)
    todo = [(n, None, 0) for n in sorted(whole)] if kind == "dry" else [(n, forks[n], k) for k in range(times) for n in sorted(whole & set(forks))]
    free, lock, rows = Queue(), threading.Lock(), []
    [free.put(i) for i in range(first, last)]

    def work(x):
        if time.time() > end:
            return
        lane = free.get()
        try:
            r = go(x[0], files[x[0]], out.parent / f"{out.stem}-logs" / f"{x[0]}-{x[2]}", None if kind == "dry" else lane, x[1], x[2])
            with lock, open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(r) + "\n"); rows.append(r)
        except Exception:
            print("BROKEN", x, traceback.format_exc()[-500:], flush=True)
        finally:
            free.put(lane)
    with ThreadPoolExecutor(last - first) as pool:
        list(pool.map(work, todo))
    same = [r for r in rows if r["fork"] is None]
    print(f"{len(rows)} of {len(todo)} played | without a fork {len(same)}, the same result as recorded in {sum(r['ok'] == r['was'] for r in same)} | forks {len(rows) - len(same)}", flush=True)
    return len(rows) < len(todo)


if __name__ == "__main__":
    sys.exit(main())
