"""The key points, it never writes (28 December 2026, loop round 2). Lessons out of failed thoughts with the official explanation of the problem (open-r1/codeforces, column editorial, CC-BY 4.0).
The explanation only MARKS places and branches of Muse's own thought. No word written with it ever becomes a lesson, so there is nothing to learn by heart (that is what goes wrong with lessons made from given solutions: 2610.18613).
1. MAP    after every eighth of a thought Muse reads the explanation and the notes so far: is the key idea already there? One word, its probability counts.
2. HOLD   it is there: the answer is demanded at that place, without the explanation, and tested. Right -> Muse should have let go here.
3. TURN   it is not there: from the middle of the thought Muse goes on BRANCHES times for LONG words, without the explanation. The explanation marks every branch. The best two and the worst two are written to the end and tested.
MARKS, fixed on 28 December before any run. Unit: the thought, 4,000 draws.
   MAP is honest if answers demanded where the idea is said to be there are right at least 15 points more often than answers demanded where it is said to be missing.
   HOLD is alive if at least 25% of the unfinished thoughts with the idea give a right answer there.
   TURN is alive if the best branches are solved at least 10 points more often than the worst ones, and more often in at least 90% of the draws. Only then lessons are made of branches.
python key.py fetch FOLDER                                   explanations for the problems in FOLDER/tasks.json -> FOLDER/key.json
python key.py run FOLDER PORT MINUTES TRIES.jsonl OUT.jsonl [AT_ONCE]      same server and MUSE_WHO as the practice. Only on Kaggle and Colab, only older contests."""
import collections, concurrent.futures as cf, json, math, os, random, re, sys, tempfile, threading, time
from pathlib import Path
import ladder, limit, native
from answers import code_block
PLACES, BRANCHES, LONG, CAP, REST, MOST, TAKES = 8, 16, 600, 12000, 5000, 3000, 2      # LONG was 250 until round 4: on problems solved in 5 of 100 tries so short a branch can hardly show +10 points


def clean(text):
    """The explanation without formula signs and without programs; None if nothing useful is left."""
    t = re.sub(r"```.*?```", " ", text or "", flags=re.S); t = re.split(r"#include|int main\s*\(|import java", t)[0].replace("$$$", ""); t = re.sub(r"[ \t]+", " ", re.sub(r"\\(mathrm|mathit|text|mathbf)\{([^}]*)\}", r"\2", t)).strip(); return t[:3000] if len(t) >= 200 else None


def fetch(folder):
    import pyarrow.parquet as pq, tasks, practise
    want = {t["id"] for t in json.loads((Path(folder) / "tasks.json").read_text("utf-8"))}; tmp = Path(tempfile.mkdtemp()); out = {}

    def shard(i):
        f = Path(tasks.get(f"data/train-{i:05d}-of-{practise.SHARDS:05d}.parquet", tmp / f"{i}.parquet")); r = pq.read_table(f, columns=["id", "editorial"]).to_pylist(); f.unlink(); return r
    with cf.ThreadPoolExecutor(4) as pool: [out.__setitem__(r["id"], c) for part in pool.map(shard, range(practise.SHARDS)) for r in part if r["id"] in want and (c := clean(r["editorial"]))]
    (Path(folder) / "key.json").write_text(json.dumps(out), "utf-8"); print(f"KEY: {len(out)} of {len(want)} problems have an explanation", flush=True); return out


def yes(top):
    """{word: log probability} of the first word -> how likely "yes" is against "no"; None if neither is there."""
    s = dict(yes=0., no=0.)
    for w, p in top.items():
        k = re.sub(r"[^a-z]", "", w.lower())
        if k in s: s[k] += math.exp(p)
    return s["yes"] / sum(s.values()) if sum(s.values()) > 1e-6 else None


NOTES = "Below are a contest problem, its official explanation, and the notes of somebody who has not seen the explanation.\n\nPROBLEM\n{q}\n\nEXPLANATION\n{e}\n\nNOTES\n"
THERE = "\n\nEND OF THE NOTES\n\nDo these notes already contain the key idea of the explanation, or another idea that solves the problem within its limits? Answer with one word: yes or no."
TOWARD = "\n\n--- LAST PART ---\n{b}\n\nEND OF THE NOTES\n\nDoes the last part of the notes move toward the key idea of the explanation? Answer with one word: yes or no."


def marks(order, seed=1):
    """Values per thought -> (mean, low, high, share of the draws above 0)."""
    n = len(order)
    if n < 5: return None
    s = sorted(sum(order[i] for i in d) / n for d in ladder.draws(n, 4000, seed)); return sum(order) / n, s[100], s[3899], sum(x > 1e-9 for x in s) / len(s)


def report(S):
    out, by = {}, collections.defaultdict(list); [by[s["what"]].append(s) for s in S]; M = by["map"]; opened = [m for m in M if m["first"] == "open"]
    if M: print(f"MAP: {len(M)} thoughts | unfinished ones: idea there {sum(m['at'] is not None for m in opened)}, missing {sum(m['at'] is None for m in opened)} | right ones: idea there {sum(m['at'] is not None for m in M if m['first'] == 'solved')} of {sum(m['first'] == 'solved' for m in M)}")
    H = collections.defaultdict(list); [H[s["n"], s["there"], s["first"]].append(s["ok"]) for s in by["demand"]]; rate = lambda there: [sum(v) / len(v) for (n, t, f), v in H.items() if t == there and f == "open"]; a, b = rate(True), rate(False)
    if a and b: gap = 100 * (sum(a) / len(a) - sum(b) / len(b)); out["map"] = gap >= 15; print(f"   answers demanded where the idea is there: right {sum(a) / len(a):.0%} of {len(a)}, where it is missing {sum(b) / len(b):.0%} of {len(b)} -> {'THE MAP IS HONEST' if out['map'] else 'THE MAP SAYS NOTHING'}")
    if a: hold = sum(x > 0 for x in a) / len(a); out["hold"] = hold >= .25; print(f"HOLD: {hold:.0%} of {len(a)} unfinished thoughts with the idea give a right answer there -> {'ALIVE' if out['hold'] else 'DEAD'}")
    E = collections.defaultdict(lambda: dict(best=[], worst=[])); [E[s["n"]][s["side"]].append(s["ok"]) for s in by["end"]]; F = [v for v in E.values() if v["best"] and v["worst"]]; r = marks([100 * (sum(v["best"]) / len(v["best"]) - sum(v["worst"]) / len(v["worst"])) for v in F])
    if r: share = lambda k: sum(sum(v[k]) for v in F) / sum(len(v[k]) for v in F); out["turn"] = r[0] >= 10 and r[3] >= .9; print(f"TURN: {len(F)} thoughts | best branches solved {share('best'):.0%}, worst {share('worst'):.0%} | {r[0]:+.1f} points (95% {r[1]:+.1f} to {r[2]:+.1f}), more in {r[3]:.0%} of the draws -> {'ALIVE' if out['turn'] else 'DEAD'}")
    else: print("TURN: too few thoughts:", len(F))
    sys.stdout.flush(); return out


def run(folder, port, minutes, tries, out, at_once=64, judge=native.judge, prove=native.prove, seed=1):
    prove(); limit.setup(port); folder, end, lock, S = Path(folder), time.time() + float(minutes) * 60, threading.Lock(), []; left = lambda: end - time.time(); who = dict(model="muse", level=ladder.EFFORT, line="") | json.loads(os.environ.get("MUSE_WHO") or "{}")
    T = {t["id"]: t for t in json.loads((folder / "tasks.json").read_text("utf-8"))}; K = json.loads((folder / "key.json").read_text("utf-8")); rows = [json.loads(l) for l in open(tries, encoding="utf-8")]; check = cf.ThreadPoolExecutor(max(2, (os.cpu_count() or 4) // 2)); starts = {}
    C = [(n, r) for n, r in enumerate(rows) if r["id"] in K and r["id"] in T and r["cls"] in ("open", "solved") and len(r.get("thinking") or "") > 6000]; random.Random(seed).shuffle(C); luck = {r["id"] for r in rows if r["cls"] == "solved"}; C.sort(key=lambda x: (x[1]["cls"] != "open", x[1]["id"] not in luck)); print(f"{len(C)} thoughts with an explanation, {sum(r['cls'] == 'open' for _, r in C)} of them unfinished, {left() / 60:.0f} minutes", flush=True)

    def start(t, content, line):      # up to the first word of a thought, in the model's own way of writing
        q = [dict(role="system", content=line)] * bool(line) + [dict(role="user", content=content)]; s = limit.post(port, "/tokenize", dict(model="muse", messages=q, add_generation_prompt=True, chat_template_kwargs=dict(reasoning_effort=who["level"])))["tokens"]
        with lock: head = starts.get("head")
        if head is None:
            b = limit.write(port, who["model"], s, 16, 120)[1]; head = limit.words(port, b[:b.index("<|message|>") + len("<|message|>")])
            with lock: starts["head"] = head
        return s + head

    def says(t, notes, ask):      # reads with the explanation; nothing of this is ever kept as a text
        ids = start(t, NOTES.format(q=ladder.question(t), e=K[t["id"]]) + notes + ask, "") + limit.TURN
        c = limit.post(port, "/v1/completions", dict(model=who["model"], prompt=ids, max_tokens=1, temperature=0, logprobs=20), left())["choices"][0]; return yes(c["logprobs"]["top_logprobs"][0])

    def test(t, ids, text, why, **more):
        code = code_block(limit.answer(text)) if why == "stop" else None
        try: ok = bool(code) and judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), code)[0] == "solved"
        except Exception as e: print("judge:", type(e).__name__, str(e)[:80], flush=True); return
        note(ok=ok, id=t["id"], words=ids, **more)

    def note(**s):
        with lock: S.append(s); open(out, "a", encoding="utf-8").write(json.dumps(s) + "\n")

    def demand(t, base, n, r, there, share):
        for _ in range(TAKES): more, text, why = limit.write(port, who["model"], base + limit.TURN, MOST, left()); check.submit(test, t, len(more), "to=user<|message|>" + text, why, what="demand", n=n, first=r["cls"], there=there, share=share)

    def finish(t, base, thought, n, side, p):      # the app's rule: a thought ends at CAP words, then the answer
        ids, text, why = limit.write(port, who["model"], base, max(1, CAP - thought), left()); used = len(ids)
        if why == "length":
            forced = limit.EOM[0] not in ids; more, text2, why = limit.write(port, who["model"], base + ids + (limit.TURN if forced else []), REST, left()); used += len(more); text = "to=user<|message|>" + text2 if forced else text + text2
        check.submit(test, t, thought + used, text, why, what="end", n=n, side=side, p=p)

    def one(x):
        n, r = x; t, th = T[r["id"]], r["thinking"]
        if left() < 480: return
        try:
            ends = [m.start() for m in re.finditer(r"\n\s*\n", th)] or [len(th)]; cut = sorted({min(ends, key=lambda e: abs(e - k * len(th) / PLACES)) for k in range(1, PLACES)}); there = [says(t, th[:c], THERE) for c in cut]; at = next((k for k, p in enumerate(there[:-1]) if p is not None and p >= .5 and (there[k + 1] or 0) >= .5), None)
            note(what="map", n=n, id=r["id"], first=r["cls"], there=there, at=at, cut=[round(c / len(th), 3) for c in cut])
            if r["cls"] != "open": return
            base = start(t, ladder.question(t), who["line"]); k = at if at is not None else len(cut) // 2; body = limit.words(port, th[:cut[k]]); demand(t, base + body, n, r, at is not None, cut[k] / len(th))
            if at is not None: return
            B = []
            for _ in range(BRANCHES): ids, text, why = limit.write(port, who["model"], base + body, LONG, left()); (why == "length" and limit.EOM[0] not in ids) and B.append((says(t, th[max(0, cut[k] - 3000):cut[k]], TOWARD.format(b=text)), ids, text))
            B = sorted((b for b in B if b[0] is not None), key=lambda b: b[0]); note(what="branches", n=n, id=r["id"], place=cut[k], share=cut[k] / len(th), marks=[round(b[0], 4) for b in B], texts=[b[2] for b in B])
            if len(B) < 6 or left() < 420: return
            with cf.ThreadPoolExecutor(4) as four: [f.result() for f in [four.submit(finish, t, base + body + b[1], len(body) + len(b[1]), n, side, b[0]) for side, two in (("worst", B[:2]), ("best", B[-2:])) for b in two]]
        except Exception as e: print("lost:", r["id"], type(e).__name__, str(e)[:90], flush=True)
    few = list({r["id"]: T[r["id"]] for _, r in C}.values())[:8]; full, none = ([p for t in few if (p := says(t, x(t), THERE)) is not None] for x in (lambda t: K[t["id"]], lambda t: "I have not started yet.")); a, b = (sum(v) / max(1, len(v)) for v in (full, none)); print(f"can Muse mark at all? Notes = the explanation itself: yes {a:.0%}; empty notes: yes {b:.0%}", flush=True); assert len(full) >= .7 * len(few) and a - b >= .4, "the marks are worthless, stopped before the expensive part"
    with cf.ThreadPoolExecutor(int(at_once)) as pool: list(pool.map(one, C))
    check.shutdown(wait=True); report(S); return S


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "fetch": fetch(a[1])
    else: os.nice(10); run(a[1], int(a[2]), float(a[3]), a[4], a[5], *map(int, a[6:7])); print("KEY DONE")
