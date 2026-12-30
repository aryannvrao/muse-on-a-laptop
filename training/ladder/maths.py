"""The mind reader with the real Muse on a rented card (test 50): competition problems with whole-number answers, four thoughts each, written the app's way (add-ons, level xhigh, the sentence, 12,000 words). Every STEP words a side request puts "The final answer is" behind a copy of the thought: which number would it say now, and how sure? The thought never sees the question.
Runs BESIDE the practice and only takes lanes that stand empty.
python maths.py PORT MINUTES OUT.jsonl PROBLEMS.json [LANES]      PROBLEMS: [{"id", "text", "answer"}, ...], always in this order
One line per problem, in the format of mind.py: STEP=500 python mind.py judge OUT.jsonl"""
import collections, json, math, os, re, sys, threading, time, urllib.request
from pathlib import Path
import limit
STEP, CAP, MANY = int(os.environ.get("STEP") or 500), int(os.environ.get("CAP") or 12000), 4
ASK, TAIL = "\n\nGive the final answer as a whole number in \\boxed{}.", "The final answer is $\\boxed{"
digits = lambda a: re.sub(r"\D", "", str(a or ""))


def signs(port):
    """End of a thought, end of an answer, and what the app writes to end a thought. SIGNS: other words for a trial with a small model."""
    s = json.loads(os.environ.get("SIGNS") or "null")
    if s: limit.EOT[:], limit.EOM[:], limit.TURN[:] = (limit.words(port, s[k]) for k in ("eot", "eom", "turn"))
    else: limit.setup(port)
    return limit.EOM[0], limit.EOT[0], limit.TURN + limit.words(port, TAIL)


def number(tokens, chances):
    """What stands in the box before it closes -> (digits, chance of these words)"""
    text, s, deep = "", 0., 0
    for t, p in zip(tokens, chances):
        for c in t:
            deep += (c == "{") - (c == "}")
            if deep < 0: break
            text += c
        if deep < 0:
            if re.search(r"\d", t.split("}")[0]): s += p
            break
        s += p
    a = digits(text); return a, round(math.exp(s), 4) if a else 0.


def load(port):
    """Requests the server has in hand now."""
    t = urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=30).read().decode(); v = re.findall(r"^vllm:num_requests_(?:running|waiting)\{[^}]*\} (\S+)", t, re.M); assert v, "the server does not say how busy it is"; return sum(map(float, v))


def main(port, minutes, out, problems, lanes=64):
    port, lanes, end = int(port), int(lanes), time.time() + 60 * float(minutes); left = lambda: end - time.time(); eom, eot, tail = signs(port); who = dict(model="muse", level="high", line="") | json.loads(os.environ.get("MUSE_WHO") or "{}"); P = json.loads(Path(problems).read_text("utf-8")); lock, rows, late, lost, pace, seen = threading.Lock(), [], [], [], collections.deque(maxlen=60), collections.Counter(); print(f"MATHS: {len(P)} problems, {MANY} thoughts of up to {CAP} words, a reading every {STEP}, {left() / 60:.0f} minutes", flush=True)

    def post(seconds=None, **b):
        r = limit.post(port, "/v1/completions", dict(model=who["model"]) | b, max(30, seconds or left())); u = r.get("usage") or {}; k = (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        with lock: seen["read"] += u.get("prompt_tokens", 0); seen["cached"] += k; seen["written"] += u.get("completion_tokens", 0)
        return r["choices"][0]

    def reading(ids): L = post(prompt=ids + tail, max_tokens=12, temperature=0, logprobs=1, stop=["}$"])["logprobs"]; return [*number(L["tokens"], L["token_logprobs"]), None]

    def thought(j, i, start, T):
        got, look, over, k = [], [], False, 0
        try:
            while not over and len(got) < CAP:
                if left() < 25: raise TimeoutError("time is up")
                t = time.time(); c = post(prompt=start + got, max_tokens=min(STEP, CAP - len(got)), temperature=1.0, top_p=.95, top_k=64, seed=100000 * j + 1000 * i + k, stop_token_ids=[eot], skip_special_tokens=False, spaces_between_special_tokens=False, return_token_ids=True); ids = c["token_ids"]; pace.append(len(ids) / max(.01, time.time() - t)); k += 1
                over = eom in ids or eot in ids or c["finish_reason"] == "stop"; got += ids[:min([ids.index(e) for e in (eom, eot) if e in ids] or [len(ids)])]; look.append([len(got), *reading(start + got)])
            T[i] = dict(n=len(got), over=over, look=look), got
        except Exception as e: print(f"   thought {i + 1} of problem {j + 1} was lost: {type(e).__name__} {str(e)[:120]}", flush=True)

    def gone(j, p):      # out of time = maybe because it was hard, so nothing that started later counts either; any other failure says nothing about the problem
        with lock:
            slow = left() < 40; (late if slow else lost).append(j)
            if slow: open(out, "a", encoding="utf-8").write(json.dumps(dict(id=p["id"], order=j, late=True)) + "\n")

    def problem(j, p):
        t0 = time.time(); q = [dict(role="system", content=who["line"])] * bool(who["line"]) + [dict(role="user", content=p["text"] + ASK)]; T = [None] * MANY
        try: start = limit.post(port, "/tokenize", dict(model="muse", messages=q, add_generation_prompt=True, chat_template_kwargs=dict(reasoning_effort=who["level"])))["tokens"]
        except Exception as e: print("   no beginning:", type(e).__name__, str(e)[:120], flush=True); return gone(j, p)
        X = [threading.Thread(target=thought, args=(j, i, start, T)) for i in range(MANY)]; [x.start() for x in X]; [x.join() for x in X]
        if not all(T): return gone(j, p)
        texts = [limit.post(port, "/detokenize", dict(model="muse", tokens=g))["prompt"] for _, g in T]; row = dict(id=p["id"], order=j, answer=p["answer"], thoughts=[t for t, _ in T], minutes=round((time.time() - t0) / 60, 1), texts=texts)
        with lock: rows.append(row); open(out, "a", encoding="utf-8").write(json.dumps(row) + "\n"); r = [t["look"][-1][1] == p["answer"] for t, _ in T]; print(f"{len(rows):3} {p['id']:22} right {sum(r)} of {MANY} | words " + " ".join(f"{t['n']}{'' if t['over'] else '+'}{'*' if x else ''}" for (t, _), x in zip(T, r)) + f" | {left() / 60:.0f} minutes left, {sum(pace) / max(1, len(pace)):.0f} words a second in a lane, {100 * seen['cached'] / max(1, seen['read']):.0f}% of the reading was in memory", flush=True)
    X = []
    for j, p in enumerate(P):
        while True:
            each = sum(pace) / len(pace) if len(pace) > 8 else 13.
            if left() < 1.15 * CAP / max(each, 2): break
            try: free = load(port) <= lanes - MANY
            except OSError: free = False
            if free: break
            time.sleep(2)
        if left() < 1.15 * CAP / max(each, 2): print(f"no new problem after {j}: {left() / 60:.0f} minutes left at {each:.0f} words a second in a lane", flush=True); break
        x = threading.Thread(target=problem, args=(j, p)); x.start(); X.append(x); time.sleep(3)
        if len(X) == 6 and seen["read"] and seen["cached"] < .5 * seen["read"]: print("WARNING: the server reads the thoughts again and again", dict(seen), flush=True)
    [x.join() for x in X]; print(f"MATHS DONE: {len(rows)} of {len(X)} started problems complete, late {sorted(late)}, lost {sorted(lost)} | {dict(seen)}", flush=True); return rows


if __name__ == "__main__": main(*sys.argv[1:])
