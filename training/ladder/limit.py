"""Does the app stop Muse too early? The app ends every thought at 12,000 words (tokens) and asks for the answer. Here both versions may write up to 24,000, and the app's version is ALSO stopped at 12,000 exactly as the app does it, from the same beginning.
python limit.py FOLDER PORT MINUTES PROBLEMS_AT_ONCE OUT.jsonl [SURE.json]      ladder problems from 1,800 to 2,700. Only an exam, never training material.
plain = Muse as downloaded, thinking level high. app = both add-ons, level xhigh and the sentence about efficient thinking, as in the user's app. app-12k = app, stopped like in the app.
Reading, fixed on 28 December before the run. Unit: the problem, 4,000 draws.
1. LIMIT: the app's limit goes up if app solves at least 3 points more than app-12k and more in at least 90% of the draws.
2. ADD-ONS: app against plain at equal room: BETTER or WORSE only if the 95% interval leaves out 0.
3. SAY IT, PROVE IT, STOP (says.py; added 28 December 15:44, before the run): the app's thought is also stopped at up to four places where Muse itself says that the solution stands; the program written there is tried on the EXAMPLES of the task. First one that passes them counts, if none does the app-12k result; every word of these side answers is paid for. ALIVE if it solves at most 2 points fewer than app-12k with at most 75% of the words, else DEAD.
Whoever is still writing when the time is up counts as unsolved for every length beyond what he has written; problems with an arm that did not reach 24,000 or its end are named. No new problem starts in the last 30 minutes."""
import collections, concurrent.futures as cf, json, os, random, sys, threading, time, urllib.request
from pathlib import Path
import ladder, native, says
from answers import code_block
MOST, CAP, REST, LEG, LOW, HIGH, LAST = 24000, 12000, 5000, 6000, 1800, 2700, 1800
STOP_NOW, LINE = " I have thought long enough; now the next step.", "Think efficiently: use only the reasoning needed to decide the next step."
ARMS = {"plain": ("muse", "high", ""), "app": ("app", "xhigh", LINE)}


def post(port, path, body, seconds=600):
    return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=max(20, seconds)))


def words(port, text): return post(port, "/tokenize", dict(model="muse", prompt=text, add_special_tokens=False))["tokens"]


def write(port, model, ids, most, seconds):
    c = post(port, "/v1/completions", dict(model=model, prompt=ids, max_tokens=most, temperature=1.0, top_p=.95, top_k=64, stop_token_ids=[EOT[0]], skip_special_tokens=False, spaces_between_special_tokens=False, return_token_ids=True), seconds)["choices"][0]
    return c["token_ids"], c["text"], c["finish_reason"]


def answer(text):
    """What Muse says to the user, without its thoughts."""
    return text.rsplit("to=user<|message|>", 1)[1].split("<|eot|>")[0] if "to=user<|message|>" in text else ""


EOT, EOM, TURN = [0], [0], []


def setup(port):
    EOT[:], EOM[:], TURN[:] = words(port, "<|eot|>"), words(port, "<|eom|>"), words(port, STOP_NOW + "<|eom|><|start|>assistant to=user<|message|>"); assert len(EOT) == len(EOM) == 1 and EOM[0] in TURN, (EOT, EOM, TURN)


def capped(port, arm, t, seconds):
    """One try under the app's rule: a thought that reaches arm["cap"] words is ended, then up to arm["rest"] words for the answer. The answer never gets less room because the thought was long."""
    if TURN == []: setup(port)
    t0, end = time.time(), time.time() + seconds; q = [dict(role="system", content=arm["line"])] * bool(arm.get("line")) + [dict(role="user", content=ladder.question(t))]; cap, rest = arm["cap"], arm.get("rest", REST)
    start = post(port, "/tokenize", dict(model="muse", messages=q, add_generation_prompt=True, chat_template_kwargs=arm["chat_template_kwargs"]))["tokens"]; ids, text, why = write(port, arm["model"], start, cap, end - time.time()); forced = why == "length" and EOM[0] not in ids; n = len(ids); thought = text.split("<|eom|>")[0]; before = thought[:thought.find("<|message|>") + 11] if "<|message|>" in thought else ""; thought = thought[len(before):]
    if why == "length":
        ids2, text2, why = write(port, arm["model"], start + ids + (TURN if forced else []), rest, end - time.time()); n += len(ids2); text = "to=user<|message|>" + text2 if forced else text + text2
    return dict(text=answer(text), thinking=thought, head=before, end="stop" if why == "stop" else "length", tokens=n, seconds=round(time.time() - t0, 1), forced=forced)


def check(folder, port, model, book=None, cap=1500, n=8):
    """Before the long run: stops real thoughts very early, as the app does, and looks whether a program comes back. Costs a minute. BOOK: the thoughts are written there as if they were right tries, so that demand.py can be tried on them."""
    P = sorted(json.loads((Path(folder) / "tasks.json").read_text("utf-8")), key=lambda t: t["rating"])[:n]; arm = dict(model=model, line=LINE, cap=cap, chat_template_kwargs=dict(reasoning_effort="xhigh")); setup(port)
    with cf.ThreadPoolExecutor(n) as pool: R = list(pool.map(lambda t: capped(port, arm, t, 400), P))
    [print(f"   {t['id']:8} thought ended for him {r['forced']} | {r['end']:6} {r['tokens']:5} words | program {bool(code_block(r['text']))} | {r['text'][:60]!r}", flush=True) for t, r in zip(P, R)]; good = sum(r["end"] == "stop" and bool(code_block(r["text"])) for r in R)
    assert sum(r["forced"] for r in R) >= n // 2 and good >= .7 * n, f"the exam's own way of stopping does not work: {good} of {n} programs"; book and Path(book).write_text("\n".join(json.dumps(dict(id=t["id"], take=0, cls="solved", thinking=r["thinking"], text=r["text"], tokens=r["tokens"], end="stop")) for t, r in zip(P, R)), "utf-8"); print("CHECK DONE:", good, "of", n, "programs after a stopped thought", flush=True)


def main(folder, port, minutes, at_once, out, sure=None, judge=native.judge, prove=native.prove):
    prove(); setup(port); folder, end, rows, lock = Path(folder), time.time() + float(minutes) * 60, [], threading.Lock(); left = lambda: end - time.time()
    while not (folder / "tasks.json").exists() and left() > 600: time.sleep(5)
    P = [t for t in json.loads((folder / "tasks.json").read_text("utf-8")) if LOW <= t["rating"] <= HIGH and (sure is None or t["id"] in sure)]; print(len(P), f"problems from {LOW} to {HIGH}, {at_once} at once, up to {MOST} words, {left() / 60:.0f} minutes", flush=True); check = cf.ThreadPoolExecutor(3)

    def mark(t, arm, text, n, why, thought):
        if why == "stop":
            try: c, how = judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code_block(answer(text)))[:2]
            except Exception as e: c, how = "late", f"judge: {type(e).__name__} {str(e)[:80]}"
        else: c, how = "open", why
        with lock: rows.append(dict(id=t["id"], rating=t["rating"], arm=arm, cls=c, why=how, tokens=n, thought=thought, end=why)); open(out, "a", encoding="utf-8").write(json.dumps(rows[-1] | dict(text=answer(text))) + "\n"); print(f"{len(rows):3} {arm:8} {c:6} {t['rating']:.0f} {t['id']:8} {n:6} words, thought {thought:6} {how[:40]} | {left() / 60:.0f} minutes left", flush=True)

    def capped(t, model, start, ids):
        try: more, text, why = write(port, model, start + ids[:CAP] + TURN, REST, left()); check.submit(mark, t, "app-12k", "to=user<|message|>" + text, CAP + len(more), "stop" if why == "stop" else "cut off", CAP)
        except Exception as e: print("no answer after the stop:", t["id"], type(e).__name__, str(e)[:90], flush=True)

    def said(t, model, start, before, k, kind):
        try:
            ids = words(port, before); more, text, why = write(port, model, start + ids + TURN, REST, left()); text = "to=user<|message|>" + text; code = code_block(answer(text)) if why == "stop" else None
            E = [dict(input=e["input"], output=e["output"]) for e in t.get("examples") or []]; shown = bool(code and E) and judge(t, E, code)[0] == "solved"; c = judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code)[0] if code else "open"
            with lock: rows.append(dict(id=t["id"], rating=t["rating"], arm=f"say{k}", cls=c, kind=kind, at=len(ids), cost=len(more), shown=shown, tokens=len(ids) + len(more), end=why)); open(out, "a", encoding="utf-8").write(json.dumps(rows[-1] | dict(text=answer(text))) + "\n")
        except Exception as e: print("no answer at", t["id"], k, type(e).__name__, str(e)[:90], flush=True)

    def one(t, arm):
        model, level, line = ARMS[arm]; q = [dict(role="user", content=ladder.question(t))]; q = [dict(role="system", content=line)] * bool(line) + q; got, text, why, side, thought = [], "", "length", None, 0
        try:
            start = post(port, "/tokenize", dict(model="muse", messages=q, add_generation_prompt=True, chat_template_kwargs=dict(reasoning_effort=level)))["tokens"]
            while why == "length" and len(got) < MOST:
                if left() < 60: why = "time is up"; break
                ids, more, why = write(port, model, start + got, min(LEG, MOST - len(got)), left()); got += ids; text += more; thought = got.index(EOM[0]) if EOM[0] in got else len(got)
                if arm == "app" and side is None and thought >= CAP and len(got) >= CAP: side = threading.Thread(target=capped, args=(t, model, start, list(got))); side.start()
        except Exception as e: why = "time is up" if left() < 90 else f"{type(e).__name__} {str(e)[:60]}"
        why = "cut off" if why == "length" else why; check.submit(mark, t, arm, text, len(got), why, thought)
        if side: side.join()
        if arm == "app" and left() > 300:
            with cf.ThreadPoolExecutor(4) as four: [four.submit(said, t, model, start, text[:p], k, kind) for k, (p, kind) in enumerate(says.places(text.split("<|eom|>")[0]), 1)]

    def problem(t):
        if left() < LAST: return
        with cf.ThreadPoolExecutor(2) as two: list(two.map(lambda a: one(t, a), ARMS))
    with cf.ThreadPoolExecutor(int(at_once)) as pool: list(pool.map(problem, P))
    check.shutdown(wait=True); return report(rows)


def draws(n, k=4000, seed=1): r = random.Random(seed); return [[r.randrange(n) for _ in range(n)] for _ in range(k)]


def prove_and_stop(F, ok):
    """What the rule would have done with the same thoughts."""
    n, res = len(F), []
    for v in F:
        paid, end, last = 0, None, v["app-12k"]
        for r in (v[k] for k in ("say1", "say2", "say3", "say4") if k in v and v[k]["at"] < min(CAP, v["app"]["thought"])):
            paid += r["cost"]
            if r["shown"]: end = r; break
        res.append((ok(end) if end else ok(last), (end["at"] if end else last["tokens"]) + paid, ok(last), last["tokens"], bool(end)))
    S = [r for v in F for k, r in v.items() if k.startswith("say")]; d = [100 * (a - c) for a, _, c, _, _ in res]; m = sum(d) / n; w = sum(x[1] for x in res) / sum(x[3] for x in res); s = sorted(sum(d[i] for i in x) / n for x in draws(n)); good = m >= -2 and w <= .75 and any(x[4] for x in res)
    print(f"   SAY IT, PROVE IT, STOP: {len(S)} places, program there passes the examples {sum(r['shown'] for r in S)}, of these right at all tests {sum(r['shown'] and ok(r) for r in S)}, right but examples not passed {sum(ok(r) and not r['shown'] for r in S)}\n      stopped early {sum(x[4] for x in res)} of {n} | solved {sum(x[0] for x in res)} against {sum(x[2] for x in res)} ({m:+.1f} points, 95% {s[int(.025 * len(s))]:+.1f} to {s[int(.975 * len(s)) - 1]:+.1f}) | newly solved {sum(x > 0 for x in d)}, lost {sum(x < 0 for x in d)} | words {w:.0%} ->", "ALIVE" if good else "DEAD", flush=True)
    for k in ("say1", "say2", "say3", "say4"): R = [v[k] for v in F if k in v]; R and print(f"      {k}: {len(R)}, right {sum(map(ok, R))}, passes the examples {sum(r['shown'] for r in R)}, at {sum(r['at'] for r in R) / len(R):.0f} words, the answer costs {sum(r['cost'] for r in R) / len(R):.0f}", dict(collections.Counter(r["kind"] for r in R)), flush=True)
    return m, w, good


def report(rows):
    T = {}; [T.setdefault(r["id"], {}).__setitem__(r["arm"], r) for r in rows if r["cls"] != "late"]; short = []
    for i, v in T.items():
        if "app" in v and "app-12k" not in v and v["app"]["thought"] < CAP: v["app-12k"] = v["app"]
        short += [f"{i} {a} {v[a]['tokens']}" for a in ARMS if a in v and v[a]["end"] not in ("stop", "cut off")]
    F = [v for v in T.values() if set(v) >= {"plain", "app", "app-12k"}]; n = len(F); print(f"\nLIMIT: {n} problems with everything | ended by the clock before {MOST}: {len(short)} {short[:12]}"); 
    if n < 5: print("too few"); return None
    ok = lambda r, most=10**9: r["cls"] == "solved" and r["tokens"] <= most
    for a in ("plain", "app", "app-12k"): R = [v[a] for v in F]; S = sorted(r["tokens"] for r in R if ok(r)); print(f"   {a:8} solved {len(S):3} of {n} | wrong or slow {sum(r['cls'] in ('wrong', 'slow') for r in R)} | not finished {sum(r['end'] != 'stop' for r in R)} | words {sum(r['tokens'] for r in R) / n:.0f}, middle right answer {S[len(S) // 2] if S else 0} | solved within " + ", ".join(f"{m // 1000}k {sum(ok(r, m) for r in R)}" for m in range(4000, MOST + 1, 4000)))
    D = draws(n); out = {}
    for name, a, b in (("LIMIT  app against app-12k", "app", "app-12k"), ("ADD-ONS app against plain", "app", "plain")):
        d = [100 * (ok(v[a]) - ok(v[b])) for v in F]; m = sum(d) / n; s = sorted(sum(d[i] for i in x) / n for x in D); up = sum(x > 1e-9 for x in s) / len(s); lo, hi = s[int(.025 * len(s))], s[int(.975 * len(s)) - 1]; out[a, b] = m, lo, hi, up
        print(f"   {name}: {m:+.1f} points (95% {lo:+.1f} to {hi:+.1f}), more in {up:.0%} of the draws | newly solved {sum(x > 0 for x in d)}, lost {sum(x < 0 for x in d)} ->", ("RAISE THE LIMIT" if m >= 3 and up >= .9 else "leave the limit") if b == "app-12k" else "BETTER" if lo > 0 else "WORSE" if hi < 0 else "no difference shown", flush=True)
    out["say"] = prove_and_stop(F, ok)
    both = [(v["app"]["tokens"], v["plain"]["tokens"]) for v in F if ok(v["app"]) and ok(v["plain"])]; both and print(f"   solved by both: {len(both)}, words of app against plain: {sum(a for a, _ in both) / sum(b for _, b in both):.0%}", flush=True); return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "check": check(a[1], int(a[2]), *a[3:5]); raise SystemExit
    os.nice(10); main(a[0], int(a[1]), float(a[2]), int(a[3]), a[4], set(json.loads(Path(a[5]).read_text())) if len(a) > 5 else None); print("LIMIT DONE")
