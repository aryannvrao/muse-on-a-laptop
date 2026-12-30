"""Does a thought know the right answer sooner when it hears the far notes of the other thoughts on the same problem? No program is run, no judge: the right numbers are known.

Two problems at once, four thoughts each (lanes 0-3 and 4-7), all deaf, as today. Every STEP words all stop. Four more lanes (8-11) take over a thought by reference and are read once in three ways, with the same words in front:
  deaf    only its own thought          same    also the far notes of the three others on the SAME problem          alien   also those of three thoughts on the OTHER problem (does listening alone disturb?)
Measured: the chance of the right number behind "I have thought long enough ... The final answer is \\boxed{", and whether it would be the first choice word for word. The thoughts themselves are never changed.

python knows.py OUT.jsonl MINUTES [FIRST_PAIR]      goes on where OUT.jsonl ends"""
import http.client, json, random, re, sys, threading, time
from pathlib import Path
import common as C
from common import E, P
import lanes as L
import os
STEP, STEPS, GROUP = int(os.environ.get("STEP") or 1500), int(os.environ.get("STEPS") or 4), 4
LINE = "Think efficiently: use only the reasoning needed to decide the next step."
STOP_NOW = " I have thought long enough; now the next step."
HEAR = P / "hear.txt"


def post(path, body, seconds=1500):
    c = http.client.HTTPConnection("127.0.0.1", E.PORT, timeout=seconds); c.request("POST", path, json.dumps(body), {"Content-Type": "application/json"}); r = c.getresponse(); d = r.read().decode("utf-8", "replace"); c.close()
    assert r.status == 200, (path, r.status, d[:300]); return json.loads(d)


def words(t): return post("/tokenize", dict(content=t, add_special=False, parse_special=True))["tokens"]


def problems():
    """Only whole numbers of at least two digits: one way to write them, hard to guess."""
    import pyarrow.parquet as q
    out = []
    for name in ("hmmt_feb_2026", "apex-shortlist", "hmmt_nov_2025"):
        for r in q.read_table(P / f"maths/{name}.parquet").to_pylist():
            if re.fullmatch(r"[1-9]\d{1,9}", str(r["answer"]).strip()): out.append(dict(id=f"{name}/{r['problem_idx']}", text=r["problem"], answer=str(r["answer"]).strip()))
    random.Random(10).shuffle(out); return out


def together(f, items):
    out = [None] * len(items); bad = []

    def one(i, x):
        try: out[i] = f(*x)
        except Exception as e: bad.append(e)
    T = [threading.Thread(target=one, args=(i, x)) for i, x in enumerate(items)]; [t.start() for t in T]; [t.join() for t in T]
    if bad: raise bad[0]
    return out


def ears(m): HEAR.write_text(" ".join(str(m.get(i, 0)) for i in range(32)))


def others(lane, group): return sum(1 << (group * GROUP + k) for k in range(GROUP) if group * GROUP + k != lane)


def guard():
    """Gives the laptop back at once when a game starts, the battery runs low or normal memory gets short."""
    low = 0
    while True:
        time.sleep(15); free = E.memory_free() or 9; low = low + 1 if free < 1.0 else 0
        why = "a game" if {"cod.exe", "sp26-cod.exe"} & set(L.busy()) else "the battery" if L.battery() <= 45 else f"only {free:.1f} GB of memory free" if low >= 3 else ""
        if why: print(why, "-> stopped", E.Engine().down(), flush=True); os._exit(3)


def main(out, minutes, first=0):
    threading.Thread(target=guard, daemon=True).start()
    out, end = Path(out), time.time() + float(minutes) * 60; done = {json.loads(l)["pair"] for l in open(out, encoding="utf-8")} if out.exists() else set(); todo = problems(); print(len(todo), "problems", flush=True)
    os.environ["MUSE_HEAR"] = str(HEAR); ears({}); E.LANES = 12; assert not L.busy(), L.busy(); assert L.battery() > 45; e = E.Engine(); print(f"started in {e.up():.0f} s, lanes {E.LANES}, conversation {E.CTX}", flush=True); assert E.LANES == 12
    try:
        EOM = words("<|eom|>")[0]; turn = words(STOP_NOW + "<|eom|><|start|>assistant to=user<|message|>"); lead = words("The final answer is $\\boxed{"); assert EOM in turn
        for pair in range(int(first), len(todo) // 2):
            if pair in done: continue
            if time.time() > end: print("time is up", flush=True); break
            assert not {"cod.exe", "sp26-cod.exe"} & set(L.busy()), "a game was started"; assert L.battery() > 45, "battery"
            two, t0 = todo[2 * pair:2 * pair + 2], time.time()
            for i in range(12): assert E.Engine(lane=i).slot("erase")
            asks = [post("/apply-template", dict(messages=[dict(role="user", content=p["text"] + "\n\n" + LINE + "\nGive the final answer as a whole number in \\boxed{}.")], chat_template_kwargs=dict(reasoning_effort="xhigh")))["prompt"] for p in two]
            ids = [words(asks[i // GROUP]) for i in range(2 * GROUP)]; start = [len(x) for x in ids]; over = [False] * len(ids); reps = []
            for i in (0, GROUP): post("/completion", dict(prompt=ids[i], id_slot=i, n_predict=0, cache_prompt=True))      # read once, the others take it over
            for step in range(STEPS):
                def write(i):
                    r = post("/completion", dict(prompt=ids[i], id_slot=i, n_predict=STEP, cache_prompt=True, return_tokens=True, stop=[], temperature=1.0, top_p=.95, top_k=64, seed=1000 * pair + 10 * step + i, logit_bias=[])); return r["tokens"], r["timings"]["predicted_n"]
                go = [i for i in range(len(ids)) if not over[i]]
                if not go: break
                t = time.time(); new = together(write, [(i,) for i in go]); n = sum(x[1] for x in new); speed = n / (time.time() - t)
                for i, (tok, _) in zip(go, new):
                    if EOM in tok: over[i] = True; tok = tok[:tok.index(EOM)]
                    ids[i] = ids[i] + tok
                rows = []
                for block in range(0, 2 * GROUP, GROUP):
                    part = [i for i in range(block, block + GROUP)]
                    for way in ("deaf", "same", "alien"):
                        g = block // GROUP; ears({8 + k: 0 if way == "deaf" else others(i, g if way == "same" else 1 - g) for k, i in enumerate(part)})

                        def ask(k, i):
                            right = words(two[g]["answer"] + "}$"); s = 8 + k; post("/completion", dict(prompt=ids[i], id_slot=s, n_predict=0, cache_prompt=True))
                            r = post("/completion", dict(prompt=ids[i] + turn + lead + right, id_slot=s, n_predict=0, cache_prompt=True, score_from=len(ids[i]) + len(turn) + len(lead), n_probs=3)); sc = r["prompt_scores"]
                            return dict(lane=i, way=way, words=len(ids[i]) - start[i], over=over[i], log=round(sum(x[1] for x in sc), 4), first=all(x[2][0][0] == x[0] for x in sc), top=[x[2][0] for x in sc][:3])
                        rows += together(ask, list(enumerate(part)))
                        ears({}); [E.Engine(lane=8 + k).slot("erase") for k in range(GROUP)]
                reps.append(rows); m = lambda w: sum(2.718281828 ** r["log"] for r in rows if r["way"] == w) / 8
                print(f"  pair {pair} step {step + 1}: {speed:.1f} words/s, over {sum(over)}, chance of the right number: deaf {m('deaf'):.3f} same {m('same'):.3f} alien {m('alien'):.3f}", flush=True)
            texts = [post("/detokenize", dict(tokens=x[s:]))["content"] for x, s in zip(ids, start)]
            with open(out, "a", encoding="utf-8") as f: f.write(json.dumps(dict(pair=pair, ids=[p["id"] for p in two], answers=[p["answer"] for p in two], steps=reps, texts=texts, over=over, minutes=round((time.time() - t0) / 60, 1))) + "\n")
            print(f"pair {pair}: {(time.time() - t0) / 60:.1f} min", flush=True)
    finally: print("stopped", e.down(), flush=True)


if __name__ == "__main__": main(*sys.argv[1:4])
