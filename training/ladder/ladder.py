"""How hard may a problem be for Muse? python ladder.py FOLDER PORT AT_ONCE MINUTES ARMS.json [SURE.json]   ARMS.json: {name: fields that go into every question, for example {"model": "muse"}}
Every problem goes to every arm, back to back, one problem of every step of difficulty after the other, until the time is up. The answers are judged on the processors while the card goes on.
height = the difficulty at which half of the problems are solved: chance = 1 / (1 + 10 ** ((difficulty - height) / 400)), as in the contests themselves.
Reading, fixed on 28 December before the first run: two arms differ only if the 95% interval of the paired difference leaves out 0. Memory of old contests lifts the height of all arms alike, so it is no number to compare with people."""
import concurrent.futures as cf, collections, json, math, os, random, sys, threading, time, urllib.request
from pathlib import Path
import native, tasks
from answers import code_block
TOP = int(os.environ.get("MUSE_TOP") or 9999)      # hardest problem asked: what nobody solves says nothing about a gain
MOST, EFFORT = int(os.environ.get("MUSE_MOST") or 16000), "high"      # words (tokens) of one answer with its thinking


def question(t):
    f = lambda k: (t.get(k) or "").strip(); e = "".join(f"\nExample {n}, input:\n```\n{x['input'].strip()}\n```\nOutput:\n```\n{x['output'].strip()}\n```\n" for n, x in enumerate(t["examples"] or [], 1))
    return f"Write a C++20 program that solves this task. Time limit: {t['time_limit']} seconds, memory limit: {t['memory_limit']} MB.\n\n# {f('title')}\n\n{f('description')}\n\n## Input\n{f('input_format')}\n\n## Output\n{f('output_format')}\n{e}" + (f"\nNote: {f('note')}\n" if f("note") else "") + "\nThe program reads from standard input and prints to standard output. End your answer with the complete program in one ```cpp block."


def messages(q, line=""): return [dict(role="system", content=line)] * bool(line) + [dict(role="user", content=q)]


def ask(port, arm, t, seconds):      # "line" in an arm = the sentence Muse gets before the question, as in the app; "cap" = the thought is ended there and the answer asked for, as in the app
    if arm.get("cap"): import limit; return limit.capped(port, arm, t, seconds)
    arm = dict(arm); b = dict(messages=messages(question(t), arm.pop("line", "")), max_tokens=MOST, chat_template_kwargs=dict(reasoning_effort=EFFORT)) | arm; t0 = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=max(30, seconds)))
    c = r["choices"][0]; return dict(text=c["message"].get("content") or "", end=c["finish_reason"], tokens=r["usage"]["completion_tokens"], seconds=round(time.time() - t0, 1))


def height(rows, low=0, high=5000):
    """The most likely height for solved / not solved at these difficulties; with one more win and one more loss at the ends, so that it always exists."""
    X = [(r["rating"], r["cls"] == "solved") for r in rows] + [(low, True), (high, False)]
    for _ in range(40):
        m = (low + high) / 2; more = sum(y - 1 / (1 + 10 ** ((d - m) / 400)) for d, y in X); low, high = (m, high) if more > 0 else (low, m)
    return low


def draws(n, k=2000, seed=1): r = random.Random(seed); return [[r.randrange(n) for _ in range(n)] for _ in range(k)]


def report(rows, arms):
    T = collections.defaultdict(dict); [T[r["id"]].__setitem__(r["arm"], r) for r in rows if r["cls"] != "late"]; full = [v for v in T.values() if set(v) >= set(arms)]; late = sum(r["cls"] == "late" for r in rows); out = {}
    print(f"\nLADDER: {len(full)} problems with every arm" + (f" | {late} answers came too late and were left out" if late else ""))
    if len(full) < 5: print("too few"); return out
    D = draws(len(full))
    for a in arms:
        R = [v[a] for v in full]; h = height(R); s = sorted(height([R[i] for i in d]) for d in D[:400]); out[a] = h, s[10], s[389]; n = collections.Counter(r["cls"] for r in R)
        print(f"   {a:12} height {h:5.0f} (95%: {s[10]:.0f} to {s[389]:.0f}) | solved {n['solved']} of {len(R)} | wrong {n['wrong']} | slow {n['slow']} | open {n['open']}, cut off {sum(r['end'] != 'stop' for r in R)} | thought ended for him {sum(bool(r.get('forced')) for r in R)} | words {sum(r['tokens'] for r in R) / len(R):.0f}, solved ones {sum(r['tokens'] for r in R if r['cls'] == 'solved') / max(1, n['solved']):.0f}")
        S = collections.defaultdict(list); [S[tasks.step(r["rating"])].append(r["cls"] == "solved") for r in R]; print("     ", " | ".join(f"{k}: {sum(v)}/{len(v)}" for k, v in sorted(S.items())))
    one = arms[0]
    for a in arms[1:]:
        for name, V in (("all", full), ("both finished", [v for v in full if v[a]["end"] == v[one]["end"] == "stop"])):
            if len(V) < 5: continue
            d = [100 * ((v[a]["cls"] == "solved") - (v[one]["cls"] == "solved")) for v in V]; s = sorted(sum(d[i] for i in x) / len(d) for x in (D if V is full else draws(len(d)))); lo, hi = s[int(.025 * len(s))], s[int(.975 * len(s)) - 1]; out[a, name] = sum(d) / len(d), lo, hi
            print(f"   {a} against {one}, {name} (n {len(V)}): {sum(d) / len(d):+.1f} points (95% {lo:+.1f} to {hi:+.1f}), newly solved {sum(x > 0 for x in d)}, lost {sum(x < 0 for x in d)} ->", "BETTER" if lo > 0 else "WORSE" if hi < 0 else "no difference shown", flush=True)
    return out


def main(folder, port, at_once, minutes, arms, sure=None, book="/kaggle/working/ladder.jsonl", talk=ask):
    folder, end, lock, rows, speeds, steps = Path(folder), time.time() + minutes * 60, threading.Lock(), [], [], collections.defaultdict(list); native.prove()
    while not (folder / "tasks.json").exists() and time.time() < end - 300: time.sleep(5)      # it is being prepared beside
    P = [t for t in json.loads((folder / "tasks.json").read_text("utf-8")) if (sure is None or t["id"] in sure) and t["rating"] <= TOP]; print(len(P), "problems,", list(arms), f"{at_once} at once, {(end - time.time()) / 60:.0f} minutes", flush=True); check = cf.ThreadPoolExecutor(max(2, os.cpu_count() // 2)); left = [(t, a) for t in P for a in arms]; judged = []

    def last_start(): return end - (1.2 * MOST / sorted(speeds)[len(speeds) // 4] if len(speeds) > 7 else 360)      # a new question must still be able to finish

    def mark(t, a, r):
        if r is None: c, why, n = "late", "", 0
        elif r["end"] != "stop": c, why, n = "open", "cut off", 0
        else:
            try: c, why, n = native.judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code_block(r["text"]))
            except Exception as e: c, why, n = "late", f"judge: {type(e).__name__} {str(e)[:80]}", 0
        x = dict(id=t["id"], arm=a, rating=t["rating"], cls=c, why=why, right=n, tokens=(r or {}).get("tokens", 0), end=(r or {}).get("end", ""), forced=(r or {}).get("forced", False), seconds=(r or {}).get("seconds", 0))
        with lock:
            rows.append(x); c != "late" and steps[tasks.step(t["rating"])].append(c == "solved"); open(book, "a", encoding="utf-8").write(json.dumps(x | {k: (r or {}).get(k, "") for k in ("text", "thinking", "head")}) + "\n")
            print(f"{len(rows)} {c:6} {t['rating']:.0f} {t['id']:8} {a:10} {x['tokens']:6} words {x['seconds']:6} s {why[:60]}", flush=True)

    def lane():
        while True:
            with lock:
                while left:      # a step where everything or nothing is solved (10 answers) says no more
                    v = steps[tasks.step(left[0][0]["rating"])]
                    if left[0][1] == next(iter(arms)) and len(v) >= 10 and sum(v) in (0, len(v)): del left[:len(arms)]
                    else: break
                if not left or time.time() > last_start(): return      # MUSE_MOST = longest answer possible in this exam
                t, a = left.pop(0)
            try: r = talk(port, arms[a], t, end - time.time())
            except Exception as e: r = None; print("no answer:", t["id"], a, type(e).__name__, str(e)[:100], flush=True)
            if r and r["seconds"]: speeds.append(r["tokens"] / r["seconds"])
            judged.append(check.submit(mark, t, a, r))
    L = [threading.Thread(target=lane) for _ in range(at_once)]; [x.start() for x in L]; [x.join() for x in L]; check.shutdown(wait=True); return report(rows, list(arms))


def pool(rows, seed=1):
    """Several rounds together: the mean of all tries of a problem per arm, then the paired difference per problem. The draws go over problems, not over tries. -> {arm: (difference, low, high)} in points"""
    T = collections.defaultdict(lambda: collections.defaultdict(list)); arms = sorted(dict.fromkeys(r["arm"] for r in rows), key=lambda a: a not in ("app", "Muse"));      # the old one is the measure, whoever finished first
    [T[r["id"]][r["arm"]].append(100 * (r["cls"] == "solved")) for r in rows if r["cls"] != "late"]
    V = [{a: sum(x) / len(x) for a, x in v.items()} for v in T.values() if set(v) >= set(arms)]; tries = sum(len(x) for v in T.values() for x in v.values()); out = {}; mean = lambda x: sum(x) / len(x)
    if len(V) < 5: print("too few"); return out
    print(f"\nALL ROUNDS: {len(V)} problems, {tries} answers |", " | ".join(f"{a} {mean([v[a] for v in V]):.1f}% solved" for a in arms)); D = draws(len(V), seed=seed)
    for a in arms[1:]:
        d = [v[a] - v[arms[0]] for v in V]; s = sorted(mean([d[i] for i in x]) for x in D); lo, hi = s[int(.025 * len(s))], s[int(.975 * len(s)) - 1]; out[a] = mean(d), lo, hi
        print(f"MAIN RESULT {a} against {arms[0]}: {mean(d):+.1f} points (95% {lo:+.1f} to {hi:+.1f}) ->", "BETTER" if lo > 0 else "WORSE" if hi < 0 else "no difference shown", flush=True)
    return out


if __name__ == "__main__" and sys.argv[1] == "pool": pool([json.loads(l) for l in open(sys.argv[2], encoding="utf-8")])
elif __name__ == "__main__":
    a = sys.argv[1:]; main(a[0], int(a[1]), int(a[2]), float(a[3]), json.loads(Path(a[4]).read_text()), set(json.loads(Path(a[5]).read_text())) if len(a) > 5 else None); print("LADDER DONE")
