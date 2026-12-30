"""THE ROUNDS, test 54: a loop that improves itself, with something new in every round. Idea and marks: invention-rounds.md, fixed 29 December 2026, 20:45, before any run.
python rounds.py FOLDER MINUTES            on a card with vLLM; BASE = folder of the first model
python rounds.py write JOB.json            one writing job in its own process, so that the card is empty again afterwards"""
import collections, json, math, os, random, re, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "small")]; import games, small
from small import gain, mean, puzzles, written
CAP, ROOM = int(os.environ.get("CAP", "1600")), 2048; T0 = time.time(); say = lambda *a: print(f"[{(time.time() - T0) / 60:5.1f}]", *a, flush=True)
FIRST = dict(rate=1e-4, lam=.7, every=100, given=1); GIVEN = "\n\n(The correct answer is {}. Work out from the beginning why.)"; LEAK = re.compile(r"(correct|given|known|provided|stated|expected|target) (answer|result)|answer (is|was) (given|supposed|known|said)|(we|i)('re| are| am|'m) told|according to the (problem|user|hint)", re.I)
PROOF = bool(os.environ.get("PROOF")); MANY, TAKES, CHECK = (12, 2, 12) if PROOF else (360, 4, 400); EXAM = {"first kinds": 12 if PROOF else 900, "later kinds": 6 if PROOF else 300, "never practised": 6 if PROOF else 150}; SPEED = [2500.]


def write(job):
    from vllm import LLM, SamplingParams; from transformers import AutoTokenizer
    j = json.loads(Path(job).read_text("utf-8")); J = j["jobs"]; t0 = time.time(); llm = LLM(j["model"], dtype="float16", max_model_len=ROOM, gpu_memory_utilization=.88, max_num_seqs=192); tok = AutoTokenizer.from_pretrained(j["model"]); t1 = time.time(); W = lambda x: tok(x, add_special_tokens=False)["input_ids"]
    tail, close, stop = W("\n</think>\n\nAnswer:"), W("<|im_end|>"), W("</think>"); assert len(close) == len(stop) == 1; start = lambda q: W(f"<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n"); S = [start(t["q"]) for t, _ in J]; D = [start(t["q"] + GIVEN.format(written(t))) if t.get("given") else s for (t, _), s in zip(J, S)]
    O = llm.generate([dict(prompt_token_ids=s) for s in D], [SamplingParams(temperature=.6, top_p=.95, top_k=20, max_tokens=min(CAP, ROOM - len(s) - 48), stop_token_ids=stop, seed=random.Random(f"{t['id']} {k}").randrange(1 << 31)) for (t, k), s in zip(J, D)], use_tqdm=False); H = [[i for i in o.outputs[0].token_ids if i != stop[0]] for o in O]
    A = llm.generate([dict(prompt_token_ids=s + h + tail) for s, h in zip(S, H)], SamplingParams(temperature=0, max_tokens=40, stop=["\n"], logprobs=1), use_tqdm=False); slim = j.get("slim")
    with open(j["out"], "w", encoding="utf-8") as f:
        f.write(json.dumps(dict(id="signs", take=-1, tail=tail, close=close, message=[-1], cap=CAP)) + "\n")
        for (t, k), s, h, o, a in zip(J, S, H, O, A):
            a = a.outputs[0]; said = a.text.strip(); key = written(t); p = math.exp(sum(next(v.logprob for i, v in d.items() if i == x) for x, d in zip(a.token_ids, a.logprobs) if x != close[0] and "\n" not in tok.decode([x]))) if said == key else None
            r = dict(id=t["id"], take=k, kind=t["kind"], level=t["level"], use=t.get("use", ""), answer=key, over=o.outputs[0].finish_reason == "stop", said=said[:80], right=bool(games.right(t["kind"], t["key"], games.answer("Answer: " + said))), words=len(h), leak=bool(t.get("given") and LEAK.search(o.outputs[0].text)))
            f.write(json.dumps(r if slim else r | dict(key=W(" " + key), start=s, thought=h, chance=p)) + "\n")
    n = sum(map(len, H)); print(f">> {len(J)} thoughts, {n} words, {n / (time.time() - t1):.0f} a second, loading {t1 - t0:.0f} s", flush=True)


def run(*a, log):
    p = subprocess.run([sys.executable, "-u", *map(str, a)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env={**os.environ, "HF_HUB_DISABLE_TELEMETRY": "1", "VLLM_NO_USAGE_STATS": "1", "DO_NOT_TRACK": "1"}); Path(log).open("a", encoding="utf-8").write(p.stdout)
    if p.returncode: print(p.stdout[-3500:], flush=True); raise SystemExit(f"{a[0]} failed")
    return [l for l in p.stdout.splitlines() if l.startswith(">>")]


def play(F, name, model, jobs, slim=False):
    j = F / f"{name}.job.json"; j.write_text(json.dumps(dict(model=str(model), out=str(F / f"{name}.jsonl"), jobs=jobs, slim=slim))); l = run(__file__, "write", j, log=F / "write.log"); j.unlink(); SPEED[0] = float(re.search(r"(\d+) a second", l[-1])[1]); R = [json.loads(x) for x in open(F / f"{name}.jsonl", encoding="utf-8")]; say(f"{name}: {l[-1][3:]}, right {mean([r['right'] for r in R[1:]]):.0%}"); return R


def school(F, name, model, tries, recipe, seed):
    out = F / name; p = F / f"{name}.settings.json"; p.write_text(json.dumps(dict(tries=str(tries), out=str(out), model=str(model), r=32, least=.03, save=999, minutes=25, seed=seed, **{k: recipe[k] for k in ("rate", "lam", "every")}))); l = run(HERE / "school.py", p, log=F / "school.log"); say(f"{name} {recipe}: {l[-1][9:]}"); (out / "state.pt").unlink(missing_ok=True); return out / "model"


def change(recipe, n):      # one thing is done differently
    g = random.Random(f"recipe {n}"); k = ["rate", "given", "lam", "every", "rate"][(n - 1) % 5]
    return recipe | {k: dict(rate=recipe["rate"] * g.choice([.5, 2, 3]), given=1 - recipe["given"], lam=g.choice([x for x in (0., .4, .7, .9) if x != recipe["lam"]]), every=g.choice([x for x in (50, 100, 200) if x != recipe["every"]]))[k]}


def share(R): return {r["id"]: r["right"] for r in R if r["take"] >= 0}


def main(folder, minutes, play=play, school=school):
    F = Path(folder); F.mkdir(parents=True, exist_ok=True); left = lambda: float(minutes) - (time.time() - T0) / 60; base = os.environ["BASE"]; ALL = small.LEARN + small.NEW; X = [[t, 0] for k in ALL for l in range(4) for t in puzzles(f"look{l}", [(k, l)], 2 if PROOF else 10)]
    R = play(F, "look", base, X, True)[1:]; S = {k: [mean([r["right"] for r in R if r["kind"] == k and r["level"] == l]) for l in range(4)] for k in ALL}; L0 = {k: min(range(4), key=lambda l: (abs(mean(v[max(0, l - 1):l + 2] + [v[l]] * 2) - .5), l)) for k, v in S.items()}; [say(f"{k:11}", " ".join(f"{100 * x:4.0f}" for x in v), "-> level", L0[k]) for k, v in S.items()]
    fits = [k for k in ALL if PROOF or .1 < S[k][L0[k]] < .9]; K, N = [k for k in small.LEARN if k in fits], [k for k in small.NEW if k in fits]; assert len(K) >= 4, "NOT VALID: fewer than four kinds fit"; size = lambda n: n if PROOF else max(n // 3, int(n * min(1, SPEED[0] / 2500))); L, best, recipe, took, wins, n, H, D = dict(L0), base, FIRST, 0., 0, 0, [], {}
    part = {"first kinds": K[:3], "later kinds": K[3:], "never practised": N}; E = [[q, 0] for t, k in part.items() if k for q in puzzles("exam " + t, [(x, L0[x]) for x in k], size(EXAM[t]))]; group = {q["id"]: next(t for t, k in part.items() if q["kind"] in k) for q, _ in E}; say("exam:", {t: sum(g == t for g in group.values()) for t in part}, "speed", round(SPEED[0]))

    def exam(name, model):      # the same fresh puzzles for every version; never used to choose anything
        R = play(F, f"exam-{name}", model, E, True)[1:]; D[name] = {r["id"]: r for r in R}; H.append(name); os.environ.get("FETCH") and print(f"FETCH {F}/exam-{name}.jsonl", flush=True); say(f"EXAM {name}:", ", ".join(f"{t} {mean([r['right'] for r in R if group[r['id']] == t]):.1%}" for t in part if part[t]), f"| words {mean([r['words'] for r in R]):.0f} |", " ".join(f"{k} {mean([r['right'] for r in R if r['kind'] == k]):.0%}" for k in K + N))
    def compare(title, a, b, T, least):
        A, B = ({i: r["right"] for i, r in D[x].items() if group[i] in T} for x in (a, b)); g = gain(A, B)
        if g: say(f"{title} ({a} -> {b}): {g[0]}% -> {g[1]}%, {g[2]:+} points ({g[3]:+} to {g[4]:+}), {g[5]} puzzles:", "YES" if g[2] >= least and g[3] > 0 else "NO")
    exam("start", base)
    while left() > 1.15 * took + 2 and n < (2 if PROOF else 9):
        n += 1; t = time.time(); kinds = K[:2 + n]; P = puzzles(f"round{n}", [(k, L[k]) for k in kinds], size(MANY)); [q.update(use="held" if i // len(kinds) % 6 == 1 else "learn") for i, q in enumerate(P)]; say(f"== ROUND {n}, {', '.join(f'{k} {L[k]}' for k in kinds)}")
        R = play(F, f"practice{n}", best, [[q, k] for q in P for k in range(TAKES)]); by = collections.defaultdict(list); [by[r["id"]].append(r) for r in R[1:]]; rate = {k: mean([r["right"] for r in R[1:] if r["kind"] == k]) for k in kinds}; lost = [q for q in P if not any(r["right"] for r in by[q["id"]]) and q["use"] == "learn"]
        G = [r | dict(chance=None) for r in play(F, f"given{n}", best, [[q | dict(given=1), TAKES] for q in lost])[1:] if r["right"] and not r["leak"]] if lost else []; say(f"never solved {len(lost)}, understood with the answer given {len(G)}"); A, B = recipe, change(recipe, n); M = {}
        for w, r in (("a", A), ("b", B)): f = F / f"tries{n}{w}.jsonl"; f.write_text("".join(json.dumps(x) + "\n" for x in R + (G if r["given"] else [])), "utf-8"); M[w] = school(F, f"v{n}{w}", best, f, r, n); f.unlink()
        C = [[q, 0] for q in puzzles(f"check{n}", [(k, L[k]) for k in kinds], size(CHECK))]; Q = {w: share(play(F, f"check{n}{w}", m, C, True)) for w, m in (("old", best), ("a", M["a"]), ("b", M["b"]))}; s = {w: mean(list(q.values())) for w, q in Q.items()}; w = max("ab", key=lambda w: (s[w], w == "a")); kept = s[w] >= s["old"]; wins += w == "b"; old = best
        d = dict(round=n, kinds={k: L[k] for k in kinds}, practice={k: round(v, 2) for k, v in rate.items()}, given=len(G), check={k: round(100 * v, 1) for k, v in s.items()}, won=w, kept=kept, recipe=B if w == "b" else A, gain=gain(Q["old"], Q[w])); say("DIARY", json.dumps(d)); (F / "diary.jsonl").open("a").write(json.dumps(d) + "\n")
        L = {k: min(6, l + 1) if rate.get(k, .5) > .65 else max(0, l - 1) if rate.get(k, .5) < .3 else l for k, l in L.items()}
        if kept: best, recipe = M[w], B if w == "b" else A; exam(f"round{n}", best); compare("ALL ROUNDS SO FAR", "start", H[-1], ("first kinds", "later kinds"), 3); len(H) > 2 and compare("SINCE THE FIRST GAIN", H[1], H[-1], ("first kinds",), 3)
        [shutil.rmtree(d.parent, ignore_errors=True) for d in [*M.values(), *([old] if kept and str(old) != str(base) else [])] if d != best]; took = max(took, (time.time() - t) / 60)
    if len(H) > 1: compare("MARK ROUND 1 GAINS", "start", H[1], ("first kinds",), 3); compare("MARK THE LOOP GOES ON" + ("" if n >= 3 else " (NOT VALID, fewer than 3 rounds)"), H[1], H[-1], ("first kinds",), 3); compare("MARK CARRIES", "start", H[-1], ("never practised",), 2)
    else: say("MARK ROUND 1 GAINS: no version was better than the first one: NO")
    say(f"the changed recipe won {wins} of {n} rounds (by luck alone it would be half); last recipe {recipe}"); say("ROUNDS DONE", n)


if __name__ == "__main__": write(sys.argv[2]) if sys.argv[1] == "write" else main(*sys.argv[1:])
