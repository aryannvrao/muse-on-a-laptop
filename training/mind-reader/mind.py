"""The mind reader on the real Muse: what would it answer NOW, and how sure is it? The thought itself is never touched: a side lane takes it over by reference, gets the end of the thought and "The final answer is" put behind it, and writes only the number.
python mind.py again OUT.jsonl MINUTES KNOWS.jsonl      reads the 24 thoughts saved in the night of 28 December once more, every STEP words. Nothing new is thought
python mind.py live OUT.jsonl MINUTES [FIRST]           new competition problems, four thoughts each up to 12,000 words (the app's limit), read every STEP words. Goes on where OUT.jsonl ends
python mind.py judge OUT.jsonl
Uses the test copy of the engine (ears shut), never the installed one. Marks: invention-mind-reader.md."""
import itertools, json, math, os, random, re, sys, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "hearing"))
STEP, CAP, LANES, COST = int(os.environ.get("STEP") or 250), 12000, 4, 9
SPEED = {1: 1., 2: .69, 4: .55}      # speed of each lane when 1, 2 or 4 think, measured on 28 December (14.2, 19.6 and 31.2 words a second together)
SURE = (.5, .7, .8, .9, .95, .99); mean = lambda v: sum(v) / max(1, len(v)); digits = lambda a: re.sub(r"\D", "", str(a or ""))


class Reader:
    """Lanes 0 to 3 think, lanes 4 to 7 read."""
    def __init__(self, post, words, erase):
        self.post, self.words, self.erase = post, words, erase; import knows as K
        self.eom = words("<|eom|>")[0]; self.tail = words(K.STOP_NOW + "<|eom|><|start|>assistant to=user<|message|>") + words("The final answer is $\\boxed{")

    def take(self, lane, ids): assert self.erase(lane); self.post("/completion", dict(prompt=ids, id_slot=lane, n_predict=0, cache_prompt=True))

    def chance(self, lane, ids, answer):
        self.take(lane, ids); a = self.words(answer); r = self.post("/completion", dict(prompt=ids + self.tail + a, id_slot=lane, n_predict=0, cache_prompt=True, score_from=len(ids) + len(self.tail), n_probs=3)); return math.exp(sum(x[1] for x in r["prompt_scores"]))

    def read(self, lane, ids, key):
        """-> [answer, its chance, chance of the right number]"""
        self.take(lane, ids); a = digits(self.post("/completion", dict(prompt=ids + self.tail, id_slot=lane, n_predict=16, cache_prompt=True, temperature=0, stop=["}"]))["content"]); p = self.chance(lane, ids, a) if a else 0.
        return [a, round(p, 4), round(p if a == key else self.chance(lane, ids, key), 4)]


def engine():
    os.environ.setdefault("MUSE_CTX", "57344"); os.environ.setdefault("MUSE_CHECKPOINTS", "0"); import knows as K; from common import E; import lanes as L
    threading.Thread(target=K.guard, daemon=True).start(); os.environ["MUSE_HEAR"] = str(K.HEAR); K.ears({}); E.LANES = 2 * LANES; assert not L.busy(), L.busy(); assert L.battery() > 45; e = E.Engine(); print(f"started in {e.up():.0f} s, lanes {E.LANES}, conversation {E.CTX}", flush=True); assert E.LANES == 2 * LANES; return K, E, e


def template(K, p): return K.words(K.post("/apply-template", dict(messages=[dict(role="user", content=p["text"] + "\n\n" + K.LINE + "\nGive the final answer as a whole number in \\boxed{}.")], chat_template_kwargs=dict(reasoning_effort="xhigh")))["prompt"])


def again(out, minutes, saved):
    K, E, e = engine(); end = time.time() + 60 * float(minutes); P = {p["id"]: p for p in K.problems()}
    try:
        R = Reader(K.post, K.words, lambda lane: E.Engine(lane=lane).slot("erase")); done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if Path(out).exists() else set()
        for d in map(json.loads, open(saved, encoding="utf-8")):
            for g, name in enumerate(d["ids"]):
                if name in done or time.time() > end: continue
                t0, start = time.time(), template(K, P[name]); T = [K.words(d["texts"][LANES * g + k]) for k in range(LANES)]; looks = [[] for _ in T]; [E.Engine(lane=i).slot("erase") for i in range(2 * LANES)]; K.post("/completion", dict(prompt=start, id_slot=0, n_predict=0, cache_prompt=True))

                def one(k, m): ids = start + T[k][:m]; K.post("/completion", dict(prompt=ids, id_slot=k, n_predict=0, cache_prompt=True)); return k, [min(m, len(T[k]))] + R.read(LANES + k, ids, d["answers"][g])
                for m in range(STEP, max(map(len, T)) + STEP, STEP): [looks[k].append(v) for k, v in K.together(one, [(k, m) for k in range(LANES) if m - STEP < len(T[k])])]
                row = dict(id=name, answer=d["answers"][g], thoughts=[dict(n=len(t), over=o, look=l) for t, o, l in zip(T, d["over"][LANES * g:], looks)], minutes=round((time.time() - t0) / 60, 1)); open(out, "a", encoding="utf-8").write(json.dumps(row) + "\n"); show(row)
        print("AGAIN DONE", flush=True)
    finally: print("stopped", e.down(), flush=True)


def live(out, minutes, first=6):
    """The first 6 problems were used on 28 December."""
    K, E, e = engine(); end = time.time() + 60 * float(minutes); done = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if Path(out).exists() else set()
    try:
        R = Reader(K.post, K.words, lambda lane: E.Engine(lane=lane).slot("erase")); todo = K.problems()
        for j, p in enumerate(todo):
            if j < int(first) or p["id"] in done: continue
            if time.time() > end: print("time is up", flush=True); break
            t0, start = time.time(), template(K, p); [E.Engine(lane=i).slot("erase") for i in range(2 * LANES)]; ids, over, looks, wrote = [list(start) for _ in range(LANES)], [False] * LANES, [[] for _ in range(LANES)], 0.; K.post("/completion", dict(prompt=start, id_slot=0, n_predict=0, cache_prompt=True))

            def write(i, step): return K.post("/completion", dict(prompt=ids[i], id_slot=i, n_predict=STEP, cache_prompt=True, return_tokens=True, stop=[], temperature=1.0, top_p=.95, top_k=64, seed=100000 * j + 10 * step + i, logit_bias=[]))["tokens"]
            for step in range(CAP // STEP):
                go = [i for i in range(LANES) if not over[i]]
                if not go: break
                t = time.time(); new = K.together(write, [(i, step) for i in go]); wrote += time.time() - t
                for i, tok in zip(go, new):
                    if R.eom in tok: over[i] = True; tok = tok[:tok.index(R.eom)]
                    ids[i] += tok
                for i, v in zip(go, K.together(lambda i: R.read(LANES + i, ids[i], p["answer"]), [(i,) for i in go])): looks[i].append([len(ids[i]) - len(start)] + v)
            row = dict(id=p["id"], answer=p["answer"], thoughts=[dict(n=len(x) - len(start), over=o, look=l) for x, o, l in zip(ids, over, looks)], minutes=round((time.time() - t0) / 60, 1), writing=round(wrote / 60, 1), texts=[K.post("/detokenize", dict(tokens=x[len(start):]))["content"] for x in ids]); open(out, "a", encoding="utf-8").write(json.dumps(row) + "\n"); show(row)
        print("LIVE DONE", flush=True)
    finally: print("stopped", e.down(), flush=True)


def show(row):
    print(f"{row['id']} (right: {row['answer']}) {row['minutes']} minutes", flush=True)
    for t in row["thoughts"]: print(f"   {t['n']:6} words, {'ended' if t['over'] else 'not ended'}: " + " ".join(f"{a or '-'}:{100 * p:.0f}" for _, a, p, _ in t["look"]), flush=True)


# ------------------------------------------------------------------ the judge

def alone(t, key): return int(bool(t["look"]) and t["look"][-1][1] == key), t["n"]


def race(T, key, sure):
    """Several thoughts side by side: the first that ends by itself wins; before that they stop as soon as two of them give the same answer, both at least that sure; at the limit the surest. sure > 1: never asked before the end. -> (right, time)"""
    v, most = SPEED[len(T)], max(t["n"] for t in T); k = 0
    for m in range(STEP, most + STEP, STEP):
        k += 1; ends = sorted((t["n"], t["look"][-1][1] == key) for t in T if t["over"] and t["n"] <= m and t["look"]); now = [x for x in ([l for l in t["look"] if l[0] <= m][-1:] for t in T) if x]
        if ends: return int(ends[0][1]), ends[0][0] / v + COST * (k - 1) * (sure <= 1)
        good = [x[0][1] for x in now if x[0][1] and x[0][2] >= sure]; two = next((a for a in good if good.count(a) > 1), None)
        if two: return int(two == key), m / v + COST * k
    last = [t["look"][-1] for t in T if t["look"]]; return int(max(last, key=lambda x: x[2])[1] == key) if last else 0, most / v + COST * k * (sure <= 1)


def second(T, key, sure):
    """One thought; only if its last reading is less sure than that, a second, fresh thought, and the surer of the two answers. Every order of two thoughts. -> (right, words)"""
    v = []
    for a, b in itertools.permutations([t for t in T if t["look"]], 2): x, y = a["look"][-1], b["look"][-1]; v.append((int(x[1] == key), a["n"]) if x[2] >= sure else (int(max(x, y, key=lambda l: l[2])[1] == key), a["n"] + b["n"]))
    return mean([x[0] for x in v]), mean([x[1] for x in v])


def interval(d, draws=4000):
    R = random.Random(1); m = sorted(mean(R.choices(d, k=len(d))) for _ in range(draws)); return mean(d), m[int(.025 * draws)], m[int(.975 * draws) - 1]


def judge(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]; first = min([r["order"] for r in rows if r.get("late")], default=9**9); rows = [r for r in rows if not r.get("late") and r.get("order", 0) < first]; X = [(x, r["answer"]) for r in rows for t in r["thoughts"] for x in t["look"]]; n = len(rows); print(f"{n} problems, {sum(len(r['thoughts']) for r in rows)} thoughts, {len(X)} readings")
    for lo, hi in ((0, .2), (.2, .5), (.5, .9), (.9, .99), (.99, 1.01)): v = [x[1] == a for x, a in X if lo <= x[2] < hi]; print(f"  dial {lo:.0%} to {min(hi, 1):.0%}: {len(v):5} readings, right {mean(v):.0%}")
    good = [(r, t) for r in rows for t in r["thoughts"] if t["over"] and t["look"][-1][1] == r["answer"]]; W = []
    for r, t in good: K = [x[1] == r["answer"] and x[2] >= .5 for x in t["look"]]; j = next(j for j in range(len(K)) if all(K[j:])) if K[-1] else None; W += [1 - t["look"][j][0] / t["n"]] if j is not None else []
    print(f"  thoughts that ended right: {len(good)}; the answer stood before the last {mean(W):.0%} of their words"); A = [(mean([alone(t, r["answer"])[0] for t in r["thoughts"]]), mean([alone(t, r["answer"])[1] for t in r["thoughts"]])) for r in rows]; t0 = mean([a[1] for a in A]); out = {}; print(f"  one thought, as today: right {mean([a[0] for a in A]):.1%}, time {t0:.0f}")
    for size in (2, 4):
        for s in SURE + (9,):
            V = [[race(c, r["answer"], s) for c in itertools.combinations(r["thoughts"], size)] for r in rows]; d, t = interval([mean([x[0] for x in v]) - a[0] for v, a in zip(V, A)]), interval([(mean([x[1] for x in v]) - a[1]) / t0 for v, a in zip(V, A)]); out[size, s] = d, t
            print(f"  {size} thoughts, {'never asked' if s > 1 else f'sure {s:.0%}'}: right {mean([x[0] for v in V for x in v]):.1%} ({100 * d[0]:+.1f}, {100 * d[1]:+.1f} to {100 * d[2]:+.1f}), time {100 * t[0]:+.0f}% ({100 * t[1]:+.0f} to {100 * t[2]:+.0f})")
    for s in SURE:
        v = [second(r["thoughts"], r["answer"], s) for r in rows]; d, t = interval([x[0] - a[0] for x, a in zip(v, A)]), interval([(x[1] - a[1]) / t0 for x, a in zip(v, A)]); print(f"  second try under {s:.0%}: {100 * d[0]:+.1f} points ({100 * d[1]:+.1f} to {100 * d[2]:+.1f}), words {100 * t[0]:+.0f}%")
        if s == .95: print("SECOND TRY ON DOUBT:", "TOO FEW" if n < 30 else "YES" if d[0] >= .03 and d[1] > 0 and t[0] <= .6 else "NO", "(under 95%)")
    d, t = out[4, .9]; print("MIND READER:", "TOO FEW" if n < 30 else "SMARTER" if d[0] >= .05 and d[1] > 0 and t[0] <= 0 else "FASTER" if d[0] >= -.02 and t[0] <= -.25 and t[2] < 0 else "NO", f"(four thoughts, sure 90%, {n} problems)"); return out


if __name__ == "__main__": dict(again=again, live=live, judge=judge)[sys.argv[1]](*sys.argv[2:])
