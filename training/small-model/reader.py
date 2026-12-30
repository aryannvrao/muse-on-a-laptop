"""Test 43f: did our lessons change the THINKING of the small model, or only when it hands in? Needs no card: the 204 exam puzzles of 43d (version 7) with both thoughts are saved.
Every thought is stopped at the same word (1,600 of 2,000) and ONE reader, the untrained Qwen3-1.7B (Q8, llama.cpp on processors), writes the answer from it, twice. A thought that ended by itself before that word keeps its own answer.
python reader.py FOLDER_WITH_SERVER MODEL.gguf MINUTES [reverse]
Marks, fixed 29 December 2026, 08:45, before any answer (per puzzle the share of right answers, trained minus untrained, 95% interval drawn over puzzles, all puzzles together):
 A THINKING     at least +3 points and the interval above 0: the trained thoughts are further along at the same word.
 B HANDING IN   the gain without the call (75 -> 110 of 204 solved) minus the gain with it: interval above 0 = at least part of the 17 points was only finishing in time.
 Both can be true. Neither = no verdict. Not counted: the look at word 800 (only a hint).
RESULT 43f, 29 December, 13:07, all 204: with the call 71.6 -> 74.3%, +2.7 (-2.2 to +7.6): A NOT SHOWN; without +17.2; the call takes away 14.5 (+7.6 to +21.1): B YES.
43g (PLACE=800), fixed 29 December 13:20, before any answer: the same at word 800, because at 1,600 the reader solves 93 to 98% of path, order and subsets (97 of 204 puzzles) from either thought, so nothing more could be seen there. FURTHER ALONG if at least +3 points and the 97.5% interval (second look at the same thoughts) above 0. It would mean that the trained thoughts get there sooner, not that they get further: at 1,600 the lead was not shown. It does not turn 43f around.
Known limits: the reader is the untrained model, which may read its own kind of thought better, so A is a little too strict; one thought per side and puzzle; a small model, not Muse.
Two copies may run at once, one in reverse order; their ROW lines are put together afterwards (python reader.py read LOG LOG)."""
import collections, concurrent.futures as cf, glob, json, os, random, re, subprocess, sys, time, urllib.request
from pathlib import Path
os.environ.update(OTHER="43d ", ONLY="mix-4", OLD_CARD="1", CARDS="2", LOOKED="43d", MODEL="Qwen/Qwen3-1.7B", MOST="2000", LEVELS="0,1"); HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "one")]
import games, loop
PORT, MAIN, HINT, ROOM, LANES = 8129, int(os.environ.get("PLACE") or 1600), 800, 500, 4; EDGE = .025 if MAIN == 1600 else .0125; mean = lambda v: sum(v) / max(1, len(v)); say = lambda *a: print(f"[{(time.time() - loop.T0) / 60:5.1f}]", *a, flush=True)


def puzzles():
    """The exam once more, made in the same order as in 43d, so that no puzzle differs."""
    ALL, K, N = list(games.LEARN | games.NEW), list(games.LEARN), list(games.NEW); R = {k: dict(zip((0, 1), v)) for k, v in loop.LOOKED["R"].items()}; loop.SEEN.clear(); loop.tasks("proof", K, {k: [1] for k in K}, 16); [loop.tasks(f"look{l}", [k], {k: [l]}, 10) for k in ALL for l in (0, 1)]
    hard = {k: [min((0, 1), key=lambda l: abs(R[k][l] - .5))] for k in ALL}; fits = lambda k: .15 <= R[k][hard[k][0]] <= .85; K, N = [k for k in K if fits(k)], [k for k in N if fits(k)]; loop.tasks("round1", K, hard, 240); return {t["id"]: t for t in loop.tasks("exam1", K, hard, 139) + loop.tasks("exam1new", N, hard, 41) + loop.school(24)[0]}


def ask(path, **body):
    for again in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800))
        except OSError as e: bad = e; time.sleep(5)
    raise bad


def stopped(thinking, place):
    """The first `place` words of a thought, ended at a paragraph if one is near. None = the thought was over before."""
    t = ask("/tokenize", content=thinking)["tokens"]
    if len(t) <= place: return None
    s = ask("/detokenize", tokens=t[:place])["content"]; p = s.rfind("\n\n", int(.85 * len(s))); return s[:p] if p > 0 else s


def judge(t, r, place, takes=2):
    """-> (share right, asked?)"""
    cut = stopped(r["thinking"], place)
    if cut is None and r["cls"] != "open": return float(r["cls"] == "solved"), False
    q = f"<|im_start|>user\n{t['q']}<|im_end|>\n<|im_start|>assistant\n<think>\n{cut or r['thinking']}\n</think>\n\n"; A = [ask("/completion", prompt=q, n_predict=ROOM, temperature=.6, top_p=.95, top_k=20, min_p=0, repeat_penalty=1., seed=1000 * k + 7, cache_prompt=True, stop=["<|im_end|>"]) for k in range(takes)]
    return mean([a.get("stop_type") != "limit" and games.right(t["kind"], t["key"], games.answer(a["content"])) for a in A]), True


def gain(d, draws=4000):
    R = random.Random(1); m = sorted(mean(R.choices(d, k=len(d))) for _ in range(draws)); return 100 * mean(d), 100 * m[int(EDGE * draws)], 100 * m[int((1 - EDGE) * draws) - 1]


def report(rows, whole):
    """rows: {id: [untrained, trained, asked, asked, raw untrained, raw trained]}"""
    text = lambda g: f"{g[0]:+.1f} ({g[1]:+.1f} to {g[2]:+.1f})"; kind = collections.defaultdict(list); [kind[i.split("/")[1]].append(v) for i, v in rows.items()]
    for k, v in sorted(kind.items()): say(f"  {k:11} {len(v):3}: with the call {mean([x[0] for x in v]):.0%} -> {mean([x[1] for x in v]):.0%} | without {mean([x[4] for x in v]):.0%} -> {mean([x[5] for x in v]):.0%}")
    v = list(rows.values()); a, raw, b = gain([x[1] - x[0] for x in v]), gain([x[5] - x[4] for x in v]), gain([(x[5] - x[4]) - (x[1] - x[0]) for x in v])
    say(f"{len(v)} puzzles | with the call {mean([x[0] for x in v]):.1%} -> {mean([x[1] for x in v]):.1%}: {text(a)} | without {mean([x[4] for x in v]):.1%} -> {mean([x[5] for x in v]):.1%}: {text(raw)} | the call takes away {text(b)}")
    if whole: say("VERDICT A THINKING:" if MAIN == 1600 else "VERDICT 43g FURTHER ALONG:", "YES" if a[0] >= 3 and a[1] > 0 else "NOT SHOWN", "| B HANDING IN:", "YES" if b[1] > 0 else "NOT SHOWN")
    return a, b


def read(logs):
    rows = {}
    for f in logs:
        for m in re.finditer(r"ROW (\{.*?\})", Path(f).read_text("utf-8")): x = json.loads(m[1]); rows.setdefault(x["id"], x["v"])
    report(rows, len(rows) >= 200)


def main(server, model, minutes, *order):
    files = {Path(f).name: f for f in glob.glob(os.environ.get("SAVED", "/kaggle/input") + "/**/*.jsonl", recursive=True)}; saved = {(r["who"], r["id"]): r for n in ("early.jsonl", "exam1.jsonl") for r in map(json.loads, open(files[n], encoding="utf-8")) if r["set"] == "exam1"}; T = puzzles(); ids = sorted({i for _, i in saved}); assert set(ids) == set(T), (len(ids), len(T), sorted(set(ids) ^ set(T))[:6])
    over = [(i, r) for (_, i), r in saved.items() if r["cls"] != "open"]; same = mean([games.right(T[i]["kind"], T[i]["key"], games.answer(r["text"])) == (r["cls"] == "solved") for i, r in over]); say(f"{len(ids)} puzzles made again, {len(over)} finished answers marked as before: {same:.1%}"); assert same == 1, "these are not the same puzzles"
    log = open("/tmp/server.log", "w") if os.path.isdir("/tmp") else subprocess.DEVNULL; p = subprocess.Popen([server, "-m", model, "-c", str(LANES * 3072), "-np", str(LANES), "-t", str(os.cpu_count()), "--host", "127.0.0.1", "--port", str(PORT)], stdout=log, stderr=subprocess.STDOUT); t1 = time.time()
    while True:
        try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3); break
        except OSError: assert p.poll() is None and time.time() - t1 < 600, "the reader did not start: " + (open("/tmp/server.log").read()[-1500:] if os.path.exists("/tmp/server.log") else ""); time.sleep(2)
    say("reader ready"); random.Random(43).shuffle(ids); ids = ids[::-1] if "reverse" in order else ids; rows, hint, stop = {}, {}, time.time() + 60 * (minutes - (time.time() - loop.T0) / 60)

    def one(i, place, into, takes):
        if time.time() > stop: return
        a, b = saved["", i], saved["mix-4", i]; (x, m), (y, n) = judge(T[i], a, place, takes), judge(T[i], b, place, takes); into[i] = [x, y, m, n, float(a["cls"] == "solved"), float(b["cls"] == "solved")]
        if into is rows:
            say("ROW", json.dumps(dict(id=i, v=into[i])))
            if len(rows) % 20 == 0: report(dict(rows), False)
    try:
        for place, into, takes in ((MAIN, rows, 2), (HINT, hint, 1))[:2 if MAIN != HINT else 1]:
            with cf.ThreadPoolExecutor(LANES) as pool: list(pool.map(lambda i: one(i, place, into, takes), ids))
            say(f"stopped at word {place}, {sum(v[2] for v in into.values())} untrained and {sum(v[3] for v in into.values())} trained thoughts were asked:"); report(into, into is rows and len(rows) == len(ids)) if into else None
    finally: p.kill()
    say("READER DONE")


if __name__ == "__main__": read(sys.argv[2:]) if sys.argv[1] == "read" else main(sys.argv[1], sys.argv[2], float(sys.argv[3]), *sys.argv[4:])
