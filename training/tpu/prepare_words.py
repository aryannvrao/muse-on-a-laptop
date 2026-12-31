"""All training and exam problems as Muse's word numbers, the way practice.py asks them (needs a running engine on 8097; asks it only to cut texts into words). -> scratchpad/home/tpu/problems.jsonl. The 120 "whole" problems stay out (exam 56)."""
import concurrent.futures as cf, json, os, sys; from pathlib import Path
W = Path(__file__).resolve().parents[2]; P = Path("SCRATCH/home"); sys.path[:0] = [str(W / "mind"), str(W / "hearing")]; import knows as K, mind
old = {r["id"]: r for r in map(json.loads, open(P / "tries.jsonl", encoding="utf-8"))}; L = [p for p in map(json.loads, open(W / "training/home/problems/chosen.jsonl", encoding="utf-8")) if p["use"] in ("learn", "held", "exam")]
with cf.ThreadPoolExecutor(4) as x: S = list(x.map(lambda p: mind.template(K, p), L)); A = list(x.map(lambda p: K.words(p["answer"]), L))
same = [s == old[p["id"]]["start"] and a == old[p["id"]]["key"] for p, s, a in zip(L, S, A) if p["id"] in old]; print(len(L), "problems; word for word as in practice:", sum(same), "of", len(same), "| longest", max(map(len, S)))
if not all(same): p = next(p for p in L if p["id"] in old); a, b = old[p["id"]]["start"], S[L.index(p)]; k = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y); print("first difference at", k, a[max(0, k - 6):k + 6], b[max(0, k - 6):k + 6])
(P / "tpu/problems.jsonl").write_text("".join(json.dumps(dict(id=p["id"], use=p["use"], hard=p["hard"], answer=p["answer"], key=a, start=s)) + "\n" for p, s, a in zip(L, S, A)), "utf-8")
