"""Exam 55: one answer, judged by the public test's own function, but in a process of its own.
Their checker writes some graph puzzles into memory with millions of clauses. Four of those at once killed our whole program on 30 December (Kaggle, version 12, no message).
check(problem, sat, solution) -> the same dict as their validate_answer; "died" is True if the checker did not survive a second try alone."""
import json, os, subprocess, sys, threading, time
from pathlib import Path
SRC = str(Path(os.environ.get("EXAM_TOP", "/kaggle/tmp")) / "mc/src"); ALONE = threading.Lock(); DIED = []
CODE = "import json, sys; p, s, x = json.load(sys.stdin); from math_constraint.eval import validate_answer; v = validate_answer(p, s, x); print('VERDICT ' + json.dumps({k: str(w) if k == 'details' else bool(w) for k, w in v.items()}))"


def once(problem, sat, solution, seconds):
    env = os.environ | dict(PYTHONPATH=SRC + os.pathsep + os.environ.get("PYTHONPATH", ""), OPENROUTER_API_KEY="none")
    try: r = subprocess.run([sys.executable, "-c", CODE], input=json.dumps([problem, sat, solution]), capture_output=True, text=True, timeout=seconds, env=env)
    except subprocess.TimeoutExpired: return None, f"over {seconds} seconds"
    line = [l for l in r.stdout.splitlines() if l.startswith("VERDICT ")]; return (json.loads(line[-1][8:]), "") if line else (None, f"exit {r.returncode} {r.stderr.strip()[-200:]}")


def check(problem, sat, solution, seconds=600):
    if sat != problem["satisfiable"] or not problem["satisfiable"] or solution is None:      # decided without a solver, word for word as in their function
        same = sat == problem["satisfiable"]; ok = same and not problem["satisfiable"]; return dict(correct=ok, satisfiability_correct=same, solution_correct=ok, details="Correct UNSAT" if ok else "Claimed SAT but no solution provided" if same else f"claimed {'SAT' if sat else 'UNSAT'}, expected {'SAT' if problem['satisfiable'] else 'UNSAT'}")
    v, why = once(problem, sat, solution, seconds)
    if v is None:
        with ALONE: v, again = once(problem, sat, solution, seconds)
        if v is None: DIED.append((problem["name"], why, again)); return dict(correct=False, satisfiability_correct=True, solution_correct=False, details=f"the checker died twice: {why} / {again}", died=True)
    return v
