"""Tests 41 and 42: does OUR cheap way of learning make a model solve more NEW problems, and does it go on over rounds? A small model, invented puzzles, the trainer meant for Muse.
python loop.py FOLDER MINUTES
Marks, fixed 28 December 2026, 14:12, changed for test 42 at 14:25, before any result (points = share of tries solved; interval = 95%, drawn over puzzles):
 A LEARNS   with as few practice puzzles as Muse can afford (120): right/wrong pairs or stop/go pairs gain at least 3 points on new puzzles of practised kinds, interval above 0. If only the big practice (360) does, Muse needs more tries before it trains. If neither, the 45 units for Muse are NOT spent on this trainer.
 B RATE     1e-5 or 1e-4: the better one by the exam becomes the advice for Muse; less than 2 points apart = no advice.
 C STOP/GO  (stopgo.py, our own) against right/wrong pairs from the same practice: interval of the difference must leave out 0. And it may not make the model duller: with twice the room it must not lose more than 2 points to the untrained one.
 D CARRIES  gain on kinds never practised and on school maths; at least 2 points, interval above 0.
 VALID (added 18:50 after the Kaggle repeat of 42 stood at the floor): the untrained model must solve 15 to 85% of the practice levels, else the test ends itself and answers nothing.
 MIX (added 28 December, about 19:08, before any result of 43): "mix" = right/wrong and stop/go pairs in one training, as in the big round 44. If it loses 3 points or more on the practised kinds with the interval below 0, 44 is stopped before its training.
 E ROUNDS   on a second, fresh exam: round 3 above round 1, interval above 0. "climb" = right/wrong pairs, puzzles follow the model's level; "both" = the same plus stop/go pairs.
KINDS (added 29 December, 02:40, before any valid result): a kind whose practice levels the untrained model solves in less than 15 or more than 85% teaches and tells nothing and is left out; fewer than four kinds left = NOT VALID.
 ONE QUESTION (added 29 December, 03:45, before any valid result of 43): a T4 needs about 2 millionths of a second per step for every word it keeps in view, so a thought twice as long costs four times as much, and the time is enough for one way of learning, not for four. ONLY=mix-4 trains and examines the mix of the big round 44 alone. HELPS: at least 3 points on new puzzles of the practised kinds, interval above 0. HARMS: 3 points or more lost, interval below 0 = 44 does not run. Anything between = NO VERDICT, 44 is decided without it. While one card learns, the other already examines the untrained model.
(15:10, still before any result: a T4 writes far slower than planned, so the size of the exam follows the measured speed, and the arm many-5, the double room and the rounds run only where the time allows. The marks stay.)"""
import collections, concurrent.futures as cf, json, os, queue, random, re, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "one"), str(HERE.parent)]
import games, pairs, stopgo
OLD = os.environ.get("OLD_CARD") == "1"      # a T4: no bf16 and a quarter of the speed, so the smaller model
CARDS = max(1, int(os.environ.get("CARDS", "1"))); OTHER = os.environ.get("OTHER", "")      # a word here = other puzzles: an independent repeat
ONLY = os.environ.get("ONLY", "").split()
LOOKED = {"43d": dict(model="Qwen/Qwen3-1.7B", most=2000, levels=(0, 1), speed=487, words=1823, R=dict(numbers=(1, 1), program=(.5, .5), path=(1, .2), liars=(.3, .5), rewrite=(.1, 0), subsets=(.3, 0), remainders=(.5, .3), jobs=(0, 0), grid=(0, 0), coins=(.1, 0), order=(.7, .3)))}.get(os.environ.get("LOOKED"))      # version 6 measured this on 29 December, 10 puzzles each, with the repaired reader; a restart need not measure it again
MODEL, MOST, T0 = os.environ.get("MODEL") or ("Qwen/Qwen3-0.6B" if OLD else "Qwen/Qwen3-1.7B"), int(os.environ.get("MOST", "2500")), time.time(); say = lambda *a: print(f"[{(time.time() - T0) / 60:5.1f}]", *a, flush=True); mean = lambda x: sum(x) / max(1, len(x)); BASE = dict(model=MODEL, loader="plain", r=32, alpha=32, passes=2, pack=4, longest=MOST + 900, minutes=int(os.environ.get("LEARN", "14")), half="f16" if OLD else "bf16")


def shell(file, spec, name, F, python=sys.executable, card=None):
    p = F / f"{name}.json"; p.write_text(json.dumps(spec), "utf-8"); q = subprocess.Popen([python, "-u", str(file), str(p)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", cwd=str(file.parent), env=dict(os.environ, PYTHONPATH=str(HERE), HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1", VLLM_NO_USAGE_STATS="1", VLLM_LOG_STATS_INTERVAL="60", **({"CUDA_VISIBLE_DEVICES": str(card)} if card is not None else {}))); tail = collections.deque(maxlen=40)
    for l in q.stdout: tail.append(l); print("   " + l.rstrip()[:300], flush=True) if l.startswith((">>", "PAIRS")) or re.search("KV cache size|Maximum concurrency|[Pp]reempt|attention backend|Avg generation throughput", l) else None
    if q.wait(): print("".join(tail), flush=True); raise SystemExit(f"{name} failed")


def spread(jobs):      # jobs = functions of a card number; every card takes the next one when it is free
    free = queue.Queue(); [free.put(c) for c in range(CARDS)]

    def one(j):
        c = free.get()
        try: return j(c if CARDS > 1 else None)
        finally: free.put(c)
    with cf.ThreadPoolExecutor(CARDS) as pool: return list(pool.map(one, jobs))


def play(F, name, ask, loras={}):
    part = lambda c: [dict(s, tasks=s["tasks"][c::CARDS]) for s in ask if s["tasks"][c::CARDS]]; files = [F / (f"{name}.jsonl" if CARDS == 1 else f"{name}.{c}.jsonl") for c in range(CARDS)]
    spread([lambda card, c=c: shell(HERE / "play.py", dict(model=MODEL, longest=max(6600, 2 * MOST + 1600), out=str(files[c]), loras=loras, ask=part(c), seqs=48 if OLD else 384), f"play-{name}-{c}", F, os.environ.get("PLAYER", sys.executable), card) for c in range(CARDS)]); rows = [json.loads(l) for f in files for l in open(f, encoding="utf-8")]
    if CARDS > 1: (F / f"{name}.jsonl").write_text("\n".join(map(json.dumps, rows)), "utf-8"); [f.unlink() for f in files]
    return rows


def fit(F, name, rows, Q, extra=None, card=None, **more):
    s = BASE | dict(tries=str(F / f"tries-{name}.jsonl"), pairs=str(F / f"pairs-{name}.json"), out=str(F / name)) | more; Path(s["tries"]).write_text("\n".join(map(json.dumps, rows)), "utf-8"); say(f"training {name}"); D = pairs.main(s, question=Q.get) if rows else dict(learn=[], held=[]); D = {k: D[k] + extra[k] for k in D} if extra else D; Path(s["pairs"]).write_text(json.dumps(D), "utf-8"); shell(HERE.parent / "one" / "fit.py", s, "fit-" + name, F, card=0 if card is None and CARDS > 1 else card); return str(F / name)


def tokenizer(): from transformers import AutoTokenizer; return AutoTokenizer.from_pretrained(MODEL)


def demand(F, name, groups, B, loras={}):
    """Stops the thoughts of every group {who: tries} at several places and demands the answer there -> stop/go pairs per group."""
    tok, X = tokenizer(), {w: stopgo.probes(r) for w, r in groups.items()}; r = play(F, name, [dict(set=w, who=w if w in loras else "", most=500, takes=2, tasks=[dict(B[a["id"]], id=f"{n}", given=a["thinking"][:p]) for n, (a, p) in enumerate(x)]) for w, x in X.items()], loras); out = {}
    for w, x in X.items():
        M = collections.defaultdict(list); [M[int(y["id"])].append((y["cls"] == "solved", y["text"])) for y in r if y["set"] == w]; found = {}
        for n, (a, p) in enumerate(x): found.setdefault(id(a), (a, {}))[1][p] = M[n]
        say(f"demanded early: {w or 'untrained'}: right by share of the thought", {s: round(100 * mean([ok for n, (a, p) in enumerate(x) if abs(p / len(a["thinking"]) - s) < .08 and a["cls"] == "solved" for ok, _ in M[n]])) for s in stopgo.SHARES}, "| words", sum(y["tokens"] for y in r if y["set"] == w)); out[w] = stopgo.build(list(found.values()), tok, lambda i: B[i]["q"], BASE["longest"])
    return out


SEEN = set()


def tasks(tag, kinds, levels, n):
    """n puzzles, spread evenly over kinds and their levels. None is ever handed out twice, so nothing practised can stand in an exam."""
    out = []
    for i in range(n):
        k = kinds[i % len(kinds)]; v = levels[k]; l = v[i // len(kinds) % len(v)]
        for again in range(500):
            q, key = games.make(k, l, f"{OTHER}{tag} {i} {again}")
            if q not in SEEN: break
        else:
            if ONLY: continue      # an easy level has only so many different puzzles
            raise SystemExit(f"no new puzzles left: {k}, level {l}")
        SEEN.add(q); out.append(dict(id=f"{tag}-{i}/{k}", kind=k, level=l, q=q, key=key))
    return out


def nearest(rate, aim):      # the level whose rate, smoothed with its neighbours, is nearest to the aim
    s = {l: mean([rate[m] for m in (l - 1, l, l + 1) if m in rate]) for l in rate}; return min(s, key=lambda l: (abs(s[l] - aim), l))


def move(levels, rows):
    """The climb: a kind that has become easy gets harder puzzles, one that is too hard easier ones."""
    out = {}
    for k, v in levels.items(): r = mean([x["cls"] == "solved" for x in rows if x["kind"] == k and x["take"] < 2]); d = 1 if r > .6 else -1 if r < .3 else 0; out[k] = [min(6, max(1 - OLD, l + d)) for l in v]
    return out


def gain(rows, a, b, pick=lambda r: True, draws=4000):
    """(points of a, points of b, difference, lower, upper), paired by puzzle."""
    import numpy as np
    S = collections.defaultdict(lambda: ([], []))
    for r in rows:
        if pick(r) and r["who"] in (a, b): S[r["id"]][r["who"] == b].append(r["cls"] == "solved")
    D = np.array([[mean(x), mean(y)] for x, y in S.values() if x and y]) * 100; d = D[:, 1] - D[:, 0]; m = np.random.default_rng(1).choice(d, (draws, len(d))).mean(1); return [round(float(x), 1) for x in (*D.mean(0), d.mean(), *np.percentile(m, [2.5, 97.5]))]


OWN = lambda r: r["kind"] in games.LEARN; FOREIGN = lambda r: r["kind"] in games.NEW; MATH = lambda r: r["kind"] == "math"


def table(name, rows, a, players, F):
    out = {}
    for b in players:
        out[b] = {t: gain(rows, a, b, f) for t, f in (("practised kinds", OWN), ("new kinds", FOREIGN), ("school maths", MATH), ("all not practised", lambda r: not OWN(r))) if any(f(r) and r["who"] == b for r in rows)}; v = [r for r in rows if r["who"] == b]; out[b]["finished"] = round(100 * mean([r["end"] == "stop" for r in v]), 1); out[b]["words"] = round(mean([r["tokens"] for r in v]))
        say(f"{name}: {b} against {a or 'untrained'}: " + " | ".join(f"{t} {x[0]} -> {x[1]} ({x[2]:+}, {x[3]:+} to {x[4]:+})" for t, x in out[b].items() if isinstance(x, list)) + f" | finished {out[b]['finished']}%, {out[b]['words']} words")
    p = F / "results.json"; old = json.loads(p.read_text()) if p.exists() else {}; p.write_text(json.dumps(old | {name: out}, indent=1)); return out


def school(n, easy=False):      # easy ones only check that we read the answers rightly; they never stand in an exam
    try:
        from datasets import load_dataset
        D = [d for d in load_dataset("HuggingFaceH4/MATH-500", split="test") if (d["level"] < 4) == easy and d["answer"].strip().isdigit()]; random.Random(4 + len(OTHER)).shuffle(D); T = [dict(id=f"math{'-easy' * easy}-{i}/math", kind="math", level=d["level"], q=d["problem"] + games.END, key=d["answer"].strip()) for i, d in enumerate(D)]; return T[:n], T[n:2 * n]
    except Exception as e: say("no school maths:", repr(e)[:200]); return [], []


def room_for(rows, cuts=(2500, 4000, 6000)):
    """The smallest room in which nearly everything is solved that is solved in the largest one."""
    share = {c: mean([x["cls"] == "solved" and x["tokens"] <= c for x in rows]) for c in cuts}; return next(c for c in cuts if share[c] >= .85 * share[cuts[-1]]), share


def main(folder, minutes, many=360, few=120, exam=(400, 150, 80) if OLD else (800, 200, 80), probe=10 if OLD else 6):
    global MOST; look = MOST if OLD else 6000; LEVELS = tuple(map(int, os.environ["LEVELS"].split(","))) if os.environ.get("LEVELS") else (0, 1, 2) if OLD else games.LEVELS
    F = Path(folder); F.mkdir(parents=True, exist_ok=True); left = lambda: minutes - (time.time() - T0) / 60; ALL = list(games.LEARN | games.NEW); K, N = list(games.LEARN), list(games.NEW); Q = {}
    # 0. does every part work? a tiny round first
    t = tasks("proof", K, {k: [1] for k in K}, 16); r = play(F, "proof", [dict(set="proof", who="", most=1500, takes=2, tasks=t)]); fake = [dict(x, cls="solved" if x["take"] == 0 else "wrong") for x in r]; q = {x["id"]: x["q"] for x in t}; both = stopgo.build([(x, {p: [(k > 2, x["text"] or "1")] * 2 for k, p in enumerate(stopgo.places(x["thinking"]))}) for x in fake if x["take"] == 0 and x["thinking"]], tokenizer(), q.get, 9999); say("proof lessons, stop or go:", len(both["learn"])); fit(F, "proof-add", fake, q, extra=both, minutes=2, worse=9.); LOOKED or play(F, "proof2", [dict(set="proof", who="proof-add", most=300, takes=1, tasks=t)], {"proof-add": str(F / "proof-add")}); say("every part works")
    # 1. how hard is which level?
    T = [x for k in ALL for l in LEVELS for x in tasks(f"look{l}", [k], {k: [l]}, probe)]; QK = {x["id"]: x["key"] for x in T}; t1 = time.time(); r = [] if LOOKED else play(F, "look", [dict(set="look", who="", most=look, takes=1, tasks=T + ([] if OLD and not ONLY else school(16 if ONLY else 40, True)[0]))])
    if not OLD:
        M = [x for x in r if x["kind"] == "math"]; r = [x for x in r if x["kind"] != "math"]; MOST, share = room_for(r); BASE["longest"] = MOST + 900; good = mean([x["cls"] == "solved" for x in M]); say(f"school maths {good:.0%} of {len(M)} | puzzles solved within", {c: f"{v:.0%}" for c, v in share.items()}, "-> room", MOST)
        for x in [x for x in r if x["cls"] == "wrong"][:3] + [x for x in r if x["cls"] == "open"][:2]: say("  sample", x["id"], x["cls"], x["tokens"], "words, answer:", repr(x["text"][-120:]), "thought ends:", repr(x["thinking"][-90:]))
        if M and good < .5: say("TEST NOT VALID: even school maths fails, so the reading of the answers is suspect"); return
    if ONLY and not LOOKED:
        M = [x for x in r if x["kind"] == "math"]; r = [x for x in r if x["kind"] != "math"]; say(f"easy school maths, only to check that the answers are read rightly: {mean([x['cls'] == 'solved' for x in M]):.0%} of {len(M)}")
        for x in [x for x in M + r if x["cls"] == "wrong"][:8]: say("  wrong:", x["id"], "key", QK.get(x["id"]), "read as", repr(games.answer(x["text"])), "from", repr(x["text"][-110:]))
    seen = sum(x["tokens"] for x in r); r = [x | dict(cls=x["cls"] if x["tokens"] <= MOST else "open", tokens=min(x["tokens"], MOST)) for x in r]; R = {k: {l: mean([x["cls"] == "solved" for x in r if x["kind"] == k and x["level"] == l]) for l in LEVELS} for k in ALL}
    speed = seen / (time.time() - t1); words = mean([x["tokens"] for x in r])
    if LOOKED: assert (LOOKED["model"], LOOKED["most"], LOOKED["levels"]) == (MODEL, MOST, LEVELS) and set(LOOKED["R"]) == set(ALL), "that look was at something else"; R = {k: dict(zip(LEVELS, v)) for k, v in LOOKED["R"].items()}; speed, words = LOOKED["speed"], LOOKED["words"]
    [say(f"{k:11}", " ".join(f"{100 * R[k][l]:4.0f}" for l in LEVELS)) for k in ALL]; pair = lambda l: [l, min(LEVELS[-1], l + 1)]; hard, mid = {k: pair(nearest(R[k], .4)) for k in ALL}, {k: pair(nearest(R[k], .55)) for k in K}
    if ONLY: hard = {k: [min(LEVELS, key=lambda l: abs(R[k][l] - .5))] for k in ALL}; mid = {k: hard[k] for k in K}      # the level that can show a gain and a loss
    say(f"{speed:.0f} words a second with loading, {words:.0f} words a try | exam levels {hard} | practice levels {mid}")
    rate = {k: mean([R[k][l] for l in (mid if k in mid else hard)[k]]) for k in ALL}; out = [k for k in ALL if not .15 <= rate[k] <= .85]; K, N = [k for k in K if k not in out], [k for k in N if k not in out]; mid = {k: mid[k] for k in K}; say("left out, too hard or too easy:", {k: f"{rate[k]:.0%}" for k in out} or "none")
    if len(K) < 4: say("TEST NOT VALID: fewer than four kinds fit this model, nothing is trained"); return
    base = mean([rate[k] for k in K]); say(f"the untrained model solves about {base:.0%} of the practice levels")
    if base < .15 or base > .85: say("TEST NOT VALID: too hard or too easy for this model, nothing is trained"); return
    room = max(0, left() - 4) * .42 * 60 * speed / words / 5      # tries of one arm, when the first exam may take this share of the time left
    size = min(1., max(.35, room / sum(exam))); exam = [round(n * size) for n in exam]; rich = room > 2 * sum(exam); two = 2 if rich else 1; many = max(few, round(many * max(.6, size))); say(f"exam: {exam} puzzles, {two} tries each | practice: {many} puzzles | {'everything' if rich else 'only the main question, rounds if time is left'}")
    if ONLY: many, two, E = int(os.environ.get("PRACTICE", "300")), 1, None; say(f"one question: {many} practice puzzles, the exam takes what time is left")
    M = school(exam[2]); E = E if ONLY else [tasks(f"exam{i}", K, hard, exam[0]) + (tasks(f"exam{i}", N, hard, exam[1]) if N else []) + M[i - 1] for i in (1, 2)]
    # 2. first round: one practice, five ways of learning from it
    P = tasks("round1", K, mid, many); Q |= {x["id"]: x["q"] for x in P}; t1 = time.time(); r = play(F, "round1", [dict(set="round1", who="", most=MOST, takes=2, more=True, tasks=P)]); pace = 60 * len(r) / (time.time() - t1); c = collections.Counter(x["cls"] for x in r); say("practice", dict(c)); small = {x["id"] for x in P[:few]}; r0 = [x for x in r if x["id"] in small]
    B = {x["id"]: x for x in P}; S = demand(F, "demand1", {"few": r0, "many": [x for x in r if x["id"] not in small]}, B); S["many"] = {k: S["few"][k] + S["many"][k] for k in S["few"]}
    WAYS = {"few-4": (r0, dict(rate=1e-4)), "many-5": (r, dict(rate=1e-5)), "many-4": (r, dict(rate=1e-4)), "stopfew-4": ([], dict(rate=1e-4, extra=S["few"])), "stopmany-4": ([], dict(rate=1e-4, extra=S["many"]))}; WAYS["mix-4"] = (r, dict(rate=1e-4, extra=S["many"], kinds=["solve"])); WAYS = {n: w for n, w in WAYS.items() if (n in ONLY if ONLY else rich or n not in ("many-5", "stopfew-4"))}
    jobs, early = [lambda c, n=n, v=v, m=m: fit(F, n, v, Q, card=c, **m) for n, (v, m) in WAYS.items()], []
    if ONLY:
        learn = BASE["minutes"] + 3; n = pace * max(0, left() - learn - 9) + (pace * learn / 2 if CARDS > 1 else 0); n = int(max(120, min(1500, n / (1 + len(WAYS))))); a, b, c = round(.68 * n), round(.2 * n) if N else 0, round(.12 * n); X = tasks("exam1", K, hard, a) + (tasks("exam1new", N, hard, b) if N else []) + school(c)[0]; random.Random(5).shuffle(X); E = [X]; say(f"exam: {len(X)} puzzles, one try each", dict(collections.Counter(x["kind"] for x in X)), f"| {pace:.1f} tries a minute")
    if len(WAYS) == 1 and CARDS > 1:      # the second card would stand idle
        n = min(len(E[0]), int(pace * BASE["minutes"] / CARDS / two)); early = E[0][:n]; say(f"while one card learns, the other examines the untrained model with {n} puzzles")
        jobs.append(lambda c: shell(HERE / "play.py", dict(model=MODEL, longest=max(6600, 2 * MOST + 1600), out=str(F / "early.jsonl"), loras={}, ask=[dict(set="exam1", who="", most=MOST, takes=two, tasks=early)], seqs=48 if OLD else 384), "play-early", F, os.environ.get("PLAYER", sys.executable), c))
    A = dict(zip(WAYS, spread(jobs))); early_rows = [json.loads(l) for l in open(F / "early.jsonl", encoding="utf-8")] if early else []
    t1 = time.time(); r = early_rows + play(F, "exam1", [dict(set="exam1", who=w, most=MOST, takes=two, tasks=E[0] if w else E[0][len(early):]) for w in ("", *A)] + [dict(set="long", who=w, most=2 * MOST, takes=1, tasks=E[0]) for w in (("", "many-4", "stopmany-4") if rich else ())], A); long = [x for x in r if x["set"] == "long"]; r = [x for x in r if x["set"] == "exam1"]; lasts = (time.time() - t1) / 60; one = table("exam 1", r, "", list(A), F); table("exam 1, twice the room", long, "", ["many-4", "stopmany-4"], F) if long else None; "stopmany-4" in A and "many-4" in A and say("C stop/go against right/wrong pairs:", gain(r, "many-4", "stopmany-4", OWN), "not practised", gain(r, "many-4", "stopmany-4", lambda x: not OWN(x)))
    # 3. two more rounds, from the better of the two big ones
    if ONLY:
        for w in A: d, lo, hi = one[w]["practised kinds"][2:]; say(f"VERDICT {w}:", "HELPS" if d >= 3 and lo > 0 else "HARMS" if d <= -3 and hi < 0 else "NO VERDICT", f"({d:+} points, {lo:+} to {hi:+})")
        say("TEST DONE"); return
    best = max([n for n in ("many-5", "many-4") if n in A], key=lambda n: one[n]["practised kinds"][2]); rate = WAYS[best][1]["rate"]; say(f"rounds go on from {best}"); up = move(mid, [json.loads(l) for l in open(F / "round1.jsonl", encoding="utf-8")]); state = {"climb": (A[best], up), "both": (A[best], up)}; done, took = {"round 1": A[best]}, 40
    for k in (2, 3):
        if left() < took + 1.4 * lasts + 4: say(f"no time for round {k}"); break
        t1 = time.time(); P = {v: tasks(f"round{k}{v}", K, L, many) for v, (_, L) in state.items()}; Q |= {x["id"]: x["q"] for p in P.values() for x in p}; r = play(F, f"round{k}", [dict(set=v, who=v, most=MOST, takes=2, more=True, tasks=P[v]) for v in P], {v: a for v, (a, _) in state.items()}); S = demand(F, f"demand{k}", {"both": [x for x in r if x["set"] == "both"]}, {x["id"]: x for x in P["both"]}, {"both": state["both"][0]})
        W = {v: [x for x in r if x["set"] == v] for v in state}; [say(f"round {k} {v}:", dict(collections.Counter(x["cls"] for x in W[v])), state[v][1]) for v in state]
        new = spread([lambda c, v=v, a=a: fit(F, f"{v}-{k}", W[v], Q, rate=rate, start=a, extra=S.get(v), card=c) for v, (a, _) in state.items()]); state = {v: (n, move(state[v][1], W[v])) for v, n in zip(state, new)}; done |= {f"{v} {k}": n for v, (n, _) in state.items()}
        took = (time.time() - t1) / 60
    # 4. the second exam, never seen before; and with twice the room, to tell "smarter" from "shorter"
    D = {n.replace(" ", "-"): a for n, a in done.items()}; last = [n for n in D if n[-1] == max(x[-1] for x in D)]; ask = [dict(set="exam2", who=w, most=MOST, takes=two, tasks=E[1]) for w in ("", *D)] + ([dict(set="long", who=w, most=2 * MOST, takes=1, tasks=E[1]) for w in ("", *last)] if left() > 1.7 * lasts else [])
    r = play(F, "exam2", ask, D); short = [x for x in r if x["set"] == "exam2"]; table("exam 2", short, "", list(D), F); table("exam 2, against round 1", short, "round-1", [n for n in D if n != "round-1"], F)
    if len(ask) > len(D) + 1: table("exam 2, twice the room", [x for x in r if x["set"] == "long"], "", last, F)
    if "both-3" in D: say("both against climb, round 3:", gain(short, "climb-3", "both-3", OWN), "not practised", gain(short, "climb-3", "both-3", lambda x: not OWN(x)))
    say("TEST DONE")


if __name__ == "__main__": main(sys.argv[1], float(sys.argv[2]))
