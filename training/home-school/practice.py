"""Practice at home: the real Muse (test copy of the engine, with the installed add-ons) thinks about training problems, several lanes at once, each lane by itself. A thought that reaches CAP is asked for its answer, as the app does.
python practice.py OUT.jsonl MINUTES [LANES] [TAKES] [CAP] [USE] [LAST]      goes on where OUT.jsonl ends. USE exam: the problems kept for exams, only the first LAST of them. HOME_ADD_ON: another add-on than the installed one. The next problem is always about as hard as Muse can solve half the time (a rating, as in chess, goes up with every right answer and down with every wrong one). HARD=3.5-4.5: only problems between these. No program that Muse writes is run: the answer is one number, compared with the key."""
import json, math, os, re, sys, threading, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE.parents[1] / "mind"), str(HERE.parents[1] / "hearing")]


class Picker:
    """Hands out the problems, all takes of one after another. Without a fixed list: the one whose difficulty is nearest to Muse's rating."""
    def __init__(s, problems, takes, rows, use, last=None):
        lo, hi = map(float, os.environ.get("HARD", "0-99").split("-")); s.P = {p["id"]: p for p in problems}; s.lock, s.rating, s.free = threading.Lock(), 4.5, [p for p in problems if p["use"] in use and lo <= p["hard"] <= hi]; s.fixed = last is not None; s.free = s.free[:last]; done = {(r["id"], r["take"]) for r in rows}; [s.note(r["id"], r["right"]) for r in rows if r["take"] >= 0]
        s.todo = [(p, k) for p in s.free if any((p["id"], j) in done for j in range(takes)) for k in range(takes) if (p["id"], k) not in done]; s.free = [p for p in s.free if not any((p["id"], j) in done for j in range(takes))]; s.takes = takes
    def note(s, id, right): h = s.P[id]["hard"]; s.rating += .5 * (right - 1 / (1 + math.exp(1.5 * (h - s.rating))))
    def next(s):
        with s.lock:
            if not s.todo:
                if not s.free: return None
                p = s.free.pop(0 if s.fixed else min(range(len(s.free)), key=lambda i: (abs(s.free[i]["hard"] - s.rating), i))); s.todo = [(p, k) for k in range(s.takes)]
            return s.todo.pop(0)


def asked(post, tail, lane, ids):
    """The answer it would give now -> (digits, chance of these words or None). One request on the thought's own lane: nothing is read twice (the first version read every thought three times, 29 December)."""
    r = post("/completion", dict(prompt=ids + tail, id_slot=lane, n_predict=16, cache_prompt=True, temperature=0, stop=["}"], n_probs=1)); a = re.sub(r"\D", "", r["content"]); s = 0.
    for x in r.get("completion_probabilities") or []:
        if "}" in x["token"]: break
        s += x["logprob"]
    return a, round(math.exp(s), 4) if a and r.get("completion_probabilities") else None


def main(out, minutes, lanes=8, takes=4, cap=3000, use="learn,held", last=None):
    lanes, takes, cap, end = int(lanes), int(takes), int(cap), time.time() + 60 * float(minutes); os.environ.setdefault("MUSE_CTX", str((lanes * (cap + 1300) + 8191) // 8192 * 8192)); import mind, common; common.E.ADD_ON = Path(os.environ.get("HOME_ADD_ON") or common.E.ADD_ON); print("add-on", common.E.ADD_ON, flush=True); mind.LANES = lanes // 2; assert lanes % 2 == 0; K, E, e = mind.engine()
    rows = [json.loads(l) for l in open(out, encoding="utf-8")] if Path(out).exists() else []; P = [json.loads(l) for l in open(HERE / "problems/chosen.jsonl", encoding="utf-8")]; todo = Picker(P, takes, rows, use.split(","), last and int(last))
    R = mind.Reader(K.post, K.words, lambda lane: E.Engine(lane=lane).slot("erase")); close = K.words("}$"); assert len(close) == 1; lock, wrote, t0, bad = threading.Lock(), [0], time.time(), []
    if not rows: open(out, "a", encoding="utf-8").write(json.dumps(dict(id="signs", take=-1, tail=R.tail, close=close, eom=R.eom, message=K.words("<|message|>"), cap=cap)) + "\n")

    def lane(i):
        try:
            while time.time() < end:
                x = todo.next()
                if not x: return
                p, k = x
                E.Engine(lane=i).slot("erase"); start, t = mind.template(K, p), time.time(); ids = K.post("/completion", dict(prompt=start, id_slot=i, n_predict=cap, cache_prompt=True, return_tokens=True, stop=[], temperature=1.0, top_p=.95, top_k=64, seed=1000 * int(p["id"].split("/")[1]) + k, logit_bias=[]))["tokens"]
                over = R.eom in ids; ids = ids[:ids.index(R.eom)] if over else ids; a, sure = asked(K.post, R.tail, i, start + ids); key = sure if a == p["answer"] else None; row = dict(id=p["id"], take=k, use=p["use"], answer=p["answer"], key=K.words(p["answer"]), start=start, thought=ids, over=over, said=a, sure=sure, chance=key, right=a == p["answer"], seconds=round(time.time() - t))
                with lock: open(out, "a", encoding="utf-8").write(json.dumps(row) + "\n"); rows.append(row); todo.note(p["id"], row["right"]); wrote[0] += len(ids); n = sum(r.get("take", -1) >= 0 for r in rows); print(f"{n:4} {p['id']:10} {len(ids):5} words {'ended' if over else 'cut  '} {'right' if row['right'] else 'wrong'} (says {a[:8] or '-'}, {100 * (sure or 0):3.0f}% sure) | {wrote[0] / (time.time() - t0):.1f} words a second together, right so far {sum(r.get('right', False) for r in rows) / n:.0%}, difficulty {p['hard']}, rating {todo.rating:.1f}", flush=True)
        except Exception as x: bad.append(x); print(f"lane {i} stopped: {type(x).__name__} {str(x)[:200]}", flush=True)
    try: X = [threading.Thread(target=lane, args=(i,)) for i in range(lanes)]; [x.start() for x in X]; [x.join() for x in X]; print(f"PRACTICE DONE: {len(rows)} thoughts, {wrote[0]} words in {(time.time() - t0) / 60:.0f} minutes", flush=True)
    finally: print("stopped", e.down(), flush=True)
    assert len(bad) < lanes, "no lane is left"


if __name__ == "__main__": main(*sys.argv[1:])
