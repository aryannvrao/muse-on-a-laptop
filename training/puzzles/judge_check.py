"""Exam 55, step 0 (Kaggle, processor only): does our set-up of MathConstraint's checker repeat the published verdicts? No model runs here. After prepare.py."""
import collections, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
assert Path("/kaggle").exists(), "only on Kaggle"
T = Path("/kaggle/tmp"); start = time.time()
from checker import DIED, check
I = {r["name"]: r for r in (json.loads(f.read_text("utf-8")) for f in (T / "mc/mathconstraint/instances").glob("*.json"))}; print(len(I), "puzzles", flush=True)
def rows(m, part, c): d = json.loads((T / f"mc/results/{m}/{part}/{c}.json").read_text("utf-8")); return [(m, c, r) for r in (d["results"] if isinstance(d, dict) else d) if r["problem_name"] in I]
L = rows("gpt-oss-120b", "mc", "tools") + rows("gpt-oss-120b", "mc", "no_tools") + rows("kimi-k2.6", "hard", "tools") + rows("kimi-k2.6", "hard2", "tools")
def one(x):
    m, c, r = x; t = time.time(); v = check(I[r["problem_name"]], r["submitted_satisfiable"], r["submitted_solution"]); N[0] += 1
    if N[0] % 50 == 0: print(f"{N[0]} of {len(L)} verdicts, {(time.time() - start) / 60:.1f} minutes, died {len(DIED)}", flush=True)
    return m, c, r, v, time.time() - t
N = [0]
with ThreadPoolExecutor(4) as ex: out = list(ex.map(one, L))
n = collections.Counter(); same = collections.Counter(); miss = []
for m, c, r, v, s in out:
    k = f"{m} {c}"; n[k] += 1; same[k] += bool(v["correct"]) == bool(r["correct"])
    if bool(v["correct"]) != bool(r["correct"]): miss.append([k, r["problem_name"], bool(r["correct"]), str(r["validation_details"])[:90], bool(v["correct"]), str(v["details"])[:160], round(s)])
checked = [s for m, c, r, v, s in out if r["submitted_satisfiable"] and r["is_satisfiable"] and r["submitted_solution"]]; print("checked with the solver:", len(checked), "| seconds each, middle and longest:", round(sorted(checked)[len(checked) // 2], 1), round(max(checked), 1))
for k in n: print(f"{k}: {same[k]} of {n[k]} verdicts the same = {100 * same[k] / n[k]:.1f}%")
print("the checker died on", len(DIED), DIED[:6])
for x in miss[:40]: print("OTHER", json.dumps(x))
print("RESULT", json.dumps(dict(same=sum(same.values()), n=sum(n.values()), other=len(miss), died=len(DIED), minutes=round((time.time() - start) / 60, 1)))); print("JUDGE WORKS" if sum(same.values()) >= .98 * sum(n.values()) else "JUDGE DOES NOT AGREE")
