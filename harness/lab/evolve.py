"""Round after round, Muse improves the program it runs in: python evolve.py STATE TAPES NEW_JOBS.json [HOURS] [LANES] [PROPOSALS]
STATE keeps everything between two sessions: first/ (the start), best/ (the harness of now), tried.md, ledger.jsonl.
One round: failures of best -> proposals of Muse -> dry play -> old and new side by side from the forks -> the winner and best on NEW jobs -> keep or not.
Two improvers work on the same start: Muse in the first harness and Muse in the best one; changes written by hand can compete as a third (extra). If the second finds more, the loop improves its own improving.
Only the gain on new jobs counts for the meter. The exams, the judge, the recorder and the safety rules are not part of what may change. Nothing here touches the Muse app."""
import collections, json, math, os, random, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE if (HERE / "agent.py").exists() else HERE.parent
sys.path[:0] = [str(ROOT), str(ROOT / "bench"), str(HERE)]  # the harness first: lab/job.py, made for Linux, must not hide its own
import loop
import selfwork


def read(f): return [json.loads(l) for l in f.read_text("utf-8").splitlines() if l.strip()] if f.exists() else []


def env(root): return {**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (root, root / "bench", root / "lab"))), "PYTHONHASHSEED": "0", "PYTHONIOENCODING": "utf-8"}


def tool(root, name, *a): return subprocess.Popen([sys.executable, "-X", "utf8", "-u", str(loop.LAB(root) / name), *map(str, a)], cwd=root, env=env(root))


def on_new_jobs(old, new, seed=1):
    """Paired by job: the gain in points with its spread. The only number that counts."""
    per = collections.defaultdict(lambda: ([], []))
    for k, R in enumerate((old, new)):
        for r in R:
            per[r["task"]][k].append((r["ok"], r["written"]))
    J = [[sum(x[i] for x in v) / len(v) for v in (a, b) for i in (0, 1)] for a, b in per.values() if a and b]
    n, rnd = len(J), random.Random(seed)
    if not n:
        return {"jobs": 0, "points": 0, "se": 99, "before": 0, "words_percent": 0}
    gain = lambda I: 100 * sum(J[i][2] - J[i][0] for i in I) / len(I)
    draws = [gain([rnd.randrange(n) for _ in range(n)]) for _ in range(2000)]
    m = sum(draws) / len(draws)
    # at least the spread of a single changed job: a bootstrap over equal differences would claim certainty
    return {"jobs": n, "points": round(gain(range(n)), 2), "se": round(max((sum((d - m) ** 2 for d in draws) / len(draws)) ** .5, 100 / n), 2),
            "before": round(100 * sum(j[0] for j in J) / n, 1), "words_percent": round(100 * (sum(j[3] for j in J) / max(1, sum(j[1] for j in J)) - 1), 1)}


def accept(turn, fresh):
    """Proven at the forks, and both together still above 0 with a gain on the new jobs as well."""
    a, b = turn["points"], (turn["high"] - turn["low"]) / 3.92 or .01
    w, v = 1 / b ** 2, 1 / fresh["se"] ** 2
    both, se = (a * w + fresh["points"] * v) / (w + v), (w + v) ** -.5
    return bool(turn["keep"] and fresh["points"] > 0 and both - 1.96 * se > 0 and fresh["words_percent"] <= 10)


def growth(ledger):
    """Gain of round i = a * r**i, in log-odds per GPU hour, so that rounds with harder jobs compare. r < 1: the loop runs dry, r > 1: it speeds up."""
    G, S = [], []
    for x in ledger:
        p = min(max(x["fresh"]["before"] / 100, .05), .95) if x.get("fresh") else .5
        u = 1 / (100 * p * (1 - p) * max(x["hours"], .1))
        G.append((x["fresh"]["points"] if x["kept"] else 0) * u); S.append((x["fresh"]["se"] if x.get("fresh") else 1.0) * u)
    if len(G) < 3 or not any(G):
        return {"rounds": len(G), "says": "too few rounds to tell"}
    L = []
    for k in range(20, 261):
        r = k / 100
        a = max(0, sum(r ** i * g / s ** 2 for i, (g, s) in enumerate(zip(G, S))) / sum(r ** (2 * i) / s ** 2 for i, s in enumerate(S)))
        L.append((sum(((g - a * r ** i) / s) ** 2 for i, (g, s) in enumerate(zip(G, S))), r))
    best = min(L); ok = [r for c, r in L if c <= best[0] + 3.84]
    return {"rounds": len(G), "factor": best[1], "low": min(ok), "high": max(ok), "says": "SPEEDS UP" if min(ok) > 1 else "slows down" if max(ok) < 1 else "not proven either way"}


def improvers(ledger):
    """What came of the proposals of each improver: is the better harness also the better improver?"""
    T = collections.defaultdict(lambda: [0, 0, 0.0])
    for x in ledger:
        for c in x["proposals"]:
            t = T[c["by"]]; t[0] += 1; t[1] += bool(c.get("keep")); t[2] += max(c.get("points") or 0, 0)
    return {k: {"proposals": n, "proven": k_, "points_per_proposal": round(p / n, 2)} for k, (n, k_, p) in T.items()}


def play(names, lanes, times, out, jobs, hours=9.0):
    """This harness on jobs in full, every run recorded."""
    import engine as eng, replay, run
    for f in jobs:
        replay.jobs_of(f)
    free, end = list(range(*lanes)), time.time() + hours * 3600

    def work(n):
        if time.time() > end:
            return
        lane = free.pop()
        try:
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(run.one("full", n, 0, out.parent / out.stem, eng.Engine(lane=lane), 2700)) + "\n")
        except Exception as e:
            print("BROKEN", n, type(e).__name__, str(e)[:200], flush=True)
        finally:
            free.append(lane)
    with ThreadPoolExecutor(len(free)) as pool:
        list(pool.map(work, names * times))


def one_round(state, tapes, new, hours=8.0, lanes=10, count=8):
    began, ledger, best, first = time.time(), read(state / "ledger.jsonl"), state / "best", state / "first"
    for d in (first, best):
        if not d.exists():
            loop.copy_with({"name": d.name, "edits": []}, state) if ROOT != d else None
    k, half, tried = len(ledger) + 1, lanes // 2, state / "tried.md"
    out = state / f"round-{k}"
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    tried.touch()
    (out / "none.json").write_text("[]")
    tool(best, "loop.py", "dry", tapes, out / "look", out / "none.json").wait()
    who = [("best", best, f"0:{half}"), ("first", first, f"{half}:{lanes}")] if k > 1 else [("best", best, f"0:{lanes}")]
    P = [tool(root, "selfwork.py", best, out / "look" / "failed.md", tried, out / f"by-{w}.json", count // len(who), ls, k, w) for w, root, ls in who]
    [p.wait() for p in P]
    C = [c for w, _, _ in who if (out / f"by-{w}.json").exists() for c in json.loads((out / f"by-{w}.json").read_text("utf-8"))]
    C += [{**c, "by": "claude"} for c in new.get("extra", []) if c["name"] not in {p["name"] for x in ledger for p in x["proposals"]}]  # stronger models find better changes (2612.06167)
    row = {"round": k, "kept": None, "proposals": [{x: c[x] for x in ("name", "by", "why")} for c in C], "fresh": None}
    if C:
        (out / "changes.json").write_text(json.dumps(C), "utf-8")
        tool(best, "loop.py", "dry", tapes, out / "turn", out / "changes.json").wait()
        meets = {c["name"]: len(json.loads(f.read_text())) if (f := out / "turn" / f"forks-{c['name']}.json").exists() else 0 for c in C}
        live = [c for c in C if meets[c["name"]] >= 2]
        for r in row["proposals"]:
            r["meets"] = meets[r["name"]]
        if live:
            (out / "live.json").write_text(json.dumps(live), "utf-8")
            left = hours - (time.time() - began) / 3600
            tool(best, "loop.py", "live", tapes, out / "turn", out / "live.json", 2, lanes, max(.1, .6 * left / len(live))).wait()
        for r in row["proposals"]:
            r |= json.loads(f.read_text()) or {} if (f := out / "turn" / f"verdict-{r['name']}.json").exists() else {}
        won = max((r for r in row["proposals"] if r.get("keep")), key=lambda r: r["low"], default=None)
        if won:
            used = {n for x in ledger for n in x.get("jobs_used", [])}
            names = [n for n in new["names"] if n not in used][:new.get("per_round", 40)]
            left = max(.1, hours - (time.time() - began) / 3600)
            two = [tool(root, "evolve.py", "--play", ",".join(names), ls, 2, out / f"new-{w}.jsonl", left, *new["files"]) for w, root, ls in (("old", best, f"0:{half}"), ("new", out / "turn" / "copies" / won["name"], f"{half}:{lanes}"))]
            [p.wait() for p in two]
            for w in ("old", "new"):  # these runs are the recordings of the next round
                (out / f"new-{w}").mkdir(exist_ok=True); [shutil.copy2(f, out / f"new-{w}") for f in new["files"]]
            row |= {"fresh": on_new_jobs(read(out / "new-old.jsonl"), read(out / "new-new.jsonl")), "jobs_used": names, "winner": won["name"]}
            if row["fresh"]["jobs"] and accept(won, row["fresh"]):
                row["kept"] = won["name"]
                shutil.copytree(best, state / f"best-before-{k}"); shutil.rmtree(best); shutil.copytree(out / "turn" / "copies" / won["name"], best)
        with open(tried, "a", encoding="utf-8") as f:
            for r in row["proposals"]:
                f.write(f"- {r['name']}: {r['why'][:300]} -> " + ("KEPT" if r["name"] == row["kept"] else f"met {r.get('meets', 0)} runs, {r.get('points', 0):+.1f} points, " + ("useless" if r.get("high", 0) < 1 else "not proven")) + "\n")
    row["next"] = f"round-{k}/new-{'new' if row['kept'] else 'old'}" if row["fresh"] else ledger[-1].get("next") if ledger else None
    row["hours"] = round((time.time() - began) / 3600, 3)
    with open(state / "ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    ledger.append(row)
    print(f"ROUND {k}: {len(C)} proposals, kept: {row['kept'] or 'none'} | new jobs: {row['fresh']}\nmeter: {growth(ledger)}\nimprovers: {improvers(ledger)}\nALL DONE", flush=True)
    return row


if __name__ == "__main__":
    selfwork.only_on_kaggle()
    if sys.argv[1] == "--play":
        names, lanes, times, out, hours = sys.argv[2:7]
        play(names.split(","), tuple(map(int, lanes.split(":"))), int(times), Path(out), sys.argv[7:], float(hours))
    else:
        a = sys.argv[4:] + ["8", "10", "8"][len(sys.argv[4:]):]
        one_round(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), json.loads(Path(sys.argv[3]).read_text("utf-8")), float(a[0]), int(a[1]), int(a[2]))
