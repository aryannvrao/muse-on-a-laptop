"""The lab inside the thought (28 December 2026, loop round 6). In 36 of 46 unfinished thoughts Muse wishes for a machine ("we can't run program", "let's brute mental search") and plays small cases by hand.
The old workbench (bench.py, dead) made Muse end its thought before every experiment, and the thought was lost. Here the thought is only paused: at the third test by hand one sentence and an open program are written into it, Muse writes the program, the machine runs it, what it prints goes into the thought, and Muse thinks on with everything it knew.
Both arms start from the SAME place of the same thought, with the same words left (a thought ends at CAP words, then the answer, as in the app):
   alone   Muse simply thinks on (fresh; the old end of the thought is not used, so nothing is picked by luck)
   lab     the sentence, the program, the result, then on; up to MOST_RUNS programs
MARKS, fixed on 28 December before any run. Unit: the problem, 4,000 draws, only problems that Muse failed at least once.
   WORKS   at least 60% of the first programs compile and print something. Else the lab itself is broken and nothing else is read.
   ALIVE   lab solves at least 8 points more, and more in at least 90% of the draws. Needs 20 problems.
   HARM    problems that were always solved are shown apart: more than 5 points fewer there = only for thoughts that are already long.
python lab.py FOLDER PORT MINUTES TRIES.jsonl OUT.jsonl [AT_ONCE]      same server and MUSE_WHO as the practice. Only on Kaggle and Colab, only older contests."""
import collections, concurrent.futures as cf, json, os, random, re, shutil, sys, tempfile, threading, time
from pathlib import Path
import ladder, limit, native
from answers import code_block
CAP, REST, EARLY, LATE, RUNS, PROGRAM, SECONDS, SHOW = 12000, 5000, 1500, 8000, 4, 2500, 10, 1500
BELL = re.compile(r"counter-?example|brute[^.\n]{0,20}(mental|by hand|in (my )?head)|mental(ly)? (search|simul|brute|test)|let'?s (test|try|check|simulate|verify)[^.\n]{0,40}(small|example|case|random|n ?= ?\d|line|path|tree|\d)|(test|try|check|verify) (with|on|for) (a )?(small|random|n ?= ?\d)|(is (this|that|it) (always )?(true|correct|optimal|sufficient)\?)|hypothes|conjecture", re.I)
SAY = "\n\nI keep testing this by hand. A machine is faster: it runs every C++20 program that I write in a ```run block (no input, 10 seconds) and shows me what it prints. So I let it settle the open question by brute force on all small cases.\n\n"
OPEN, HEAD = "```run\n", "#include <bits/stdc++.h>\nusing namespace std;\n"


def place(thinking, ratio):
    """Where the bell rings: the end of the paragraph with the third test by hand, between EARLY and LATE words. RATIO: letters per word. None: it never rings."""
    hits = [m.start() for m in BELL.finditer(thinking)]
    for h in hits[2:]:
        e = re.compile(r"\n\s*\n").search(thinking, h); e = e.start() if e else None
        if e is None or e > LATE * ratio: return None
        if e >= EARLY * ratio: return e
    return None


def machine(code):
    d = tempfile.mkdtemp(prefix="lab-")
    try:
        p = native.build(code, d)
        if not p: return False, "it does not compile"
        state, out = native.run(p, "", SECONDS, 2_000_000); out = out.strip(); short = out if len(out) <= SHOW else out[:SHOW * 2 // 3] + "\n[...]\n" + out[-SHOW // 3:]; return state == "value" and bool(out), short if state == "value" and out else "nothing" if state == "value" else {"slow": "stopped after 10 seconds"}.get(state, state)
    finally: shutil.rmtree(d, ignore_errors=True)


def write(port, model, ids, most, seconds, stop=()):
    """-> text, words, why: "stop" (Muse ended its turn), "length" or the string at which it stopped"""
    c = limit.post(port, "/v1/completions", dict(model=model, prompt=ids, max_tokens=most, temperature=1.0, top_p=.95, top_k=64, stop_token_ids=[limit.EOT[0]], stop=list(stop), include_stop_str_in_output=True, skip_special_tokens=False, spaces_between_special_tokens=False, return_token_ids=True), seconds)["choices"][0]
    why = c["finish_reason"]; s = c.get("stop_reason"); return c["text"], len(c["token_ids"]), s if why == "stop" and isinstance(s, str) else why


def think(port, model, start, body, use, left, lab=machine):
    """Goes on from the place BODY (text of the thought so far). -> dict(text = answer, words, runs, good, thinking)"""
    ids = lambda s: limit.words(port, s) if s else []; new, runs, good = "", 0, []; used = lambda: len(ids(body + new)); room = lambda: CAP - used()

    def program():
        nonlocal new, runs
        new += OPEN + HEAD; text, _, why = write(port, model, start + ids(body + new), max(1, min(PROGRAM, room())), left(), ["\n```"])
        if why != "\n```" or "<|eom|>" in text: runs += 1; good.append(False); new += re.split(r"<\|e(?:om|ot)\|>", text)[0].rstrip("`\n") + "\n```\nThe machine says: the program was not finished, so nothing was run.\n"; return True      # too long, or Muse left the thought in the middle of it: the thought goes on all the same
        new += text; code = (HEAD + text)[:-4]; ok, out = lab(code); runs += 1; good.append(ok); new += f"\nThe machine printed:\n```\n{out}\n```\n" if ok else f"\nThe machine says: {out}\n"; return True
    if use: new += SAY; on = program()
    else: on = True
    while on and room() > 0:
        text, _, why = write(port, model, start + ids(body + new), room(), left(), [OPEN] if use and runs < RUNS else []); new += text
        if why == OPEN: new = new[:-len(OPEN)]; on = room() > 300 and program(); continue
        if why == "stop": return dict(text=limit.answer(new), words=used(), runs=runs, good=good, thinking=new)
        break
    forced = "<|eom|>" not in new; more, n, why = write(port, model, start + ids(body + new) + (limit.TURN if forced else []), REST, left()); whole = "to=user<|message|>" + more if forced else new + more
    return dict(text=limit.answer(whole) if why == "stop" else "", words=used() + n, runs=runs, good=good, thinking=new)


def verdict(rows, name):
    P = collections.defaultdict(lambda: dict(alone=[], lab=[])); [P[r["id"]][r["arm"]].append(r["ok"]) for r in rows]; V = [v for v in P.values() if v["alone"] and v["lab"]]
    if not V: return None
    m = lambda x: sum(x) / len(x); D = [100 * (m(v["lab"]) - m(v["alone"])) for v in V]; s = sorted(sum(D[i] for i in d) / len(D) for d in ladder.draws(len(D), 4000)); sure = sum(x > 1e-9 for x in s) / len(s); d = sum(D) / len(D)
    print(f"{name}: {len(V)} problems | alone {100 * sum(m(v['alone']) for v in V) / len(V):.1f}%, lab {100 * sum(m(v['lab']) for v in V) / len(V):.1f}% | {d:+.1f} (95% {s[100]:+.1f} to {s[3899]:+.1f}), more in {sure:.0%} of the draws | words " + ", ".join(f"{a} {sum(r['words'] for r in rows if r['arm'] == a) / max(1, sum(r['arm'] == a for r in rows)):.0f}" for a in ("alone", "lab"))); return len(V), d, sure


def report(rows, need=20):
    L = [r for r in rows if r["arm"] == "lab" and r["good"]]; first = sum(r["good"][0] for r in L) / max(1, len(L)); works = len(L) >= 10 and first >= .6; print(f"LAB: {len(L)} thoughts with a program, {sum(r['runs'] for r in L) / max(1, len(L)):.1f} programs each, the first one works in {first:.0%} -> {'WORKS' if works else 'BROKEN'}")
    a = verdict([r for r in rows if not r["always"]], "FAILED AT LEAST ONCE"); b = verdict([r for r in rows if r["always"]], "ALWAYS SOLVED"); say = "BROKEN" if not works else "TOO FEW" if not a or a[0] < need else "ALIVE" if a[1] >= 8 and a[2] >= .9 else "DEAD"; print("LAB", say, "| HARM" if b and b[1] < -5 else "", flush=True); return say


def run(folder, port, minutes, tries, out, at_once=64, judge=native.judge, prove=native.prove, lab=machine, last=900, seed=1):
    prove(); limit.setup(port); os.chmod(Path(folder) / "tests", 0o700); folder, end, lock, rows = Path(folder), time.time() + float(minutes) * 60, threading.Lock(), []; left = lambda: end - time.time(); who = dict(model="muse", level=ladder.EFFORT, line="") | json.loads(os.environ.get("MUSE_WHO") or "{}"); T = {t["id"]: t for t in json.loads((folder / "tasks.json").read_text("utf-8"))}; B = [r for r in map(json.loads, open(tries, encoding="utf-8")) if r["cls"] != "late" and r["id"] in T]; by = collections.defaultdict(list); [by[r["id"]].append(r["cls"] == "solved") for r in B]; check = cf.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)); C = []
    for r in B: ratio = (len(r["thinking"]) + len(r["text"])) / max(1, r["tokens"]); e = place(r["thinking"], ratio); e and C.append((r, e))
    random.Random(seed).shuffle(C); seen = collections.Counter(); C = [(r, e, seen.update([r["id"]]) or seen[r["id"]]) for r, e in C]; C.sort(key=lambda x: (all(by[x[0]["id"]]), x[2])); print(f"the bell rings in {len(C)} of {len(B)} thoughts, {len({r['id'] for r, _, _ in C if not all(by[r['id']])})} problems that Muse failed at least once, {left() / 60:.0f} minutes", flush=True); head = []

    def begin(t):
        q = [dict(role="system", content=who["line"])] * bool(who["line"]) + [dict(role="user", content=ladder.question(t))]; s = limit.post(port, "/tokenize", dict(model="muse", messages=q, add_generation_prompt=True, chat_template_kwargs=dict(reasoning_effort=who["level"])))["tokens"]
        with lock:
            if not head: b = limit.write(port, who["model"], s, 16, 120)[1]; head.append(b[:b.index("<|message|>") + len("<|message|>")])
        return s

    def one(x):
        n, (r, e, _), arm = x; t = T[r["id"]]
        if left() < last: return
        try: a = think(port, who["model"], begin(t), head[0] + r["thinking"][:e], arm == "lab", left, lab); check.submit(mark, n, r, t, arm, a)
        except Exception as ex: print("lost:", r["id"], arm, type(ex).__name__, str(ex)[:90], flush=True)

    def mark(n, r, t, arm, a):
        code = code_block(a["text"])
        try: ok = bool(code) and judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code)[0] == "solved"
        except Exception as ex: print("judge:", type(ex).__name__, str(ex)[:80], flush=True); return
        with lock: rows.append(dict(n=n, id=t["id"], take=r["take"], arm=arm, ok=ok, always=all(by[t["id"]]), first=r["cls"], **{k: a[k] for k in ("words", "runs", "good")})); open(out, "a", encoding="utf-8").write(json.dumps(rows[-1] | dict(text=a["text"], thinking=a["thinking"])) + "\n")
    with cf.ThreadPoolExecutor(int(at_once)) as pool: list(pool.map(one, [(n, x, arm) for n, x in enumerate(C) for arm in ("alone", "lab")]))
    check.shutdown(wait=True); whole = collections.Counter(r["n"] for r in rows); return report([r for r in rows if whole[r["n"]] == 2])


if __name__ == "__main__": a = sys.argv[1:]; os.nice(10); run(a[0], int(a[1]), float(a[2]), a[3], a[4], *map(int, a[5:6])); print("LAB DONE")
