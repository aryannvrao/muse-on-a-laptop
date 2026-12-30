"""Relay: an attempt that ran out of words is not thrown away. Muse writes short notes about it (what is proven, what failed and why, the best plan), and a fresh attempt starts from the notes. Our own test, 28 December.
python relay.py FOLDER PORT PRACTICE.jsonl OUT.jsonl MINUTES        practice problems only, never the exam; follows the practice while it is still running
Two arms per problem, equal words: relay = notes + 14,000 words; again = a fresh try with 14,000 words plus as many as the notes took.
Reading, fixed at 06:14 before any answer (the practice covers fewer problems than planned, so several unfinished tries of one problem may enter): needs 30 pairs from 12 problems. ALIVE if relay solves more in at least 90% of 4,000 draws over the PROBLEMS; DEAD if in 50% or fewer; otherwise OPEN (repeat with new problems)."""
import concurrent.futures as cf, json, random, sys, threading, time, urllib.request
from pathlib import Path
import ladder, native
from answers import code_block
from room import busy
LEG, NOTES = 14000, 2500
ASK = "\n\n---\nBelow are the raw thoughts of an unfinished attempt at this task. It ran out of room before it could answer.\n\n<attempt>\n{}\n</attempt>\n\nDo not solve the task now. Write a handover of at most 500 words for somebody who starts fresh and will not see the attempt:\n1. Facts about the task that the attempt really showed, each with its reason in one line.\n2. Ideas that failed, and why.\n3. The most promising plan, step by step, with formulas and the running time.\n4. What is still open.\nSay so where the attempt was only guessing."
GIVE = "\n\n---\nAn earlier attempt at this task ran out of room. Its handover is below. It may contain mistakes: check what you use, do not repeat what failed, and finish the program.\n\n<handover>\n{}\n</handover>"


def talk(port, text, most, effort, seconds):
    b = dict(model="muse", messages=[dict(role="user", content=text)], max_tokens=int(most), chat_template_kwargs=dict(reasoning_effort=effort)); t0 = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=max(30, seconds)))
    c = r["choices"][0]; m = c["message"]; return dict(text=m.get("content") or "", thinking=m.get("reasoning") or m.get("reasoning_content") or "", end=c["finish_reason"], tokens=r["usage"]["completion_tokens"], seconds=round(time.time() - t0, 1))


def lines(f):
    out = []
    for l in open(f, encoding="utf-8") if Path(f).exists() else []:
        try: out.append(json.loads(l))
        except ValueError: pass            # the last line may be half written
    return out


def verdict(rows, draws=4000):
    T = {}; [T.setdefault((r["id"], r.get("take", 0)), {}).__setitem__(r["arm"], r) for r in rows if r["cls"] != "late"]; F = [v for v in T.values() if len(v) == 2]; ok = lambda r: r["cls"] == "solved"; a, b = (sum(ok(v[k]) for v in F) for k in ("relay", "again"))
    B = {}; [B.setdefault(v["relay"]["id"], []).append(ok(v["relay"]) - ok(v["again"])) for v in F]; D = [sum(x) for x in B.values()]; g = random.Random(1); sure = sum((s := sum(g.choices(D, k=len(D)))) > 0 or s == 0 and g.random() < .5 for _ in range(draws)) / draws if D else 0; say = "TOO FEW" if len(F) < 30 or len(D) < 12 else "ALIVE" if sure >= .9 else "DEAD" if sure <= .5 else "OPEN"
    print(f"RELAY: {len(F)} unfinished tries of {len(D)} problems | relay solves {a}, a fresh try {b} | better in {sure:.0%} of the draws | cut off {sum(v['relay']['end'] != 'stop' for v in F)} and {sum(v['again']['end'] != 'stop' for v in F)} | words {sum(v['relay']['tokens'] for v in F)} and {sum(v['again']['tokens'] for v in F)} | {say}", flush=True); return say, len(F), a, b


def main(folder, port, book, out, minutes, talk=talk, judge=native.judge, load=busy, free=76, wait=10, last=1500):
    folder, end, seen, rows, lock = Path(folder), time.time() + float(minutes) * 60, set(), [], threading.Lock(); P = {t["id"]: t for t in json.loads((folder / "tasks.json").read_text("utf-8"))}; left = lambda: end - time.time()

    def finish(t, arm, r, words, take, notes=""):
        c, why = ("open", "cut off") if r["end"] != "stop" else judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code_block(r["text"]))[:2]
        x = dict(id=t["id"], take=take, rating=t["rating"], arm=arm, cls=c, why=why, notes=notes) | r | dict(tokens=words)
        with lock: rows.append(x); open(out, "a", encoding="utf-8").write(json.dumps(x) + "\n"); print(arm, c, f"{t['rating']:.0f}", t["id"], words, f"{left() / 60:.0f} minutes left", flush=True)

    def one(row):
        t = P[row["id"]]; q = ladder.question(t)
        try:
            n = talk(port, q + ASK.format(row["thinking"][-60000:]), NOTES, "low", left()); notes = n["text"].strip()[:6000]
            with cf.ThreadPoolExecutor(2) as two:
                a = two.submit(talk, port, q + GIVE.format(notes or "(no notes)"), LEG, ladder.EFFORT, left()); b = two.submit(talk, port, q, LEG + n["tokens"], ladder.EFFORT, left()); a, b = a.result(), b.result()
            finish(t, "relay", a, a["tokens"] + n["tokens"], row.get("take", 0), notes); finish(t, "again", b, b["tokens"], row.get("take", 0))
        except Exception as e: print("no pair:", t["id"], type(e).__name__, str(e)[:90], flush=True)
    with cf.ThreadPoolExecutor(40) as pool:
        while left() > last:
            for r in sorted(lines(book), key=lambda r: r.get("take", 0)):      # first one try of every problem
                if r["end"] == "stop" or not r.get("thinking") or (r["id"], r.get("take", 0)) in seen or load(port) >= free: continue
                seen.add((r["id"], r.get("take", 0))); pool.submit(one, r); time.sleep(wait / 10)
            time.sleep(wait)
        print(len(seen), "unfinished tries started, no new ones from here", flush=True)
    return verdict(rows)


if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]), *sys.argv[3:6]); print("RELAY DONE")
