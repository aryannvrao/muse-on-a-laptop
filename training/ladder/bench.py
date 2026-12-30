"""Workbench: Muse works in short legs. After each leg the machine runs what Muse wrote (a small experiment, or the final program on the examples of the task), and the next leg starts from Muse's own notes and what the machine really printed. Our own test, 28 December.
python bench.py FOLDER PORT PRACTICE.jsonl OUT.jsonl MINUTES HOW_MANY        practice problems only, never the exam; only on Kaggle and Colab
Same words in all as one ordinary try (16,000). Control: the tries of the practice on the same problems, which had no machine to ask. The problems are the first HOW_MANY of the list, whatever their result was, so nothing is picked by luck.
Reading, fixed before the run: needs 25 problems. ALIVE if the bench solves more than the average ordinary try in at least 90% of 4,000 draws over the problems; DEAD if in 50% or fewer; otherwise OPEN."""
import concurrent.futures as cf, json, random, re, shutil, sys, tempfile, threading, time
from pathlib import Path
import ladder, native
from answers import code_block
from relay import ASK, lines, talk
LEG, NOTES, SHOW = 7000, 1500, 1500
RULES = "\n\n---\nYou have a workbench: a machine that runs C++20 programs for you. You work in short rounds, and at the start of each round you see only the task and the notebook below, not your earlier thoughts. So think briefly and let the machine do long calculations. End every round in ONE of these two ways:\n\nEXPERIMENT\nNOTES: what you know so far, what failed, and your plan (at most 200 words; this is all you will remember)\n```cpp\na small complete program that tests an idea, for example brute force on small cases; it reads the input below\n```\n```input\nits input\n```\n\nor, when you have the solution:\n\nFINAL\n```cpp\nthe complete program for the task\n```\n\nThe machine first runs a FINAL program on the examples; if one fails you get the output back. You have about {} words (tokens) left in all, about {} in this round."
START = "\n\n## Notebook\n"


def read(text):
    """-> ("final", program, "") | ("experiment", program, input) | ("nothing", None, "")"""
    code = code_block(text); given = re.search(r"^[ \t]*```[ \t]*input[^\n]*\n(.*?)^[ \t]*```", text.replace("\r\n", "\n"), re.S | re.M)
    if not code: return "nothing", None, ""
    return ("experiment", code, given[1] if given else "") if re.search(r"^\W*EXPERIMENT\b", text, re.M) and not re.search(r"^\W*FINAL\b", text, re.M) else ("final", code, "")


def machine(code, inputs, seconds):
    """Runs one program on several inputs as the user nobody. -> list of (state, output), or None if it does not compile"""
    d = tempfile.mkdtemp(prefix="lab-")
    try: p = native.build(code, d); return [native.run(p, x, seconds, 2_000_000) for x in inputs] if p else None
    finally: shutil.rmtree(d, ignore_errors=True)


def solve(port, t, left, talk=talk, lab=machine, total=None):
    """One problem. -> dict(program, words, rounds, experiments, book)"""
    total = total or ladder.MOST; q, book, words, best, rounds, tried = ladder.question(t), [], 0, None, 0, 0; short = lambda s: s if len(s) <= SHOW else s[:SHOW * 2 // 3] + "\n[...]\n" + s[-SHOW // 3:]
    while total - words > 600 and rounds < 12:
        rounds += 1; most = min(LEG, total - words); r = talk(port, q + RULES.format(total - words, most) + START + ("\n\n".join(book[-6:]) or "(empty)"), most, ladder.EFFORT, left()); words += r["tokens"]
        if r["end"] != "stop":               # out of room in the middle of a thought: short notes save it
            if total - words < 600: break
            n = talk(port, q + ASK.format((r["thinking"] + "\n" + r["text"])[-40000:]).replace("500 words", "200 words"), min(NOTES, total - words), "low", left()); words += n["tokens"]; book.append(f"Round {rounds} ran out of room. Its handover:\n{n['text'].strip()[:3000]}"); continue
        kind, code, given = read(r["text"]); say = r["text"].split("```")[0].strip()[:2500]
        if kind == "nothing": book.append(f"Round {rounds}: {say}\nThe machine: no program found."); continue
        if kind == "experiment":
            tried += 1; o = lab(code, [given], 10); book.append(f"Round {rounds}: {say}\nThe machine ran your experiment: " + ("it does not compile" if o is None else f"{o[0][0]}\n{short(o[0][1])}")); continue
        E = t.get("examples") or []; o = lab(code, [e["input"] for e in E], 2.5 * (t["time_limit"] or 2) + 1); best = code if o is not None or best is None else best
        bad = "it does not compile" if o is None else next((f"example {i}: expected\n{short(e['output'].strip())}\ngot {s}\n{short(g.strip())}" for i, (e, (s, g)) in enumerate(zip(E, o), 1) if s != "value" or not native.same(g, e["output"], bool(native.ROUGH.search(" ".join(t.get(k) or "" for k in ("description", "output_format", "note")))))), "")
        if not bad: best = code; break
        book.append(f"Round {rounds}: a FINAL program failed, {bad}\nIts program:\n```cpp\n{code[:5000]}\n```")
    return dict(program=best, words=words, rounds=rounds, experiments=tried, book=book)


def verdict(rows, practice, draws=4000):
    ok = lambda r: r["cls"] == "solved"; C = {}; [C.setdefault(r["id"], []).append(ok(r)) for r in practice if r["cls"] != "late"]; F = [(r, sum(C[r["id"]]) / len(C[r["id"]])) for r in rows if len(C.get(r["id"], [])) > 1]
    D = [ok(r) - c for r, c in F]; g = random.Random(1); sure = sum(sum(g.choices(D, k=len(D))) > 1e-9 for _ in range(draws)) / draws if D else 0; say = "TOO FEW" if len(F) < 25 else "ALIVE" if sure >= .9 else "DEAD" if sure <= .5 else "OPEN"; n = max(1, len(F))
    print(f"BENCH: {len(F)} problems | bench solves {sum(ok(r) for r, _ in F) / n:.1%}, an ordinary try {sum(c for _, c in F) / n:.1%} | better in {sure:.0%} of the draws | words {sum(r['words'] for r, _ in F) / n:.0f} | rounds {sum(r['rounds'] for r, _ in F) / n:.1f}, experiments {sum(r['experiments'] for r, _ in F) / n:.1f} | {say}", flush=True); return say, len(F)


def main(folder, port, book, out, minutes, many, talk=talk, judge=native.judge, lab=machine, last=1080):
    folder, end, rows, lock = Path(folder), time.time() + float(minutes) * 60, [], threading.Lock(); P = json.loads((folder / "tasks.json").read_text("utf-8"))[:int(many)]; left = lambda: end - time.time()

    def one(t):
        if left() < last: return
        try:
            r = solve(port, t, left, talk, lab); c, why = judge(t, json.loads((folder / "tests" / (t["id"].replace("/", "-") + ".json")).read_text("utf-8")), r["program"])[:2]; x = dict(id=t["id"], rating=t["rating"], cls=c, why=why) | r
            with lock: rows.append(x); open(out, "a", encoding="utf-8").write(json.dumps(x) + "\n"); print("bench", c, f"{t['rating']:.0f}", t["id"], r["words"], "words", r["rounds"], "rounds", r["experiments"], "experiments", flush=True)
        except Exception as e: print("no answer:", t["id"], type(e).__name__, str(e)[:90], flush=True)
    with cf.ThreadPoolExecutor(40) as pool: list(pool.map(one, P))
    return verdict(rows, lines(book))


if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]), *sys.argv[3:7]); print("BENCH DONE")
