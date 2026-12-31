"""Exam 55 (only Kaggle): one arm of the puzzle test. python puzzles.py ARM OUT.jsonl LANES HOURS COUNT
theirs: the public test's own program, unchanged; ours: our agent program, the same solver libraries; bare: our agent program with the libraries of the user's laptop.
Every arm gets the puzzles in the same random order, Muse at the app's level and temperature. A second start goes on where the first ended.
Row 56 of the queue, EXAM_SET=problems.jsonl: our own problems with whole numbers as answers instead; arms alone (no tools, one thought with the app's limit), ours, bare."""
import collections, glob, json, os, random, re, shutil, subprocess, sys, tempfile, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
ARM, OUT, LANES, HOURS, COUNT = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5]); START = time.time(); TOP = Path(os.environ.get("EXAM_TOP") or "/kaggle/tmp"); WORDS, MINUTES = int(os.environ.get("EXAM_WORDS") or 24000), 120
os.environ["MCNST_TOOL_PYTHON"] = f"{TOP}/venv-theirs/bin/python"; sys.path.insert(0, f"{TOP}/mc/src")
if ARM != "theirs": os.environ["PATH"] = f"{TOP}/venv-{ARM}/bin:" + os.environ["PATH"]
import engine as eng
OWN = os.environ.get("EXAM_SET")
if OWN:  # the answer is a whole number in \\boxed{}
    LLMClient, SYSTEM_PROMPT = object, "Respond with"; PUZZLES = [dict(json.loads(l), problem_type="own", satisfiable=True, params={}) for l in open(OWN, encoding="utf-8")]
    def parse_response(t): m = re.findall(r"\\boxed\s*\{\s*([-+\d,\s]+?)\s*\}", t or ""); return dict(satisfiable=True, solution=re.sub(r"[\s,]", "", m[-1])) if m else None
    def validate_answer(p, sat, x): ok = str(x or "").lstrip("+") == str(p["answer"]); return dict(correct=ok, satisfiability_correct=ok, details=f"says {x}, key {p['answer']}")
else:
    import math_constraint.eval as theirs_eval
    from math_constraint.eval import SYSTEM_PROMPT, EvalConfig, Evaluator, parse_response
    from checker import check as validate_answer
    theirs_eval.validate_answer = validate_answer      # the same judge, but one that cannot take the exam down with it
    from math_constraint.llm import LLMClient
    PUZZLES = [json.loads(f.read_text("utf-8")) for f in sorted((TOP / "mc/mathconstraint/instances").glob("*.json"))]
random.Random(55).shuffle(PUZZLES); PUZZLES = PUZZLES[:COUNT]
if TOP == Path('/kaggle/tmp') and ARM != 'theirs': [shutil.rmtree(TOP / x, ignore_errors=True) for x in ('mc/mathconstraint', 'mc/results', 'mc/.git')]  # Muse has a real command line there: no answers on the disk
NOW = 'Submit your best answer NOW as a JSON object: {"satisfiable": true/false, "solution": [...] or null, "reasoning": "..."}. Do not call any tools.'  # the test's own last call
FORMAT = SYSTEM_PROMPT.split("Respond with", 1)[1]; LIBS = ""
if ARM == "ours" and (TOP / "venv-ours/bin/python").exists(): LIBS = "\nThe Python here also has these solver packages: " + subprocess.run([f"{TOP}/venv-ours/bin/python", "-c", "import importlib.util as u; print(*[k for k in ('pysat', 'pycosat', 'z3', 'ortools') if u.find_spec(k)], sep=', ')"], capture_output=True, text=True, check=True).stdout.strip() + "."
LOOKED = re.compile(r"MathConstraint|math.constraint|vireshpati|/kaggle/tmp/mc|huggingface\.co|github\.com|urlopen|requests\.get|\bcurl\b|\bwget\b", re.I)  # the answers are public, so such a run is thrown out


class Client(LLMClient):
    def __init__(self, lane): super().__init__("muse", f"http://127.0.0.1:{eng.PORT}/v1", "none", request_timeout=10800, max_retries=1); self.lane = lane
    def _call_with_retry(self, kwargs, *, has_tools):
        kwargs.pop("temperature", None); kwargs["extra_body"] = dict(id_slot=self.lane, cache_prompt=True, chat_template_kwargs={"reasoning_effort": "xhigh", **eng.NO_DATE}); return super()._call_with_retry(kwargs, has_tools=has_tools)


def theirs(p, lane):
    r = Evaluator(EvalConfig(model="muse", provider="generic", max_tokens=16384, enable_tools=True, max_tool_rounds=8), Client(lane)).evaluate(p)
    return dict(sat=r.submitted_satisfiable, solution=r.submitted_solution, words=r.completion_tokens, rounds=r.tool_rounds, programs=r.n_execute_python, how=r.failure_bucket, error=r.error, looked="", done=dict(correct=r.correct, satisfiability_correct=r.satisfiability_correct, details=r.validation_details))


def alone(p, lane):  # one thought without tools, as long as the app allows, and its last call
    r = eng.Engine(lane=lane).chat([dict(role="user", content=f"{p['prompt']}\n\nGive the final answer as a whole number in \\boxed{{}}.")], effort="xhigh", max_tokens=17000, think_max=12000); got = parse_response(r["message"].get("content")) or {}
    return dict(sat=got.get("satisfiable"), solution=got.get("solution"), words=r["timings"].get("predicted_n", 0), rounds=1, programs=0, how=r["finish"], error=None, looked="")


def ours(p, lane):
    from agent import Agent
    from tools import Tools
    import agent; agent.PROMPT = "\n".join(x for x in agent.PROMPT.split("\n") if "ask web before" not in x and "with web before" not in x)      # no web in the exam
    folder = Path(tempfile.mkdtemp(prefix="puzzle-")) / "work"; folder.mkdir(); state = OUT.parent / "logs" / f"{ARM}-{p['name']}".replace("/", "-"); tools = Tools(folder, state); a = Agent(eng.Engine(lane=lane), tools, state, "xhigh", lambda *x: None, 0, 80, False, eng.CTX)
    a.specs = [s for s in a.specs if s["function"]["name"] != "web"]; a.prime(); end = threading.Event()
    def watch(words, seconds):  # the limit counts Muse's words, because ten lanes on Kaggle are much slower each than one on the laptop
        t = time.time()
        while not end.wait(2):
            if a.stats["written"] > words or time.time() - t > seconds: a.stop.set(); return
    f = folder / "answer.json"; threading.Thread(target=watch, args=(WORDS, MINUTES * 60), daemon=True).start()
    try:
        r = a.ask(f"{p['prompt']}\n\nGive the final answer as a whole number in \\boxed{{}}.{LIBS}" if OWN else f"Is this puzzle solvable (SAT) or impossible (UNSAT)? If it is solvable, find a valid solution.\n\n{p['prompt']}\n\nEnd with{FORMAT}\nAlso save this JSON object in the file answer.json.{LIBS}")
        if a.stop.is_set() and not f.exists():  # out of words without an answer: the same last call as in the test's own program
            words = r["written"]; threading.Thread(target=watch, args=(10 ** 9, 1800), daemon=True).start(); r = {**a.ask("Give your best final answer NOW as a whole number in \\boxed{}. Do not call any tools." if OWN else NOW), "how": "last call"}; r["written"] = max(r["written"], words)
    finally: end.set(); tools.close()
    got = None
    try: got = parse_response(f.read_text("utf-8")) if f.exists() else None
    except Exception: pass
    got = got if isinstance(got, dict) and "satisfiable" in got else parse_response(r["answer"]) or {}; s = got.get("satisfiable"); calls = " ".join(str((c.get("function") or {}).get("arguments")) for m in a.messages for c in m.get("tool_calls") or []); x = LOOKED.search(calls)
    return dict(sat=s if isinstance(s, bool) or s is None else str(s).lower() in ("true", "1", "yes"), solution=got.get("solution"), words=r["written"], rounds=r["steps"], programs=r["calls"], how=r["how"], error=None, looked=calls[max(0, x.start() - 40):x.end() + 60] if x else "")


def go(p):
    if time.time() - START > HOURS * 3600: return
    lane = FREE.get(); t = time.time()
    try:
        r = dict(theirs=theirs, alone=alone).get(ARM, ours)(p, lane); v = r.pop("done", None) or (validate_answer(p, r["sat"], r["solution"]) if r["sat"] is not None else dict(correct=False, satisfiability_correct=False, details="no answer"))
        d = dict(name=p["name"], kind=p["problem_type"], solvable=p["satisfiable"], arm=ARM, right=bool(v["correct"]), sat_right=bool(v["satisfiability_correct"]), why=str(v["details"])[:160], seconds=round(time.time() - t), **r)
        with LOCK:
            with open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps(d) + "\n")
            DONE.append(d); print(f"{len(DONE):3}/{len(PUZZLES)} {'RIGHT' if d['right'] else 'wrong'} {d['name'][:44]:44} {'solvable  ' if d['solvable'] else 'impossible'} says {d['sat']} | {d['words']} words, {d['programs']} programs, {d['seconds']} s | {str(d['how'])[:24]} {'LOOKED UP' if d['looked'] else ''} {d['why'][:60]}", flush=True)
    except Exception: print("BROKEN", p["name"], traceback.format_exc()[-700:], flush=True)
    finally: FREE.put(lane)


OLD = [json.loads(l) for f in glob.glob(f"/kaggle/input/**/{OUT.name}", recursive=True) + ([str(OUT)] if OUT.exists() else []) for l in open(f, encoding="utf-8")]; DONE = list({d["name"]: d for d in OLD}.values()); LOCK, FREE = threading.Lock(), Queue(); [FREE.put(i) for i in range(LANES)]
if not OUT.exists(): OUT.write_text("".join(json.dumps(d) + "\n" for d in DONE), "utf-8")
have = {d["name"] for d in DONE}; print(f"{ARM}: {len(PUZZLES)} puzzles, {len(have)} already done, {LANES} lanes, new ones start for {HOURS} hours", flush=True)
with ThreadPoolExecutor(LANES) as ex: list(ex.map(go, [p for p in PUZZLES if p["name"] not in have]))
D = [d for d in DONE if not d["looked"]]; pc = lambda L: f"{sum(L)} of {len(L)} = {100 * sum(L) / max(1, len(L)):.1f}%"
print(f"== {ARM}: all {pc([d['right'] for d in D])} | solvable ones {pc([d['right'] for d in D if d['solvable']])} | impossible ones {pc([d['right'] for d in D if not d['solvable']])} | {sum(d['words'] for d in D) / max(1, len(D)):.0f} words, {sum(d['programs'] for d in D) / max(1, len(D)):.1f} programs each | thrown out: {len(DONE) - len(D)} | {(time.time() - START) / 3600:.1f} h")
print("ends:", collections.Counter(str(d["how"])[:40] for d in D).most_common(8)); print("RESULT", json.dumps([[d["name"], int(d["right"]), int(d["solvable"]), d["sat"], d["words"], d["programs"]] for d in D]))
