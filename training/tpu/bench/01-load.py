import json, hashlib, os, sys, time; t = time.time(); B = "/content/bench/"
while not os.path.exists(B + "manifest.json"): time.sleep(2)
NEED = json.load(open(B + "manifest.json"))
while (missing := [n for n, s in NEED.items() if not os.path.exists(B + n) or os.path.getsize(B + n) != s]): time.sleep(2)
print(f"all {len(NEED)} files are here after {time.time() - t:.0f} s", flush=True); ADD = "/content/add-on.gguf"
with open(ADD, "wb") as f: [f.write(open(B + n, "rb").read()) for n in sorted(NEED) if n.endswith(".bin")]
sys.path.insert(0, B); import home, school, muse4 as M, write4 as T, numpy as np, torch; net = M.Tpu(MUSE, old=ADD); print(f"Muse is on the chip after {net.loaded:.0f} s", net.used(), flush=True)
ROWS = [json.loads(l) for l in open(B + "tries.jsonl", encoding="utf-8")]; SIGNS, ROWS = ROWS[0], ROWS[1:]; PROBLEMS = {p["id"]: p for p in map(json.loads, open(B + "problems.jsonl", encoding="utf-8"))}; K = home.contents(MUSE, True)[1]["tokenizer.ggml.tokens"]; STOP = [i for i, x in enumerate(K) if b"}" in x]; print(len(ROWS), "thoughts from home,", len(PROBLEMS), "problems,", len(STOP), "words with }", flush=True)
# end
