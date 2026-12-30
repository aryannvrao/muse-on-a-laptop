"""The open book (29 December, 02:17): does Muse answer questions about a folder faster when it has read the WHOLE folder beforehand and keeps the reading state in a file?
Notes shorten a text and lose what nobody thought important; a reading state loses nothing. Muse is made for it: 39 of its 52 layers see only the last 2,048 words anyway, so a long text that is already read slows it down little.
Same 24 questions, same look-only tools, same marking as shift_bench.py; its two blind answers (a1, a2) are the comparison.
Marks, fixed before the first answer (seconds = words written / 14.2 + words read / 100 + seconds to bring the state back; "4th" counts as 4 for both sides):
  OPEN BOOK HELPS  if it needs at most half the seconds of a1 and a2 on average and gets at least 21 of 24 right (they: 21.5)
  FIVE TIMES       only if it needs at most a fifth
Added after the result (02:42): "alone" measures every third question as today, but with one lane and the same engine, because the seconds of a1 and a2 are calculated and were made with four lanes. No new mark; it only says how many times faster the clock really runs.
MUSE_CTX=98304 python bench/book_bench.py OUT_OF_SHIFT_BENCH [MINUTES [alone] | report]"""
import json, re, sys, threading, time
import shift_bench as B
E, OUT = B.E, B.OUT; E.LANES = 1; NAME = "openbook.bin"; HEAD = "Here is the whole work folder, read in advance, every file complete:\n\n"
TAIL = "\n\nQuestions about it come next. You know these files now; look something up only if you are not sure. Answer this message with OK."
clean = lambda a: re.sub(r"(ANSWER:\W*\d+)(st|nd|rd|th)\b", r"\1", a or "")


def book(): return HEAD + "\n\n".join(f"=== {p.name} ===\n{p.read_text('utf-8')}" for p in sorted(B.WORK.glob("*.py"))) + TAIL


def fresh(name):
    s = B.Session(0, name); s.agent.context = E.CTX + 24000; return s.agent      # the engine keeps the real limit; the agent must not shorten a chat that is meant to be long


def report(D):
    B.load(); K = sorted(i for i in D); sec = lambda d: d["written"] / 14.2 + d["read"] / 100 + d.get("back", 0); mean = lambda x: sum(x) / max(1, len(x)); ok = lambda i, d: B.right(i, clean(d["answer"])); old = [B.DONE[k, i] for i in K for k in ("a1", "a2")]
    a, c = mean([sec(d) for d in old]), mean([sec(D[i]) for i in K]); right = sum(ok(i, D[i]) for i in K); before = sum(ok(d["i"], d) for d in old) / 2
    print(f"{len(K)} questions\n  as today   {before} right, {a:.0f} s, {mean([d['read'] for d in old]):.0f} words read, {mean([d['written'] for d in old]):.0f} written, {mean([d['steps'] for d in old]):.1f} steps\n  open book  {right} right, {c:.0f} s, {mean([D[i]['read'] for i in K]):.0f} words read, {mean([D[i]['written'] for i in K]):.0f} written, {mean([D[i]['steps'] for i in K]):.1f} steps, state back in {mean([D[i]['back'] for i in K]):.1f} s, measured {mean([D[i]['seconds'] for i in K]):.0f} s | {a / max(c, .1):.1f} times faster")
    print("OPEN BOOK", "NOT FINISHED" if len(K) < len(B.Q) else ("HELPS, FIVE TIMES" if c <= a / 5 else "HELPS") if c <= a / 2 and right >= 21 else "DOES NOT HELP ENOUGH")
    print("wrong:", [(i, B.Q[i][1], B.value(D[i]["answer"])[:40]) for i in K if not ok(i, D[i])])


def alone(D):
    f = OUT / "alone.jsonl"; A = {d["i"]: d for d in map(json.loads, f.read_text("utf-8").splitlines())} if f.exists() else {}; assert not B.L.busy(); e = E.Engine(lane=0); print(f"started in {e.up():.0f} s", flush=True); W = range(0, len(B.Q), 3)
    try:
        for i in W:
            if i in A: continue
            t = time.time(); a = B.Session(0, f"alone{i}").agent; r = a.ask(B.Q[i][0] + B.END); A[i] = dict(i=i, answer=r["answer"], how=r["how"], written=r["written"], read=r["read"], steps=r["steps"], seconds=round(time.time() - t)); f.open("a", encoding="utf-8").write(json.dumps(A[i], ensure_ascii=False) + "\n")
            print(i, A[i]["seconds"], "s against", D[i]["seconds"], {k: A[i][k] for k in ("written", "read", "steps")}, B.right(i, clean(r["answer"])), flush=True)
    finally: print("engine stopped:", e.down(), flush=True)
    a, b = sum(A[i]["seconds"] for i in W), sum(D[i]["seconds"] for i in W); print(f"MEASURED, {len(W)} questions: as today {a / len(W):.0f} s, open book {b / len(W):.0f} s = {a / b:.1f} times faster")


def main():
    f = OUT / "book.jsonl"; D = {d["i"]: d for d in map(json.loads, f.read_text("utf-8").splitlines())} if f.exists() else {}
    if sys.argv[-1] == "report": return report(D)
    if sys.argv[-1] == "alone": return alone(D)
    b = B.L.busy(); assert not b, b; t0 = time.time(); e = E.Engine(lane=0); print(f"started in {e.up():.0f} s, lanes {E.LANES}, conversation {E.CTX}", flush=True)
    try:
        a = fresh("book"); a.intro = "[You are in the work folder.]"; first = [a.messages[0], {"role": "user", "content": f"{a.intro}\n\n{book()}"}, {"role": "assistant", "content": "OK"}]; state = OUT / "home/saved" / NAME
        if not state.exists():
            t = time.time(); r = e.chat(first[:2], a.specs, a.effort, max_tokens=200, think_max=50); print("book read", r["timings"].get("prompt_n"), "words in", round(time.time() - t), "s | said", r["message"]["content"][:60], flush=True); assert e.slot("save", NAME), "the state was not saved"; print("state", round(state.stat().st_size / 2**20), "MB", flush=True)
        for i in range(len(B.Q)):
            if i in D or time.time() - t0 > B.MIN * 60: continue
            t = time.time(); back = e.slot("restore", NAME); back_s = time.time() - t; assert back, "the state did not come back"
            a = fresh(f"book{i}"); a.intro = "[You are in the work folder.]"; a.messages = [dict(m) for m in first]; r = a.ask(B.Q[i][0] + B.END)
            D[i] = dict(i=i, answer=r["answer"], how=r["how"], written=r["written"], read=r["read"], steps=r["steps"], back=round(back_s, 1), seconds=round(time.time() - t)); f.open("a", encoding="utf-8").write(json.dumps(D[i], ensure_ascii=False) + "\n")
            print(f"[{(time.time() - t0) / 60:5.1f}] {i:2} {D[i]['seconds']:4} s", {k: D[i][k] for k in ("how", "written", "read", "steps", "back")}, B.value(r["answer"])[:50], "|", B.Q[i][1], flush=True)
    finally: print("engine stopped:", e.down(), flush=True)
    report(D); sys.exit(0 if len(D) == len(B.Q) else 3)


if __name__ == "__main__": main()
