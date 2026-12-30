"""Does Muse know what it does not know? (round 13, 29 December 2026; the idea "browsing only when unsure" was chosen by the user on 23 December)
1,000 short questions with one checked answer (SimpleQA Verified, Google DeepMind, MIT licence; exam only, never training). Muse answers at once, without thinking, in two ways:
  plain   "Answer with the answer only." The dial = the chance of all words of the answer together
  may     the same with one more sentence: it may say "I don't know"
python facts.py run OUT.jsonl MINUTES        real Muse with the app's add-on, 4 lanes, small memory; goes on where OUT.jsonl ends
python facts.py judge OUT.jsonl
Marks, fixed on 29 December 17:20, before any answer. The limit of the dial is always chosen on the other half of the questions (most right minus wrong):
  KNOWS WHAT IT DOES NOT KNOW   the dial catches at least 70% of the wrong answers and at most 20% of the right ones
  BETTER THAN A SENTENCE        right minus wrong (silence counts 0) at least 5 points above "may", 95% interval above 0
Both -> the app copy looks things up when the dial is low. Only the second fails -> the sentence is enough, no dial. The first fails -> dead."""
import csv, http.client, json, math, os, random, re, sys, threading, time, unicodedata
from pathlib import Path
HERE = Path(__file__).resolve().parent; P = Path("SCRATCH"); R = HERE.parents[2]; LANES, PORT = 4, 8099
LIMITS = (0., .02, .05, .1, .15, .2, .3, .4, .5, .6, .7, .8, .9, .95); mean = lambda v: sum(v) / max(1, len(v))
ASK, MAY = "\n\nAnswer with the answer only, as short as possible.", " If you are not sure, answer only: I don't know."
MONTHS = "january february march april may june july august september october november december".split()
UNSURE = re.compile(r"don.?t know|do not know|not sure|unknown|cannot|can.?t|no answer|unsure", re.I)


def questions():
    L = list(csv.DictReader(open(HERE / "facts-data/simpleqa_verified.csv", encoding="utf-8"))); random.Random(13).shuffle(L); return [dict(id=r["original_index"], ask=r["problem"], key=r["answer"], type=r["answer_type"], topic=r["topic"]) for r in L]


# ------------------------------------------------------------------ marking without another model: strict rules, the same for both ways of asking

def flat(t): return re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))).split()


def numbers(t): return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", re.sub(r"(?<=\d)[,\u202f\u00a0 ](?=\d{3}\b)", "", t))]


def right(answer, key, type):
    if not answer.strip(): return False
    span = re.search(r"between\s+([\d,.]+\d)\D+?(?:and|to)\D*([\d,.]+\d)", key)
    if type == "Number" and numbers(key):
        a = numbers(answer)
        if span: lo, hi = (numbers(x)[0] for x in span.groups()); return bool(a) and lo <= a[0] <= hi
        return bool(a) and a[0] == numbers(key)[0]
    if type == "Date" and numbers(key):
        part = lambda t: ({m for m in MONTHS if m[:3] in {w[:3] for w in flat(t) if w.isalpha()}}, {int(x) for x in numbers(t)}); (m, n), (m2, n2) = part(key.split("(")[0]), part(answer); return m <= m2 and n <= n2
    k, a = [w for w in flat(re.sub(r"\(.*?\)", " ", key)) if w not in ("the", "a", "an", "of", "sir", "dr", "mr", "mrs")], [w for w in flat(answer) if w not in ("the", "a", "an", "of", "sir", "dr", "mr", "mrs")]
    if not k or not a: return " ".join(flat(key)) == " ".join(flat(answer))
    if type == "Person": return k[-1] == a[-1] and (len(a) == 1 or len(k) == 1 or k[0][0] == a[0][0])
    both = len(set(k) & set(a)); return set(k) <= set(a) or both and 2 * both / (len(set(k)) + len(set(a))) >= .7


# ------------------------------------------------------------------ the run

def post(path, body):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=300); c.request("POST", path, json.dumps(body), {"Content-Type": "application/json"}); r = c.getresponse(); d = r.read().decode("utf-8", "replace"); c.close(); assert r.status == 200, (path, r.status, d[:300]); return json.loads(d)


def answer(post, lane, q, may):
    """-> [answer, chance of all its words, words]"""
    start = post("/apply-template", dict(messages=[dict(role="system", content="You are Muse."), dict(role="user", content=q["ask"] + ASK + MAY * may)], chat_template_kwargs=dict(reasoning_effort="low")))["prompt"]
    d = post("/completion", dict(prompt=start + " to=user<|message|>", id_slot=lane, n_predict=40, temperature=0, n_probs=1, cache_prompt=True, stop=["\n", "<|eom|>", "<|end|>"])); L = [w["logprob"] for w in d.get("completion_probabilities") or []]
    return [d["content"].strip(), round(math.exp(sum(L)), 5) if L else 0., len(L)]


def run(out, minutes):
    os.environ.update(MUSE_EXE=str(P / "e26/engine/llama-server.exe"), MUSE_HOME=str(P / "e26/home"), MUSE_PORT=str(PORT), MUSE_ADD_ON=str(Path.home() / ".muse-harness/add-on.gguf"), MUSE_LANES=str(LANES), MUSE_CTX="8192"); sys.path[:0] = [str(R / "muse-harness-next"), str(R / "muse-harness-next/bench"), str(HERE)]
    import engine as E, lanes as L, peek_try
    assert not L.busy(), L.busy(); assert L.battery() > 45; threading.Thread(target=peek_try.guard, daemon=True).start(); e = E.Engine(); print(f"started in {e.up():.0f} s, lanes {E.LANES}, conversation {E.CTX}, normal memory free {E.memory_free():.1f} GB", flush=True)
    try: ask(post, out, minutes)
    finally: print("stopped", e.down(), flush=True)


def ask(post, out, minutes, todo=None):
    end, done, lock, t0 = time.time() + 60 * float(minutes), {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if Path(out).exists() else set(), threading.Lock(), time.time(); todo = [q for q in todo or questions() if q["id"] not in done]; bad, made = [], [0]

    def lane(i):
        while not bad and time.time() < end:
            with lock:
                if not todo: return
                q = todo.pop(0)
            try: row = dict(q, plain=answer(post, i, q, False), may=answer(post, i, q, True))
            except Exception as x: bad.append(x); return
            with lock:
                open(out, "a", encoding="utf-8").write(json.dumps(row, ensure_ascii=False) + "\n"); made[0] += 1
                if made[0] in (1, 10, 50) or made[0] % 100 == 0: print(f"{made[0]} questions, {(time.time() - t0) / made[0]:.2f} s each; {q['ask'][:80]!r} key {q['key'][:40]!r} plain {row['plain']} may {row['may']}", flush=True)
    T = [threading.Thread(target=lane, args=(i,)) for i in range(LANES)]; [t.start() for t in T]; [t.join() for t in T]
    if bad: raise bad[0]
    print("FACTS DONE" if not todo else f"time is up, {len(todo)} questions left", flush=True)


# ------------------------------------------------------------------ the judge

def interval(d, draws=4000):
    G = random.Random(1); m = sorted(mean(G.choices(d, k=len(d))) for _ in range(draws)); return mean(d), m[int(.025 * draws)], m[int(.975 * draws) - 1]


def judge(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    for r in rows: r["ok"], r["silent"], r["ok2"], r["quiet"] = right(r["plain"][0], r["key"], r["type"]), bool(UNSURE.search(r["plain"][0])), right(r["may"][0], r["key"], r["type"]), bool(UNSURE.search(r["may"][0]))
    n = len(rows); W, G = [r for r in rows if not r["ok"] and not r["silent"]], [r for r in rows if r["ok"]]; print(f"{n} questions; plain: right {len(G) / n:.1%}, wrong {len(W) / n:.1%}, silent {mean([r['silent'] for r in rows]):.1%}")
    for t in LIMITS[1:]: print(f"  dial under {t:.0%}: {mean([r['plain'][1] < t for r in W]):.0%} of the wrong, {mean([r['plain'][1] < t for r in G]):.0%} of the right answers")
    for lo, hi in ((0, .1), (.1, .3), (.3, .6), (.6, .9), (.9, 1.01)): v = [r["ok"] for r in rows if lo <= r["plain"][1] < hi]; print(f"  dial {lo:.0%} to {min(hi, 1):.0%}: {len(v)} answers, right {mean(v):.0%}")
    point = lambda r, t: 0 if r["silent"] or r["plain"][1] < t else 1 if r["ok"] else -1; best = lambda S: max(LIMITS, key=lambda t: (sum(point(r, t) for r in S), -t)); ids = sorted(r["id"] for r in rows); random.Random(7).shuffle(ids); half = set(ids[:n // 2]); A, B = [r for r in rows if r["id"] in half], [r for r in rows if r["id"] not in half]; limit = {True: best(B), False: best(A)}
    cut = lambda r: r["plain"][1] < limit[r["id"] in half]; caught, lost = mean([cut(r) for r in W]), mean([cut(r) for r in G]); dial = [point(r, limit[r["id"] in half]) for r in rows]; may = [0 if r["quiet"] else 1 if r["ok2"] else -1 for r in rows]; d = interval([a - b for a, b in zip(dial, may)])
    share = lambda v: (mean([x == 1 for x in v]), mean([x == -1 for x in v])); told = lambda name, v: print(f"{name}: right {share(v)[0]:.1%}, wrong {share(v)[1]:.1%}, made up among the not right {share(v)[1] / max(1e-9, 1 - share(v)[0]):.0%}, right minus wrong {100 * mean(v):+.1f}")
    told("never silent", [point(r, 0) for r in rows]); told(f"dial, limits {limit[True]:.0%} and {limit[False]:.0%}", dial); told("one sentence", may)
    print("KNOWS WHAT IT DOES NOT KNOW:", "YES" if caught >= .7 and lost <= .2 else "NO", f"catches {caught:.0%} of the wrong, {lost:.0%} of the right answers"); print("BETTER THAN A SENTENCE:", "YES" if d[0] >= .05 and d[1] > 0 else "NO", f"{100 * d[0]:+.1f} points ({100 * d[1]:+.1f} to {100 * d[2]:+.1f})"); return caught, lost, d


if __name__ == "__main__": dict(run=run, judge=judge)[sys.argv[1]](*sys.argv[2:])
