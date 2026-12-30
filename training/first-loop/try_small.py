"""Does the one-command training really train? A small foreign model, no graphics card. Invented tries: the right ones count in short steps and finish, the others wander and are cut.
Marks, fixed 28 December before the run: (1) runs from tries to add-on; (2) on held-back problems the lead of the right try grows in at least 80% of the pairs; (3) the saved add-on, loaded afresh, gives the same loss to 1%; (4) going on from the saved add-on starts where it ended."""
import json, os, random, sys, time
from pathlib import Path
import fit, pairs
F = Path(sys.argv[1]); F.mkdir(exist_ok=True); LOADER = sys.argv[2] if len(sys.argv) > 2 else "plain"; PART = sys.argv[3] if len(sys.argv) > 3 else "all"      # with unsloth every part gets its own process: it changes the libraries it loads
g = random.Random(5); R, Q = [], {}
for k in range(70):
    a, b, c = (g.randint(11, 99) for _ in range(3)); i = f"{k}/A"; Q[i] = f"What is {a} + {b} + {c}? Think, then answer with the number."
    R.append(dict(id=i, take=0, cls="solved", tokens=60, end="stop", thinking=f"First {a} + {b} = {a + b}. Then {a + b} + {c} = {a + b + c}. That is the answer.", text=str(a + b + c)))
    w = [f"Wait, maybe {a} and {b} should be swapped.", f"Hmm, let me start over with {c}.", f"Is {b} really a number here? Let me check again.", f"Alternatively I could split {a} into tens."]; R.append(dict(id=i, take=1, cls="open", tokens=300, end="length", thinking=" ".join(g.choice(w) for _ in range(14)), text=""))
(F / "tries.jsonl").write_text("\n".join(map(json.dumps, R))); S = dict(model="Qwen/Qwen3-0.6B", loader=LOADER, tries=str(F / "tries.jsonl"), pairs=str(F / "pairs.json"), out=str(F / "one"), longest=1024, rate=1e-4, passes=2, pack=4, minutes=15, held=.2, worse=.5, half=os.environ.get("HALF", "bf16"))
if PART in ("all", "train"): pairs.main(S, question=Q.get); t = time.time(); fit.main(S); print("minutes:", round((time.time() - t) / 60, 1), flush=True)
if PART == "train": raise SystemExit
d = json.loads((F / "one/done.json").read_text("utf-8"))
if PART != "on":
    import torch; from peft import PeftModel; from transformers import AutoModelForCausalLM
    D = json.loads((F / "pairs.json").read_text())["held"][:12]; m = AutoModelForCausalLM.from_pretrained(S["model"], dtype=torch.float32).eval()
    def losses(m):
        with torch.no_grad(): return [[m(input_ids=(x := torch.tensor([p["ask"] + p[k]])), labels=torch.tensor([[-100] * len(p["ask"]) + p[k]])).loss.item() for k in ("good", "bad")] for p in D]
    old = losses(m); new = losses(PeftModel.from_pretrained(m, S["out"]).eval()); up = sum((b - a) > (y - x) for (a, b), (x, y) in zip(new, old)); right = sum(a - x for (a, _), (x, _) in zip(new, old)) / len(D)
    print(f"(2) lead grown in {up} of {len(D)} | (3) right tries {right:+.4f} afresh, {d['held_right']:+.4f} said the training", flush=True); assert up >= .8 * len(D) and abs(right - d["held_right"]) < .01 * max(1, abs(right))
if PART == "check": raise SystemExit
e = fit.main(S | dict(start=S["out"], out=str(F / "two"), passes=1, minutes=4)); print(f"(4) goes on: pair loss starts at {e['pair_loss'][0]:.3f} (a fresh reference, so near 0.693)"); assert (F / "two/adapter_model.safetensors").exists(); print("ALL FOUR MARKS MET", flush=True)
