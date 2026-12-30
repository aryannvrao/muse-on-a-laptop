"""Test 51, first half, "click lessons": from a place shortly before the answer clicks (or slips) in a saved thought, the model writes eight short continuations of the same length. Each is marked by the dial of meter.py: asked for its answer at once, not written to the end. Needs no card.
python forks.py SERVER MODEL.gguf MINUTES      places come from PLACES (json: [["round1-46/path", take, word, "click2" | "click4" | "slip"], ...]); every place with its eight forks is one line of OUT
lessons(rows): pairs for ../one/fit.py, same beginning, about the same length: a fork that leads to the right answer against one that does not. A fork that ends the thought by itself is left out, so "finish sooner" cannot be learned here."""
import collections, concurrent.futures as cf, glob, json, math, os, random, subprocess, sys, time, urllib.request
from pathlib import Path
import meter
from meter import ask, cuts, games, loop, mean, say
MANY, SURE, LAST = 8, .8, 1700
KINDS = {"slip": (1, 200), "click2": (2, 300), "click4": (4, 500)}      # readings (about 100 words each) between the place and the change, words of one fork. One reading before a click all eight forks find it (first trial, 24 of 24), so nothing can be learned there


def turn(r, j):      # what a reading says: 1 = knows it, 0 = does not
    return bool(r["look"][j][1] and r["look"][j][2] >= .5)


def places(rows, per_puzzle=4):
    """Rows of meter.py -> places to fork from. Click: the answer is not known at one reading and known at the next two. Slip: known at two readings, then not at the next two. First one place for every puzzle, then the second ..."""
    by = collections.defaultdict(list)
    for r in sorted(rows, key=lambda r: (r["id"], r["take"])):
        K = [turn(r, j) for j in range(len(r["look"]))]
        found = [(j, k) for j in range(1, len(K) - 1) if K[j] and K[j + 1] for k in ("click2", "click4") if j >= KINDS[k][0] and not any(K[j - KINDS[k][0]:j])] + [(j, "slip") for j in range(2, len(K) - 1) if K[j - 2] and K[j - 1] and not K[j] and not K[j + 1]]
        by[r["id"]] += [(r["id"], r["take"], at, k) for j, k in found for at in [r["look"][j - KINDS[k][0]][0]] if at <= LAST]
    for i, v in by.items(): random.Random(i).shuffle(v); by[i] = [x for _, x in sorted((sum(y[1] == x[1] for y in v[:n]), x) for n, x in enumerate(v))]      # both thoughts of a puzzle before the second place of one thought
    return [v[k] for k in range(per_puzzle) for v in by.values() if len(v) > k]


def forks(t, r, p, kind, seed):
    """-> [[token numbers up to the last line end, right?, chance, answer, ended by itself?], ...]"""
    w = lambda s: ask("/tokenize", content=s, parse_special=True)["tokens"]; T = ask("/tokenize", content=r["thinking"], with_pieces=False)["tokens"]; start = w(f"<|im_start|>user\n{t['q']}<|im_end|>\n<|im_start|>assistant\n<think>\n") + T[:p]; tail, end = w("\n</think>\n\nAnswer:"), w("</think>")[0]
    A = ask("/completion", prompt=start, n_cmpl=MANY, n_predict=KINDS[kind][1], temperature=.6, top_p=.95, top_k=20, min_p=0., repeat_penalty=1., seed=seed, return_tokens=True, cache_prompt=True); A = A if isinstance(A, list) else [A]; assert len(A) == MANY, f"{len(A)} continuations instead of {MANY}"

    def read(a):
        ids = a["tokens"]; over = end in ids or a.get("stop_type") == "eos"; ids = ids[:ids.index(end)] if end in ids else ids
        if not over: text = [x["piece"] if isinstance(x["piece"], str) else "" for x in (ask("/tokenize", content=a["content"], with_pieces=True)["tokens"])]; ids = ids[:cuts(text, len(text))[0]] if len(text) == len(ids) and text else ids
        b = ask("/completion", prompt=start + ids + tail, n_predict=meter.ROOM, temperature=0, n_probs=1, cache_prompt=True, repeat_penalty=1., stop=["\n", "<|im_end|>"]); said = b["content"].strip(); whole = b.get("stop_type") != "limit"; s = [x["logprob"] for x in b["completion_probabilities"]]
        return [ids, int(whole and games.right(t["kind"], t["key"], games.answer("Answer: " + said))), round(math.exp(sum(s)), 4) if said and whole else 0., said[:60], int(over)]
    with cf.ThreadPoolExecutor(MANY) as pool: return list(pool.map(read, A))


def lessons(rows, per_place=2, seed=51):
    """-> [(row, good fork, bad fork)]: right and sure against wrong, from the same place, every fork once"""
    out = []
    for r in rows:
        good, bad = [f for f in r["forks"] if f[1] and f[2] >= SURE and not f[4]], [f for f in r["forks"] if not f[1] and not f[4]]; g = random.Random(f"{seed} {r['id']} {r['take']} {r['at']}"); g.shuffle(good); g.shuffle(bad); out += [(r, a, b) for a, b in list(zip(good, bad))[:per_place]]
    return out


def main(server, model, minutes):
    find = lambda name: next(iter(glob.glob(os.environ.get("SAVED", "/kaggle/input") + "/**/" + name, recursive=True))); by = {(r["id"], r["take"]): r for r in map(json.loads, open(find("round1.jsonl"), encoding="utf-8"))}; T = meter.puzzles(); todo = json.loads(Path(os.environ["PLACES"]).read_text("utf-8")); out = Path(os.environ["OUT"]); say(f"{len(todo)} places in {len({x[0] for x in todo})} puzzles, {MANY} forks each each")
    log = open("/tmp/server.log", "w") if os.path.isdir("/tmp") else subprocess.DEVNULL; p = subprocess.Popen([server, "-m", model, "-c", str(MANY * 2900), "-np", str(MANY), "-t", str(os.cpu_count()), "--cache-ram", "0", "--host", "127.0.0.1", "--port", str(meter.PORT)], stdout=log, stderr=subprocess.STDOUT); t1 = time.time()
    while True:
        try: urllib.request.urlopen(f"http://127.0.0.1:{meter.PORT}/health", timeout=3); break
        except OSError: assert p.poll() is None and time.time() - t1 < 600, "the server did not start: " + (open("/tmp/server.log").read()[-1500:] if os.path.exists("/tmp/server.log") else ""); time.sleep(2)
    say("server ready"); stop, done, split = time.time() + 60 * float(minutes), 0, collections.Counter()
    try:
        for n, (i, k, at, kind) in enumerate(todo):
            if time.time() > stop: say("time is up"); break
            F = forks(T[i], by[i, k], at, kind, 1000 * n + 51); row = dict(id=i, take=k, at=at, kind=kind, forks=F); open(out, "a", encoding="utf-8").write(json.dumps(row) + "\n"); done += 1; good, bad = sum(f[1] and f[2] >= SURE and not f[4] for f in F), sum(not f[1] and not f[4] for f in F); split[kind, "places"] += 1; split[kind, "with a lesson"] += bool(good and bad); split[kind, "lessons"] += len(lessons([row])); split[kind, "right"] += sum(f[1] for f in F); split["different"] += len({tuple(f[0]) for f in F})
            say("FORK", json.dumps([i, k, at, kind, "".join("e" if f[4] else "+" if f[1] and f[2] >= SURE else "?" if f[1] else "-" for f in F)])); say(f"{done} of {len(todo)} places", {" ".join(q) if isinstance(q, tuple) else q: v for q, v in split.items()}) if done % 20 == 0 else None
    finally: p.kill()
    say(f"FORKS DONE: {done} of {len(todo)} places,", {" ".join(q) if isinstance(q, tuple) else q: v for q, v in split.items()})


if __name__ == "__main__": main(*sys.argv[1:4])
