"""Test 53 (43e at home): does the nodding teacher make a model SMARTER? The whole way in one night on the laptop, with a small model (Qwen3-1.7B in 16-bit numbers) and invented puzzles: practise, learn in two ways from the same thoughts, exam on fresh puzzles.
python small.py FOLDER UNTIL(HH:MM)            python small.py judge FOLDER
Every thought is ended after CAP words at the latest, and every thought, finished or not, is then asked for its answer. So nothing can be won by handing in on time.
Marks, fixed 29 December 2026, 19:25, before any run (points = share of right answers on the same fresh puzzles of the practised kinds, interval = 95%, drawn over puzzles):
 SMARTER      nods against untrained: +3 points or more, interval above 0. A gain without that is repeated once with other puzzles.
 BETTER WAY   nods against marks (one mark for the whole thought, learned from the same thoughts with the same strength): interval of the difference above 0.
 LEARNS AT ALL marks against untrained: +3 or more, interval above 0.
 CARRIES      kinds never practised: +2 or more, interval above 0.
 VALID        the untrained model solves 20 to 80% of the exam, 600 puzzles or more. Fewer: a direction, no verdict.
 If neither way gains: a few hundred thoughts are too few for this kind of learning, and Muse's nights at home need another lesson, not more of the same."""
import collections, datetime as D, json, math, os, queue, random, re, subprocess, sys, threading, time, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "small")); import games
HOME = Path.home() / ".muse-tools/home-school"; MODEL = Path(os.environ.get("SMALL_MODEL") or HOME / "small/Qwen3-1.7B-F16.gguf"); ENGINE = Path(os.environ.get("SMALL_ENGINE") or "SCRATCH/e26/engine/llama-server.exe")
PORT, CAP, LANES, ROOM, WARDS = 8099, int(os.environ.get("CAP", "1600")), int(os.environ.get("LANES", "48")), 2048, ("marks", "nods"); T0 = time.time(); say = lambda *a: print(f"[{(time.time() - T0) / 60:5.1f}]", *a, flush=True); mean = lambda v: sum(v) / max(1, len(v))
LOOK, MANY, BLOCK = (1, 24, 2) if os.environ.get("PROOF") else (8, 200, 24)      # PROOF: does every part work? a few minutes, no result
LEARN = [k for k in games.LEARN if k != "numbers"]; NEW = list(games.NEW)      # "numbers" has many right answers, so its chance cannot be read


def post(path, body, timeout=1200):
    return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=timeout))


class Engine:
    def __init__(s, F, model=MODEL):
        busy = subprocess.run(["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/NH"], capture_output=True, text=True).stdout; assert "llama-server" not in busy, "an engine is running already"
        s.log = open(F / "engine.log", "ab"); t = time.time()
        for again in range(4):      # 30 December 2026: 8 seconds after the last engine had ended the chip had not given its memory back, and the new one died at its first word
            s.p = subprocess.Popen([str(ENGINE), "-m", str(model), "-ngl", os.environ.get("NGL", "99"), "-c", str(LANES * ROOM), "-np", str(LANES), "-fa", "on", "--cache-ram", "0", "--ctx-checkpoints", "0", "--no-webui", "--no-host", "--threads", "6", "-ub", "128", "--host", "127.0.0.1", "--port", str(PORT), *os.environ.get("ENGINE_MORE", "").split()], stdout=s.log, stderr=subprocess.STDOUT, cwd=str(ENGINE.parent), env={**os.environ, "SYCL_CACHE_PERSISTENT": "1", "SYCL_UR_USE_LEVEL_ZERO_V2": os.environ.get("V2", "1"), "SYCL_CACHE_DIR": os.environ.get("SMALL_CACHE") or str(HOME / "cache")})      # -ub 128: with the 16-bit file the engine dies when it reads 129 to 511 words in one step (measured 30 December 2026). The first start builds the programs for the chip, which takes minutes; later starts find them
            try:
                while True:
                    try: urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=3); break
                    except OSError: assert s.p.poll() is None and time.time() - t < 900, "the engine did not start"; time.sleep(1)
                post("/completion", dict(prompt=[151644] * 64, n_predict=2)); break
            except (OSError, AssertionError) as x: s.p.kill(); s.p.wait(); say(f"engine start {again + 1} failed ({type(x).__name__}), again in 30 seconds"); time.sleep(30)
        else: raise RuntimeError("the engine did not start four times, see engine.log")
        s.words = lambda x: post("/tokenize", dict(content=x, parse_special=True))["tokens"]; s.tail, s.close, s.stop = s.words("\n</think>\n\nAnswer:"), s.words("<|im_end|>"), s.words("</think>"); assert len(s.close) == len(s.stop) == 1; say(f"engine ready in {time.time() - t:.0f} s, {LANES} lanes")
    def __enter__(s): return s
    def __exit__(s, *a): s.p.kill(); s.p.wait(); s.log.close(); time.sleep(20)


def written(t): k = t["key"]; return ", ".join(w.strip().capitalize() for w in k.split(",")) if t["kind"] == "liars" else k.capitalize() if t["kind"] == "order" else k.upper() if t["kind"] == "rewrite" else str(k)      # the key as the model would write it


def think(e, lane, t, take):
    """One thought, cut at CAP, then asked for its answer."""
    start = e.words(f"<|im_start|>user\n{t['q']}<|im_end|>\n<|im_start|>assistant\n<think>\n")
    ids = post("/completion", dict(prompt=start, id_slot=lane, n_predict=CAP, cache_prompt=True, return_tokens=True, stop=["</think>"], temperature=.6, top_p=.95, top_k=20, min_p=0., seed=random.Random(f"{t['id']} {take}").randrange(1 << 31)))["tokens"]; assert len(start) + CAP + 48 <= ROOM; over = e.stop[0] in ids or len(ids) < CAP; ids = ids[:ids.index(e.stop[0])] if e.stop[0] in ids else ids
    r = post("/completion", dict(prompt=start + ids + e.tail, id_slot=lane, n_predict=40, cache_prompt=True, temperature=0, n_probs=1, stop=["\n", "<|im_end|>"])); said = r["content"].strip(); s = 0.
    for x in r.get("completion_probabilities") or []:
        if "\n" in x["token"] or "<|im_end|>" in x["token"]: break
        s += x["logprob"]
    k = written(t); return dict(id=t["id"], take=take, kind=t["kind"], level=t["level"], use=t.get("use", ""), answer=k, key=e.words(" " + k), start=start, thought=ids, over=over, said=said[:80], right=bool(games.right(t["kind"], t["key"], games.answer("Answer: " + said))), chance=round(math.exp(s), 4) if said == k else None)


def play(e, jobs, out, until, slim=False, who=""):
    """jobs = [(puzzle, take)]; every free lane takes the next one. Writes a line per thought and returns all of them."""
    Q, lock, rows, bad, t0 = queue.Queue(), threading.Lock(), [], [], time.time(); [Q.put(j) for j in jobs]

    def lane(i):
        try:
            while time.time() < until:
                try: t, take = Q.get_nowait()
                except queue.Empty: return
                r = think(e, i, t, take) | dict(who=who); r["words"] = len(r["thought"]); r = {k: v for k, v in r.items() if not slim or k not in ("start", "thought", "key")}
                with lock: rows.append(r); out.write(json.dumps(r) + "\n"); out.flush()
        except Exception as x: bad.append(x); say(f"lane {i} stopped: {type(x).__name__} {str(x)[:160]}")
    X = [threading.Thread(target=lane, args=(i,)) for i in range(LANES)]; [x.start() for x in X]; [x.join() for x in X]; assert len(bad) < LANES, "no lane is left"
    n = sum(r["words"] for r in rows); say(f"{len(rows)} of {len(jobs)} thoughts, {n} words, {n / (time.time() - t0):.0f} a second, right {mean([r['right'] for r in rows]):.0%}, ended by themselves {mean([r['over'] for r in rows]):.0%}"); return rows


def kept(f):
    """Whole lines of a file that a stopped run left behind: {(puzzle, take): line}."""
    return {(x["id"], x["take"]): l for l in (open(f, encoding="utf-8") if f.exists() else ()) if l.endswith("}\n") for x in [json.loads(l)]}


SEEN = set()


def puzzles(tag, plan, n):
    """n puzzles, spread evenly over plan = [(kind, level)]; none is ever handed out twice."""
    out = []
    for i in range(n):
        k, l = plan[i % len(plan)]
        for again in range(60):
            q, key = games.make(k, l, f"home {tag} {i} {again}")
            if q not in SEEN: break
        else: continue
        SEEN.add(q); out.append(dict(id=f"{tag}-{i}/{k}", kind=k, level=l, q=q, key=key))
    return out


def gain(a, b, draws=4000):      # {puzzle: right} twice -> share a, share b, difference, lower, upper, puzzles
    K = sorted(set(a) & set(b)); d = [b[k] - a[k] for k in K]; g = random.Random(1)
    if not K: return None
    m = sorted(mean(g.choices(d, k=len(d))) for _ in range(draws)); return [round(100 * x, 1) for x in (mean([a[k] for k in K]), mean([b[k] for k in K]), mean(d), m[int(.025 * draws)], m[int(.975 * draws)])] + [len(K)]


def judge(F):
    R = [json.loads(l) for l in open(F / "exam.jsonl", encoding="utf-8")]; by = collections.defaultdict(dict); [by[r["who"], r["kind"] in LEARN].__setitem__(r["id"], r) for r in R]; G = {}
    for name, a, b, own in (("SMARTER, nods against untrained", "", "nods", True), ("LEARNS AT ALL, marks against untrained", "", "marks", True), ("BETTER WAY, nods against marks", "marks", "nods", True), ("CARRIES, nods on other kinds", "", "nods", False), ("CARRIES, marks on other kinds", "", "marks", False)):
        x, y = by[a, own], by[b, own]; g = gain({k: r["right"] for k, r in x.items()}, {k: r["right"] for k, r in y.items()})
        if g: G[name] = g; K = set(x) & set(y); w = [mean([z[k]["words"] for k in K]) for z in (x, y)]; say(f"{name}: {g[0]}% -> {g[1]}%, {g[2]:+} points ({g[3]:+} to {g[4]:+}), {g[5]} puzzles, words {w[0]:.0f} -> {w[1]:.0f}")
    for k in sorted({r["kind"] for r in R}): say(f"   {k:11}", " | ".join(f"{w or 'untrained'} {mean([r['right'] for r in R if r['kind'] == k and r['who'] == w]):4.0%}" for w in ("", *WARDS)))
    s = G.get("SMARTER, nods against untrained"); say("VERDICT 53:", "not enough" if not s else ("" if s[5] >= 600 and 20 <= s[0] <= 80 else "(NOT VALID as a verdict, only a direction) ") + "; ".join(f"{n.split(',')[0]} {'YES' if g[3] > 0 and (n.startswith('BETTER') or g[2] >= (2 if n.startswith('CARRIES') else 3)) else 'NO'}" for n, g in G.items())); return G


def main(folder, until):
    F = Path(folder); F.mkdir(parents=True, exist_ok=True); h, m = map(int, until.split(":")); end = D.datetime.now().replace(hour=h, minute=m, second=0); end = (end + D.timedelta(days=end < D.datetime.now())).timestamp(); left = lambda: (end - time.time()) / 60; say(f"{left():.0f} minutes"); lines = lambda f: [json.loads(l) for l in open(F / f, encoding="utf-8")]
    X = [(t, 0) for k in LEARN + NEW for l in range(4) for t in puzzles(f"look{l}", [(k, l)], LOOK)]      # always drawn, so that a second start hands out the same practice puzzles
    if not (F / "plan.json").exists():      # 1. which level of every kind does it solve about half the time, asked at the limit?
        old = kept(F / "look.jsonl")
        with Engine(F) as e, open(F / "look.jsonl", "w", encoding="utf-8") as f: f.writelines(old.values()); f.flush(); r = [json.loads(l) for l in old.values()] + play(e, [j for j in X if (j[0]["id"], j[1]) not in old], f, end, True)
        R = {k: [mean([x["right"] for x in r if x["kind"] == k and x["level"] == l]) for l in range(4)] for k in LEARN + NEW}; best = {k: min(range(4), key=lambda l: (abs(mean(v[max(0, l - 1):l + 2] + [v[l]] * 2) - .5), l)) for k, v in R.items()}; [say(f"{k:11}", " ".join(f"{100 * x:4.0f}" for x in v), "-> level", best[k]) for k, v in R.items()]
        plan = {n: [(k, best[k]) for k in K if LOOK < 8 or .15 < mean(R[k][max(0, best[k] - 1):best[k] + 2]) < .85] for n, K in (("own", LEARN), ("new", NEW))}; (F / "plan.json").write_text(json.dumps(plan))
    plan = json.loads((F / "plan.json").read_text()); say("puzzles:", plan); assert len(plan["own"]) >= 3, "TEST NOT VALID: fewer than three kinds fit this model"; P = puzzles("practice", plan["own"], MANY)
    for i, t in enumerate(P): t["use"] = "held" if i // len(plan["own"]) % 6 == 1 else "learn"
    if not (F / "tries.jsonl").exists():      # 2. practice: every puzzle four times, a quarter of the time at most
        old = kept(F / "new.jsonl")      # goes on where it was stopped
        old.pop(("signs", -1), None); say(len(old), "thoughts are there already") if old else None
        with Engine(F) as e, open(F / "new.jsonl", "w", encoding="utf-8") as f: f.write(json.dumps(dict(id="signs", take=-1, tail=e.tail, close=e.close, message=[-1], cap=CAP)) + "\n"); f.writelines(old.values()); f.flush(); r = play(e, [(t, k) for t in P for k in range(4) if (t["id"], k) not in old], f, time.time() + 60 * .28 * left())
        (F / "new.jsonl").replace(F / "tries.jsonl")
    for w in WARDS:      # 3. two ways of learning from the same thoughts
        if (F / w / "done.json").exists(): continue
        s = dict(tries=str(F / "tries.jsonl"), out=str(F / w), model=str(MODEL), r=32, rate=1e-4, every=100, least=.03, minutes=40, save=6, plain=w == "marks"); (F / f"{w}.json").write_text(json.dumps(s)); p = subprocess.Popen([str(HOME / "env/Scripts/python.exe"), "-X", "utf8", "-u", str(HERE / "school.py"), str(F / f"{w}.json")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace"); L = []
        for l in p.stdout: L.append(l); (F / f"{w}.log").open("a", encoding="utf-8").write(l)
        assert p.wait() == 0, "".join(L[-12:]); say(w, L[0].strip()[:150]); say(w, L[1].strip()[:150]); say(w, L[-1].strip()[:260])
    done = {(r["id"], r["who"]) for r in lines("exam.jsonl")} if (F / "exam.jsonl").exists() else set(); n = BLOCK * len(plan["own"]); block = 0; took = 0.
    with open(F / "exam.jsonl", "a", encoding="utf-8") as f:      # 4. the exam: the same fresh puzzles for all three, in blocks, so that all saw the same laptop
        while left() > 1.15 * took + 1 and not (LOOK < 8 and block):
            t = time.time(); X = puzzles(f"exam{block}", plan["own"], n) + (puzzles(f"exam{block}", plan["new"], n // 6) if plan["new"] else []); order = [("", MODEL), *[(w, F / w / "model.gguf") for w in WARDS]]; order = order[block % 3:] + order[:block % 3]
            for who, model in order:
                J = [(x, 0) for x in X if (x["id"], who) not in done]; say(f"block {block + 1}: {who or 'untrained'}")
                if J:
                    with Engine(F, model) as e: play(e, J, f, end, True, who)
            block += 1; took = (time.time() - t) / 60; judge(F)
    say("TEST DONE")


if __name__ == "__main__": judge(Path(sys.argv[2])) if sys.argv[1] == "judge" else main(*sys.argv[1:])
