"""The mind reader of the app copy (muse-harness-next/peek.py) with the real Muse and the test engine v26. About 8 minutes; only when nobody uses the laptop (start it through loop/night.py).
python peek_try.py OUT.json
Marks, fixed on 29 December 14:53, before the first run:
  CHEAP    a look costs the running thought at most 3 seconds and reads at most 200 words
  SAME     the same look with everything read from scratch gives the same line, and the dial differs by at most 5 points
  UNTOUCHED no word of the thought is lost or changed by the looks (what arrived equals what the engine keeps)
  ANSWER NOW  after the button the thought ends within 40 words and an answer comes"""
import json, os, sys, threading, time
from pathlib import Path
P = Path("SCRATCH"); R = Path(__file__).resolve().parents[3]
os.environ.update(MUSE_EXE=str(P / "e26/engine/llama-server.exe"), MUSE_HOME=str(P / "e26/home"), MUSE_PORT="8099", MUSE_ADD_ON=str(Path.home() / ".muse-harness/add-on.gguf"), MUSE_LANES="2", MUSE_CTX="32768", MUSE_SHARE_BUSY="80")
sys.path[:0] = [str(R / "muse-harness-next"), str(R / "muse-harness-next/bench")]
import engine as E, lanes as L, peek as K
ASK = "Find the number of integers n with 1 <= n <= 1000 such that the number of divisors of n is a multiple of 3. Check your count in a second way before you answer."      # own question, not from any exam
SYS = "You are Muse.\n\nThink efficiently: use only the reasoning needed to decide the next step."


def guard():
    low = 0
    while True:
        time.sleep(10); free = E.memory_free() or 9; low = low + 1 if free < 1.0 else 0; why = "a game" if {"cod.exe", "sp26-cod.exe"} & set(L.busy()) else "the battery" if L.battery() <= 45 else f"only {free:.1f} GB of memory free" if low >= 3 else ""
        if why: print(why, "-> stopped", E.Engine().down(), flush=True); os._exit(3)


def turn(e, first, every, most, end_at=0):
    """One answer of Muse with looks beside it."""
    M = [dict(role="system", content=SYS), dict(role="user", content=ASK)]; words, looks, ended = [], [], []

    def on(kind, d):
        if kind == "peek": looks.append({**d, "at": time.time()}); print(f"   after {d['n']:5} words: {d['line'][:150]!r} sure {d['sure']} same {d['same']} read {d['read']} words, {d['ms']} ms", flush=True)
        else:
            words.append((time.time(), kind, d))
            if end_at and kind == "think" and len(words) == end_at: ended.append((len(words), e.end_thought()))
    p = K.Peek(e, 1, M, [], "xhigh", on, first=first, every=every); began = []; run = p.run; p.run = lambda *a: (began.append(time.time()), run(*a))
    try: r = e.chat(M, None, "xhigh", max_tokens=most + 1500, think_max=most, on=p.heard)
    finally: p.close()
    return p, r, words, [dict(l, began=b) for l, b in zip(looks, began)], ended


def cost(words, looks):
    """Seconds that a look takes from the running thought: its time minus the time the same words take between the looks."""
    T = [t for t, k, _ in words if k == "think"]; busy = [(l["began"], l["at"]) for l in looks]; quiet = sum(b - a for a, b in zip(T, T[1:]) if not any(x <= b and a <= y for x, y in busy)), sum(1 for a, b in zip(T, T[1:]) if not any(x <= b and a <= y for x, y in busy)); each = quiet[0] / max(1, quiet[1])
    return 1 / each, [round(y - x - each * sum(x < t <= y for t in T), 2) for x, y in busy]


def main(out):
    assert not L.busy(), L.busy(); assert L.battery() > 45; threading.Thread(target=guard, daemon=True).start(); e = E.Engine(); print(f"started in {e.up():.0f} s, lanes {E.LANES}, conversation {E.CTX}, normal memory free {E.memory_free():.1f} GB", flush=True)
    try:
        assert E.LANES == 2; p, r, words, looks, _ = turn(e, 400, 400, 3000); speed, lost = cost(words, looks); thought = r["message"].get("reasoning_content", ""); print(f"{len(p.parts)} words of thinking, {speed:.1f} words a second between the looks; a look cost {lost} seconds; answer: {r['message']['content'][-200:]!r}", flush=True)
        side, again = E.Engine(lane=1), []
        for l in looks[:: max(1, len(looks) // 3)][:4]:      # the same looks once more, everything read anew
            side.slot("erase"); E.Engine(lane=0).slot("erase"); q = K.Peek(e, 1, p.body["messages"], [], "xhigh", lambda k, d: again.append(d)); q.parts = p.parts[:l["n"]]; q.busy = True; q.run("".join(q.parts), l["n"])
            print(f"   from scratch, {l['n']} words: {again[-1]['line'][:150]!r} sure {again[-1]['sure']} read {again[-1]['read']} words", flush=True)
        same = [(l["line"] == a["line"], abs((l["sure"] or 0) - (a["sure"] or 0))) for l in looks for a in again if a["n"] == l["n"]]
        _, r2, w2, _, ended = turn(e, 10**9, 10**9, 3000, end_at=500); after = sum(k == "think" for _, k, _ in w2) - 500; text = r2["message"]["content"]
        res = dict(looks=[{k: v for k, v in l.items() if k not in ("at", "began")} for l in looks], lost=lost, speed=speed, again=again, same=same, ended=ended, after=after, answer=text, thought=thought, text=r["message"]["content"], timings=[r["timings"], r2["timings"]]); Path(out).write_text(json.dumps(res), "utf-8")
        mark = lambda ok: "YES" if ok else "NO"; late = looks[1:] or looks
        print(f"CHEAP: {mark(max(lost) <= 3 and max(l['read'] for l in late) <= 200)} (seconds {lost}, words read {[l['read'] for l in looks]})\nSAME: {mark(all(a and d <= .05 for a, d in same))} {same}\nUNTOUCHED: {mark(''.join(p.parts).strip() == thought.strip())}\nANSWER NOW: {mark(ended and ended[0][1] and after <= 40 and len(text) > 5)} (ended {ended}, {after} more words of thinking, answer {text[:200]!r})", flush=True)
    finally: print("stopped", e.down(), flush=True)


if __name__ == "__main__": main(sys.argv[1])
