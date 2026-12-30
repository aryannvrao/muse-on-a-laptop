"""The race of thoughts (28 December 2026, loop round 5). NOT part of the installed app.
Muse's hard failures are thoughts that never end, not wrong answers. So several thoughts run for the same step and the first that ends by itself wins; nobody has to judge.
It is one step of the conversation: tools run only after there is a winner, so nothing has to be copied. The others join only when the first thought gets long, so short work stays as fast as today.
A thought that was ended by the limit is kept in reserve. good(message) may refuse an answer (for example a program that fails the examples of the task); then the race goes on."""
import queue, threading, time
import engine as E
AFTER, LANES = 3000, 4      # words of the first thought before the others join; thoughts in all
FORCED = "I have thought long enough"


def room(used, lanes, each=17000, ctx=None):
    """How many thoughts fit into the memory of the conversation: every lane needs its own copy of the text and up to 17,000 words."""
    total = (ctx or E.CTX) + E.EXTRA; return max(1, min(lanes, total // (used + each)))


def run(first, others, messages, tools=None, effort="xhigh", after=AFTER, good=lambda m: True, on=lambda kind, text: None, stop=None, **more):
    """FIRST and OTHERS: engines (one per lane). Returns what Engine.chat returns, with "race" = who won and what it cost."""
    n = 1 + len(others); stops, ends, words, t0 = [threading.Event() for _ in range(n)], queue.Queue(), [0] * n, time.time(); started = [False] * n; lock = threading.Lock()

    def lane(i, eng):
        def heard(kind, text):
            words[i] += kind in ("think", "text")      # the engine sends one word at a time
            if i == 0: on(kind, text)
            if i == 0 and words[0] >= after: join()
        try: r = eng.chat(messages, tools, effort, on=heard, stop=stops[i], **more)
        except E.EngineError as e: r = dict(error=e)
        ends.put((i, r))

    def join():
        with lock:
            for i in range(1, n):
                if not started[i] and not stops[i].is_set(): started[i] = True; threading.Thread(target=lane, args=(i, others[i - 1]), daemon=True).start()

    def result(i, r, how):
        for s in stops: s.set()
        if i: on("note", f"thought {i + 1} was first")
        return r | dict(race=dict(winner=i, how=how, lanes=sum(started), words=list(words), seconds=round(time.time() - t0, 1)))
    started[0] = True; threading.Thread(target=lane, args=(0, first), daemon=True).start(); reserve, refused, lost, back = [], [], [], 0
    while back < sum(started):
        try: i, r = ends.get(timeout=.1)
        except queue.Empty:
            if stop is not None and stop.is_set(): [s.set() for s in stops]
            continue
        back += 1
        if "error" in r: lost.append(r["error"]); (i == 0) and join(); continue
        if r["finish"] == "stopped": return result(i, r, "stopped")
        forced = r["finish"] == "length" or FORCED in (r["message"].get("reasoning_content") or "")[-200:]
        if not good(r["message"]): refused.append((i, r)); (i == 0) and join()
        elif forced: reserve.append((i, r))
        else: return result(i, r, "finished")
    if reserve: return result(*reserve[0], "at the limit")
    if refused: return result(*refused[0], "refused by the check")
    raise lost[0]
