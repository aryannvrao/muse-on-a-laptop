"""Test 49, "the mind reader": can an unfinished thought be read, at any word, and how far can the reading be trusted? Needs no card.
The 240 practice puzzles of 43d (version 7) with two thoughts each are saved. The same untrained Qwen3-1.7B reads every thought again; every STEP words it is made to say "Answer:" at once. Only the few words of the answer are written; its chance is the reading. The thought itself is not changed.
python meter.py FOLDER_WITH_SERVER MODEL.gguf MINUTES PART/PARTS          python meter.py read LOG LOG ...
Marks and rules: invention-mind-reader.md, fixed before any answer."""
import collections, concurrent.futures as cf, glob, json, math, os, random, re, subprocess, sys, time, urllib.request
from pathlib import Path
os.environ.update(OTHER="43d ", ONLY="mix-4", OLD_CARD="1", CARDS="2", LOOKED="43d", MODEL="Qwen/Qwen3-1.7B", MOST="2000", LEVELS="0,1"); HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "one")]
import games, loop
PORT, STEP, MOST, LANES, ROOM, NEAR = 8131, 100, 2000, 4, 48, 50; mean = lambda v: sum(v) / max(1, len(v)); say = lambda *a: print(f"[{(time.time() - loop.T0) / 60:5.1f}]", *a, flush=True)
COST, DUO = 9, .69      # words of time that one reading costs a lane; speed of each of two lanes on the laptop, measured 28 December (1.38 together)
SURE = (.5, .7, .8, .9, .95, .99)


def puzzles():
    """The practice of 43d once more, made in the same order, so that no puzzle differs."""
    ALL, K = list(games.LEARN | games.NEW), list(games.LEARN); R = {k: dict(zip((0, 1), v)) for k, v in loop.LOOKED["R"].items()}; loop.SEEN.clear(); loop.tasks("proof", K, {k: [1] for k in K}, 16); [loop.tasks(f"look{l}", [k], {k: [l]}, 10) for k in ALL for l in (0, 1)]
    hard = {k: [min((0, 1), key=lambda l: abs(R[k][l] - .5))] for k in ALL}; return {t["id"]: t for t in loop.tasks("round1", [k for k in K if .15 <= R[k][hard[k][0]] <= .85], hard, 240)}


def ask(path, **body):
    for again in range(3):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=1800))
        except OSError as e: bad = e; time.sleep(5)
    raise bad


def cuts(pieces, step=STEP, near=NEAR):
    """Every `step` words, moved back to the last line end (else sentence end) if one is near: a number must not be cut in two."""
    out = []
    for m in range(step, len(pieces) + step, step):
        m = min(m, len(pieces)); back = range(m, max(m - near, 0), -1); p = next((i for i in back if "\n" in pieces[i - 1]), None) or next((i for i in back if pieces[i - 1].endswith((".", "?", "!"))), m)
        if not out or p > out[-1]: out.append(p)
    return out


def look(t, r, lane):
    """-> words of the thought, [[words, right?, chance, answer], ...]"""
    T = ask("/tokenize", content=r["thinking"], with_pieces=True)["tokens"]; ids = [x["id"] for x in T]; text = [x["piece"] if isinstance(x["piece"], str) else "" for x in T]; w = lambda s: ask("/tokenize", content=s, parse_special=True)["tokens"]
    head, tail, out = w(f"<|im_start|>user\n{t['q']}<|im_end|>\n<|im_start|>assistant\n<think>\n"), w("\n</think>\n\nAnswer:"), []
    for p in cuts(text):
        a = ask("/completion", prompt=head + ids[:p] + tail, id_slot=lane, n_predict=ROOM, temperature=0, n_probs=1, cache_prompt=True, repeat_penalty=1., stop=["\n", "<|im_end|>"]); s = [x["logprob"] for x in a["completion_probabilities"]]; said = a["content"].strip()
        out.append([p, int(a.get("stop_type") != "limit" and games.right(t["kind"], t["key"], games.answer("Answer: " + said))), round(math.exp(sum(s)), 4) if said and a.get("stop_type") != "limit" else 0., said[:60]])
    return len(ids), out


def main(server, model, minutes, part):
    files = {Path(f).name: f for f in glob.glob(os.environ.get("SAVED", "/kaggle/input") + "/**/*.jsonl", recursive=True)}; rows = [json.loads(l) for l in open(files["round1.jsonl"], encoding="utf-8")]; T = puzzles(); by = collections.defaultdict(dict); [by[r["id"]].__setitem__(r["take"], r) for r in rows]; assert set(by) == set(T), (len(by), len(T), sorted(set(by) ^ set(T))[:6])
    over = [r for r in rows if r["cls"] != "open"]; same = mean([games.right(T[r["id"]]["kind"], T[r["id"]]["key"], games.answer(r["text"])) == (r["cls"] == "solved") for r in over]); say(f"{len(T)} puzzles made again, {len(rows)} thoughts, {len(over)} finished answers marked as before: {same:.1%}"); assert same == 1, "these are not the same puzzles"
    log = open("/tmp/server.log", "w") if os.path.isdir("/tmp") else subprocess.DEVNULL; p = subprocess.Popen([server, "-m", model, "-c", str(LANES * 3072), "-np", str(LANES), "-t", str(os.cpu_count()), "--cache-ram", "0", "--host", "127.0.0.1", "--port", str(PORT)], stdout=log, stderr=subprocess.STDOUT); t1 = time.time()
    while True:
        try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3); break
        except OSError: assert p.poll() is None and time.time() - t1 < 600, "the reader did not start: " + (open("/tmp/server.log").read()[-1500:] if os.path.exists("/tmp/server.log") else ""); time.sleep(2)
    say("reader ready"); ids = sorted(T); random.Random(49).shuffle(ids); a, b = map(int, part.split("/")); ids = ids[a - 1::b]; todo = [(i, k) for ks in ((0, 1), (2, 3)) for i in ids for k in ks if k in by[i]]; stop = time.time() + 60 * (float(minutes) - (time.time() - loop.T0) / 60); lanes = list(range(LANES)); done = []

    def one(x):
        if time.time() > stop: return
        lane = lanes.pop()
        try: r = by[x[0]][x[1]]; n, v = look(T[x[0]], r, lane)
        finally: lanes.append(lane)
        done.append(x); say("ROW", json.dumps(dict(id=x[0], take=x[1], cls=r["cls"], n=n, own=(games.answer(r["text"]) or "")[:60], look=v), ensure_ascii=True)); say(f"{len(done)} of {len(todo)} thoughts") if len(done) % 20 == 0 else None
    try:
        with cf.ThreadPoolExecutor(LANES) as pool: list(pool.map(one, todo))
    finally: p.kill()
    say(f"METER DONE part {part}: {len(done)} of {len(todo)} thoughts")


# ------------------------------------------------------------------ the judge

def plain(kind, a):
    """One way to write an answer, so that two can be compared. The key is not used."""
    a = str(a or "").lower()
    if kind == "liars": return ",".join(sorted(re.findall(r"[a-z]+", re.sub(r"\band\b", " ", a))))
    if kind in ("rewrite", "order"): return re.sub(r"[^a-z]", "", a)
    m = re.fullmatch(r"[^\d-]*(-?\d+)(?:\.0+)?\D*", a.replace(",", "").replace("\\", "")); return str(int(m[1])) if m else re.sub(r"\s+", "", a).strip(".*")


def alone(r, sure, limit=MOST):
    """One thought. sure = None: as today, it ends by itself or is asked at the limit. Else it stops at the first reading that is at least that sure. -> (right, time)"""
    L = [x for x in r["look"] if x[0] <= limit]
    if sure is not None:
        for k, x in enumerate(L, 1):
            if x[2] >= sure: return x[1], min(x[0], r["n"]) + COST * k
    k = len(L) if sure is not None else 0
    if r["cls"] != "open" and r["n"] <= limit: return int(r["cls"] == "solved"), r["n"] + COST * k
    return (L[-1][1] if L else 0), limit + COST * k


def duo(a, b, sure, limit=MOST, step=STEP):
    """Two thoughts side by side, each at DUO of the speed. The first that ends by itself wins; before that they stop as soon as both readings give the same answer, each at least that sure. At the limit: the surer one. -> (right, time)"""
    kind = a["id"].split("/")[1]; k = 0
    for m in range(step, limit + 1, step):
        ends = sorted((r["n"], int(r["cls"] == "solved")) for r in (a, b) if r["cls"] != "open" and r["n"] <= m); k += 1; x, y = ([z for z in r["look"] if z[0] <= m][-1:] for r in (a, b))
        if ends: return ends[0][1], ends[0][0] / DUO + COST * (k - 1)
        if x and y and plain(kind, x[0][3]) and plain(kind, x[0][3]) == plain(kind, y[0][3]) and min(x[0][2], y[0][2]) >= sure: return x[0][1], m / DUO + COST * k
    v = [z[0] for z in (x, y) if z]; return max(v, key=lambda z: z[2])[1] if v else 0, limit / DUO + COST * k


def interval(d, draws=4000):
    R = random.Random(1); m = sorted(mean(R.choices(d, k=len(d))) for _ in range(draws)); return mean(d), m[int(.025 * draws)], m[int(.975 * draws) - 1]


def halves(ids, tune):
    """The sureness is chosen on one half of the puzzles and judged on the other, both ways round."""
    s = sorted(ids); random.Random(7).shuffle(s); h = len(s) // 2; return [(i, tune(B)) for A, B in ((s[:h], s[h:]), (s[h:], s[:h])) for i in A]


def report(rows):
    by = collections.defaultdict(dict); [by[r["id"]].setdefault(r["take"], r) for r in rows]; P = {i: v for i, v in by.items() if 0 in v and 1 in v}; W = [r for v in P.values() for r in (v[0], v[1])]; text = lambda g, u=100: f"{u * g[0]:+.1f} ({u * g[1]:+.1f} to {u * g[2]:+.1f})"
    print(f"{len(P)} puzzles with two thoughts, {sum(len(r['look']) for r in W):,} readings")
    # 1 the honest meter
    bands = ((0, .2), (.2, .5), (.5, .8), (.8, .9), (.9, .95), (.95, .99), (.99, 1.01)); X = [x for r in W for x in r["look"]]
    for lo, hi in bands: v = [x[1] for x in X if lo <= x[2] < hi]; print(f"  reading {lo:.0%} to {min(hi, 1):.0%}: {len(v):5} readings, right {mean(v):.0%}")
    high = {i: mean([x[1] for r in (v[0], v[1]) for x in r["look"] if x[2] >= .9]) for i, v in P.items() if any(x[2] >= .9 for r in (v[0], v[1]) for x in r["look"])}; low = mean([x[1] for x in X if x[2] < .5]); h = mean([x[1] for x in X if x[2] >= .9]); print(f"M1 METER: at 90% or more right {h:.0%}, below 50% right {low:.0%} ->", "HONEST" if h >= .85 and low <= .4 else "NOT HONEST ENOUGH", f"| per puzzle {mean(list(high.values())):.0%}")
    for m in range(200, MOST + 1, 200): v = [x for r in W for x in [next((y for y in reversed(r["look"]) if y[0] <= m), None)] if x]; print(f"  at word {m}: right {mean([x[1] for x in v]):.0%}, sure (90%) {mean([x[2] >= .9 for x in v]):.0%}")
    # 2 and 3: one thought today, one with the meter, two that have to agree
    today = {i: [alone(v[k], None) for k in (0, 1)] for i, v in P.items()}; A = {i: (mean([x[0] for x in v]), mean([x[1] for x in v])) for i, v in today.items()}; cost = lambda f, ids: (mean([f(i)[0] for i in ids]), mean([f(i)[1] for i in ids])); a0, t0 = cost(A.get, P); print(f"TODAY, one thought: right {a0:.1%}, time {t0:.0f}")
    for limit in (600, 1000, 1400): v = [alone(r, None, limit) for r in W]; print(f"  one thought, asked at word {limit}: right {mean([x[0] for x in v]):.1%}, time {mean([x[1] for x in v]):.0f}")
    one = lambda i, s: tuple(mean([alone(P[i][k], s)[j] for k in (0, 1)]) for j in (0, 1)); two = lambda i, s: duo(P[i][0], P[i][1], s); out = {}
    for name, f in (("one with the meter", one), ("two that agree", two)):
        for s in SURE + ((9,) if f is two else ()): v = cost(lambda i: f(i, s), P); print(f"  {name}, {f'sure {s:.0%}' if s < 2 else 'never asked, the first to end wins'}: right {v[0]:.1%}, time {v[1]:.0f}")

        def tune(B, f=f, race=name == "two that agree"):
            base, time0 = cost(A.get, B); v = {s: cost(lambda i: f(i, s), B) for s in SURE}
            if race: good = [s for s in SURE if v[s][1] <= time0]; return max(good, key=lambda s: (v[s][0], -v[s][1])) if good else min(SURE, key=lambda s: v[s][1])      # the most right answers that cost no more time than today
            good = [s for s in SURE if v[s][0] >= base]; return good[0] if good else SURE[-1]      # the earliest stop that loses nothing
        H = halves(P, tune); d = interval([f(i, s)[0] - A[i][0] for i, s in H]); t = interval([f(i, s)[1] / t0 - A[i][1] / t0 for i, s in H]); out[name] = (d, t); print(f"{name.upper()}, sureness from the other half {sorted({s for _, s in H})}: points {text(d)}, time {text(t)}%")
    d, t = out["one with the meter"]; print("M2 ONE STOPS SOONER:", "YES" if t[0] <= -.25 and d[0] >= -.01 else "NO"); d, t = out["two that agree"]; print("M3 TWO HEADS:", "YES" if d[0] >= .05 and d[1] > 0 and t[0] <= 0 else "NO")
    # 4 the click
    know = lambda x: x[1] and x[2] >= .5; click = slips = 0; per = collections.Counter(); after = []
    for r in rows:
        K = [bool(know(x)) for x in r["look"]]; c = next((j for j in range(1, len(K)) if K[j] and not K[j - 1] and all(K[j:j + 2])), None); click += c is not None; per[r["id"]] += c is not None; s = sum(all(K[j - 2:j]) and len(K[j:j + 2]) == 2 and not any(K[j:j + 2]) for j in range(2, len(K))); slips += s
        if r["cls"] == "solved" and K and any(K): j = next(j for j in range(len(K)) if all(K[j:])) if K[-1] else None; after += [1 - r["look"][j][0] / r["n"]] if j is not None else []
    y = mean([per[i] > 0 for i in P]); print(f"M4 THE CLICK: {click} clicks and {slips} slips in {len(rows)} thoughts, {y:.0%} of the puzzles have a click ->", "ENOUGH LESSONS" if y >= .5 else "TOO FEW", f"| right thoughts: the answer stood before the last {mean(after):.0%} of the words ({len(after)} thoughts)"); return out


def read(logs):
    rows = {}
    for f in logs:
        for m in re.finditer(r"ROW (\{.*\})", Path(f).read_text("utf-8")): x = json.loads(m[1]); rows.setdefault((x["id"], x["take"]), x)
    return report(list(rows.values()))


if __name__ == "__main__": read(sys.argv[2:]) if sys.argv[1] == "read" else main(*sys.argv[1:5])
