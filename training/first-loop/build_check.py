"""Builds loop/runs/48: the trainer with the real Unsloth on the cheapest card, on a tiny Muse (its own architecture, made-up numbers), before a dear card is used.
Why: on 29 December round 47 broke after 10 minutes on a rare A100. The laptop check had used the trainer without Unsloth, which asks the word table twice per pass. Cells are taken from 47 itself, so both install the same."""
import ast, base64, json, re, zipfile, io
from pathlib import Path
HERE = Path(__file__).resolve().parent; W = HERE.parents[1]; nb = json.loads((W / "kaggle-queue/47-round-mixed-40gb.ipynb").read_text("utf-8")); C = ["".join(c["source"]) for c in nb["cells"]]
start = C[1].split("G4 = ")[0]; start = re.sub(r"MINUTES = \d+", "MINUTES = 28", start); assert "MINUTES = 28" in start and "set_custom_exc" in start
packs = [l for l in C[2].splitlines() if l.startswith("zipfile.ZipFile") and "'/tmp/climb'" in l]; names = [zipfile.ZipFile(io.BytesIO(base64.b64decode(re.search(r"b64decode\('([^']+)'", l)[1]))) for l in packs]; pack = [l for l, z in zip(packs, names) if "fit.py" in z.namelist()]; assert len(pack) == 1
inside = next(z for z in names if "fit.py" in z.namelist()); assert inside.read("fit.py") == (HERE / "fit.py").read_bytes() and inside.read("trial.py") == (HERE / "trial.py").read_bytes(), "47 holds an old trainer: run terminal/build.py first"
install = C[4].split("for p, name in ((older")[0]; assert "def install_training" in install
TINY = '''"""A Muse with its own architecture, 4 layers and made-up numbers, with the real word list; an add-on for it; lessons that can be learned."""
import json, random, shutil, sys, torch
from pathlib import Path
from huggingface_hub import snapshot_download; from transformers import AutoConfig, AutoModelForImageTextToText, AutoTokenizer; from peft import LoraConfig, get_peft_model
src = snapshot_download("unsloth/Muse-Glimmer-1.5-30B", revision="a3695f989bc94d62ae63c59293f28e53c0a186de", allow_patterns=["*.json", "*.jinja", "*.model", "*.txt"], ignore_patterns=["*.index.json"]); T = Path("/tmp/tiny"); torch.manual_seed(1)
c = AutoConfig.from_pretrained(src); t = c.text_config; t.hidden_size, t.intermediate_size, t.num_hidden_layers, t.num_attention_heads, t.num_key_value_heads, t.head_dim = 64, 128, 4, 4, 2, 16; t.layer_types, t.layer_rope_theta = t.layer_types[:4], t.layer_rope_theta[:4]; v = c.vision_config
if isinstance(getattr(v, "layer_types", None), list): v.num_hidden_layers = 2; v.layer_types = v.layer_types[:2]
if hasattr(v, "intermediate_size"): v.intermediate_size = 64
m = AutoModelForImageTextToText.from_config(c, dtype=torch.bfloat16); m.save_pretrained(T); [shutil.copy(f, T) for f in Path(src).iterdir() if f.name != "config.json" and not (T / f.name).exists()]; print("tiny Muse:", f"{sum(p.numel() for p in m.parameters()):,}", "numbers, layers", t.layer_types, "sees", t.sliding_window, "words", flush=True)
a = get_peft_model(m, LoraConfig(r=8, lora_alpha=8, target_modules=r".*language_model.*[.](q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)")); [torch.nn.init.normal_(p, std=1e-3) for n, p in a.named_parameters() if "lora_B" in n]; a.save_pretrained("/tmp/app"); f = Path("/tmp/app/adapter_config.json"); f.write_text(json.dumps(json.loads(f.read_text()) | dict(base_model_name_or_path=str(T))))
g = random.Random(3); w = lambda n: [g.randrange(1000, 60000) for _ in range(n)]; STOP, NEXT = 11, 12
def one(i, kind):
    if kind == "solve": return dict(id=f"{i}/A", kind=kind, ask=w(300), good=[500 if g.random() < .5 else x for x in w(2600)], bad=w(2800))
    x = w(g.randrange(900, 3000)) + [600 if kind == "stop" else 700]; s, n = [STOP, 7], [NEXT]; return dict(id=f"{i}/A", kind=kind, ask=x, good=s if kind == "stop" else n, bad=n if kind == "stop" else s, scale=.5)
json.dump(dict(learn=[one(i, k) for i in range(16) for k in ("solve", "stop", "go") if k != "go" or i % 2], held=[one(100 + i, k) for i in range(6) for k in ("solve", "stop", "go")]), open("/tmp/pairs.json", "w"))
import os; json.dump([dict(description=open(os.__file__).read())], open("/tmp/tasks.json", "w"))
'''
CHECK = '''import json
card = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip(); HALF = "f16" if "T4" in card else "bf16"; os.makedirs("/tmp/lesson", exist_ok=True); passed = []
os.environ.update(UNSLOTH_DISABLE_STATISTICS="1", CUDA_VISIBLE_DEVICES="0")
for BITS in (4, 16):
    S = dict(bits=BITS, half=HALF, model="/tmp/tiny", start="/tmp/app", tasks="/tmp/tasks.json", pairs="/tmp/pairs.json", out="/tmp/lesson/new", passes=1, pack=4, rate=1e-5); json.dump(S, open("/tmp/settings.json", "w")); print("=== with", BITS, "bits,", HALF, flush=True)
    r = subprocess.run([sys.executable, "-u", "/tmp/climb/trial.py", "/tmp/settings.json", "16384"], cwd="/tmp", capture_output=True, text=True); print("\\n".join(l for l in r.stdout.splitlines() if l.startswith((">>", "TRIAL"))) + ("" if r.returncode == 0 else "\\nFAILED " + (r.stdout + r.stderr)[-2500:]), flush=True)
    json.dump(S | dict(rate=3e-3, passes=3, minutes=5, worse=9., longest=4096), open("/tmp/real.json", "w")); q = subprocess.run([sys.executable, "-u", "/tmp/climb/fit.py", "/tmp/real.json"], cwd="/tmp", capture_output=True, text=True); print("\\n".join(l for l in q.stdout.splitlines() if l.startswith(">>")) + ("" if q.returncode == 0 else "\\nFAILED " + (q.stdout + q.stderr)[-2500:]), flush=True)
    d = json.load(open("/tmp/lesson/new/done.json")) if q.returncode == 0 else {}; passed.append(r.returncode == 0 and "nan" not in r.stdout and d.get("held_lead", 0) > 0); print("BITS", BITS, "PASSED" if passed[-1] else "FAILED", d.get("held_sorts"), flush=True)
assert all(passed), "the trainer does not work here"; print("TRAINER WITH UNSLOTH: PASSED", flush=True)
'''
END = C[-1].splitlines()[-1]; print("last line of 47:", END[:200])
cells = ["# 48: does the trainer work with the real Unsloth?\nCheapest card, tiny Muse, at most 28 minutes, nothing is kept. Only if this passes, 44 or 47 may ask for a big card.", start, pack[0].join(["import base64, io, os, subprocess, sys, zipfile\n", ""]), install + 'install_training(); print(f"training installed after {(time.time() - T0) / 60:.1f} minutes", flush=True)', f"open('/tmp/tiny.py', 'w').write({TINY!r}); show('/tmp/tiny.py')", CHECK]
[ast.parse(c) for c in cells[1:]]; ast.parse(TINY)
new = dict(nb, cells=[dict(nb["cells"][min(i, 1)], id=f"cell-{i}", source=s) for i, s in enumerate(cells)]); O = W / "loop/runs/48"; (O / "48-trainer-check.ipynb").write_text(json.dumps(new, indent=1), "utf-8", newline="\n")
(O / "job.json").write_text(json.dumps(dict(notebook="48-trainer-check.ipynb", cards=["T4", "L4"], memory=14000, units=1.4, keep=40, minutes=30, roomy=False, log="colab.log"), indent=1), "utf-8"); print("built 48", len(cells), "cells")
