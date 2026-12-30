"""Stops Muse's finished thoughts where Muse itself says that the solution stands (says.py) and early on, demands the answer there and has it tested: raw material for "stop or go" (one/stopgo.py).
LAST CALL (28 December, round 9, before any run): every thought that was cut off is asked for its answer just before the cut, first of all. This morning 14 of 46 such thoughts were already writing the answer or the program. A right answer there = the failure was only the handing in: a "stop" lesson on a problem that Muse otherwise loses.
python demand.py FOLDER PORT MINUTES TRIES.jsonl OUT.jsonl [AT_ONCE]      after practise.py, with the same server and the same MUSE_WHO. Only on Kaggle and Colab, only older contests."""
import collections, concurrent.futures as cf, json, os, random, sys, threading, time
from pathlib import Path
import ladder, limit, native, says
from answers import code_block
EARLY, LATE, MOST, TAKES = .2, .95, 3000, 2
ROOM = int(os.environ.get("MUSE_LONGEST") or 16384) - 1700      # words of a thought that still fit into a lesson: longest lesson less question and template


def spots(thinking, most=4, cut=0):
    """Own words first; one early place, where the answer should still be wrong ("go"); without own words fixed shares. cut = words of a thought that was cut off: just before the cut (the last call, always the last place), and up to three places that still fit into a lesson."""
    ends = [i for i in range(300, len(thinking) - 300) if thinking.startswith("\n\n", i)]; near = lambda s: min(ends, key=lambda e: abs(e - s * len(thinking)))
    if not ends: return []
    if cut:
        end, fits = near(LATE), ROOM / cut * len(thinking); own = [p for p, _ in says.places(thinking, 10 ** 6) if p <= min(end, fits)]; near_fit = near(fits / len(thinking) - .01); out = [end] + [near_fit] * (near_fit < end and near_fit <= fits)
        for p in own[-1:] + own[:1]:
            if all(abs(p - q) >= 1200 for q in out): out.append(p)
        return sorted(out)
    own = [p for p, _ in says.places(thinking, most) if p <= len(thinking) - 300]; more = [near(s) for s in ((EARLY,) if len(own) > 1 else (EARLY, .4, .6, .8))]; out = []
    for p in sorted(own + more):
        if p in own or all(abs(p - q) >= 1200 for q in own + out): out.append(p)
    return out


def chosen(rows, per_problem=2, seed=1):
    by = collections.defaultdict(list); [by[r["id"]].append((n, r)) for n, r in enumerate(rows) if r["cls"] in ("solved", "open") and r.get("thinking")]; out = []
    for i, v in sorted(by.items()): random.Random(f"{seed} {i}").shuffle(v); v.sort(key=lambda x: x[1]["cls"] != "solved"); out += v[:per_problem]
    random.Random(seed).shuffle(out); return out      # if the time runs out, no kind of problem is preferred


def main(folder, port, minutes, tries, out, at_once=64, judge=native.judge, prove=native.prove):
    prove(); limit.setup(port); folder, end, lock, S = Path(folder), time.time() + float(minutes) * 60, threading.Lock(), []; left = lambda: end - time.time(); who = dict(model="muse", level=ladder.EFFORT, line="") | json.loads(os.environ.get("MUSE_WHO") or "{}")
    T = {t["id"]: t for t in json.loads((folder / "tasks.json").read_text("utf-8"))}; rows = [json.loads(l) for l in open(tries, encoding="utf-8")]; C = chosen(rows); check = cf.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)); heads = {}
    size = lambda r: 0 if r["cls"] != "open" else r["tokens"] * len(r["thinking"]) / max(1, len(r["thinking"]) + len(r.get("text") or "")); X = [(n, r, spots(r["thinking"], cut=size(r))[-1:]) for n, r in enumerate(rows) if r["cls"] == "open" and r.get("thinking")]; X = [(n, r, p[0]) for n, r, p in X if p]; have = {(n, p) for n, _, p in X}; last = len(X); X += [(n, r, p) for n, r in C for p in spots(r["thinking"], cut=size(r)) if (n, p) not in have]; print(f"{len(C)} thoughts, {len(X)} places, the first {last} are last calls, {TAKES} answers each, {left() / 60:.0f} minutes", flush=True)

    def head(t):      # the question and what stands before the first word of a thought, in the model's own way of writing
        q = [dict(role="system", content=who["line"])] * bool(who["line"]) + [dict(role="user", content=ladder.question(t))]; s = limit.post(port, "/tokenize", dict(model="muse", messages=q, add_generation_prompt=True, chat_template_kwargs=dict(reasoning_effort=who["level"])))["tokens"]; b = limit.write(port, who["model"], s, 16, 120)[1]; k = b.index("<|message|>") + len("<|message|>"); return s + limit.words(port, b[:k])

    def mark(n, r, p, at, ids, text, why):
        code = code_block(limit.answer(text)) if why == "stop" else None
        try: c = judge(T[r["id"]], json.loads((folder / "tests" / (r["id"].replace("/", "-") + ".json")).read_text("utf-8")), code)[0] if code else "open"
        except Exception as e: print("judge:", type(e).__name__, str(e)[:80], flush=True); return
        with lock: S.append(dict(n=n, id=r["id"], take=r.get("take"), first=r["cls"], place=p, share=p / len(r["thinking"]), at=at, ok=c == "solved", cls=c, cost=len(ids), text=limit.answer(text))); open(out, "a", encoding="utf-8").write(json.dumps(S[-1]) + "\n")

    def one(x):
        n, r, p = x
        if left() < 90: return
        try:
            with lock: h = heads.get(r["id"])
            if h is None: h = heads[r["id"]] = head(T[r["id"]])
            ids = limit.words(port, r["thinking"][:p])
            for _ in range(TAKES): more, text, why = limit.write(port, who["model"], h + ids + limit.TURN, MOST, left()); check.submit(mark, n, r, p, len(ids), more, "to=user<|message|>" + text, why)
        except Exception as e: print("no answer:", r["id"], type(e).__name__, str(e)[:90], flush=True)
    with cf.ThreadPoolExecutor(int(at_once)) as pool: list(pool.map(one, X))
    check.shutdown(wait=True); return report(S)


def report(S):
    print(f"DEMANDED EARLY: {len(S)} answers, {sum(s['cost'] for s in S)} words")
    for first in ("solved", "open"):
        R = [s for s in S if s["first"] == first]; bins = [(a / 10, [s["ok"] for s in R if a <= 10 * s["share"] < a + 2]) for a in range(0, 10, 2)]; print(f"   thoughts that ended {first}: {len({s['n'] for s in R})}, right by share of the thought", {f"{a:.1f}-{a + .2:.1f}": f"{sum(b)}/{len(b)}" for a, b in bins if b}, flush=True)
    late = {}
    for s in S:
        if s["first"] == "open": late.setdefault(s["n"], {}).setdefault(s["place"], []).append(s["ok"])
    if late: L = [v[max(v)] for v in late.values()]; print(f"   LAST CALL: {len(L)} thoughts that were cut off, a right answer at the end in {sum(any(v) for v in L)}, every time in {sum(all(v) for v in L)}", flush=True)
    by = collections.defaultdict(lambda: collections.defaultdict(list)); [by[s["n"]][s["place"]].append(s["ok"]) for s in S if s["first"] == "solved"]
    early = [min((p for p in P if all(all(P[q]) for q in P if q >= p)), default=None) for P in by.values()]; share = {(s["n"], s["place"]): s["share"] for s in S}; W = [share[n, p] for n, p in zip(by, early) if p is not None]
    if by: print(f"   right thoughts whose answer already stood at one of the places and stayed right: {len(W)} of {len(by)}, on average after {sum(W) / max(1, len(W)):.0%} of the thought", flush=True)
    return S


def found(tries, demanded):
    """-> [(try, {place: [(right?, answer)]})] for stopgo.build"""
    rows = [json.loads(l) for l in open(tries, encoding="utf-8")]; M = collections.defaultdict(lambda: collections.defaultdict(list))
    for s in map(json.loads, open(demanded, encoding="utf-8")): M[s["n"]][s["place"]].append((s["ok"], s["text"]))
    return [(rows[n], dict(m)) for n, m in sorted(M.items())]


if __name__ == "__main__": a = sys.argv[1:]; os.nice(10); main(a[0], int(a[1]), float(a[2]), a[3], a[4], *map(int, a[5:6])); print("DEMAND DONE")
