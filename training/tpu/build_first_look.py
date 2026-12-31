"""Builds two notebooks from the same cells: kaggle-queue/14a-tpu-practice.ipynb (ordinary processors, eight pretend chips: marks 1 and 2 without any quota) and
kaggle-queue/14-tpu-first-look.ipynb (the real thing). Both run on Kaggle and on Colab: only the current folder and the usual folder for temporary files are used."""
import ast
from pathlib import Path
import nbformat
from nbformat.v4 import new_code_cell as code, new_markdown_cell as text
HERE = Path(__file__).resolve().parent; C = []

C.append(text('''# First look at a TPU: is our JAX copy of Muse right, does it fit, how fast is it?
- Purpose: decide whether Muse can be trained on Google's TPU chips (plan: `training/tpu/plan.md`, step A). Nothing is trained here
- Needs: **accelerator TPU**, internet on, no attached data. About 40 minutes [guess] of the 20 TPU hours a week; starts no new part after 2 hours. Also runs on Colab (one chip: the splitting and the plan for the whole model are then left out)
- Loads: blocks 0 and 3 of the published stock weights and a part of the word table (about 2.4 GB, nothing is kept). No upload, no data set, private
- Difference = length of (ours - original) / length of (original), for every word's vector and for every gradient matrix; the largest one counts
- **Mark 1 (right):** in single precision the largest difference to transformers 5.15.0 + PEFT is below 0.001, for both blocks, the scores, the loss and all 32 gradients of an add-on. And the test must be able to fail: with the positions switched off the difference must be above 0.01
- **Mark 2 (splitting):** split over all chips, the loss differs by less than 0.0001 (relative) from the unsplit one
- **Mark 3 (fits):** the compiler plans at most 90% of a chip's memory for all 52 blocks, 4,096 words, one text per chip, with Adam. If missed, 3,072 and 2,048 words are planned as well
- Speed, worked out for 52 blocks from a real training step with few blocks (marks from `machine.md`): at least 1,700 words per second = as planned; 600 to 1,700 = still worth it; below 600 = search for the fault before training
- Not visible from inside: the hours left. Please note them from the settings page before and after
- Results: all printed lines into `training/tpu/14-output.txt`, and report.json'''))

C.append(code("%%writefile muse_jax.py\n" + (HERE / "muse_jax.py").read_text(encoding="utf-8").rstrip()))

C.append(code('''PRACTICE = False      # True: eight pretend chips on ordinary processors
# 1. Which chips? JAX is asked in a process of its own first, because it can only be repaired before it is loaded here.
import importlib.util, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
START = time.time(); REPORT = {}; TMP = Path(tempfile.gettempdir()) / "first-look"; TMP.mkdir(exist_ok=True)
def say(*a): print(f"{(time.time() - START) / 60:6.1f} min", *a, flush=True)
def note(**k): REPORT.update(k); json.dump(REPORT, open("report.json", "w"), indent=1, default=str)
def pip(*a): subprocess.run([sys.executable, "-m", "pip", "install", "-q", *a], check=True)
def late(): return time.time() - START > 2 * 3600
def ask():
    r = subprocess.run([sys.executable, "-c", "import jax; d = jax.devices(); print(jax.__version__, d[0].platform, d[0].device_kind, len(d), sep='|')"], capture_output=True, text=True)
    return r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else "failed: " + r.stderr[-400:]
if PRACTICE:
    os.environ.update(XLA_FLAGS="--xla_force_host_platform_device_count=8", JAX_PLATFORMS="cpu")
    try: pip("jax==0.10.2")      # the version that others report from Kaggle's TPU machine
    except Exception as e: say("other JAX version kept:", e)
kind = "|cpu|" if PRACTICE else "|tpu|"; answer = ask(); say("JAX as installed:", answer)
if kind not in answer: pip("-U", "jax" if PRACTICE else "jax[tpu]"); answer = ask(); say("after an update:", answer)      # only then: an update can break a machine that works
assert kind in answer, "No TPU found. Choose it in the settings of the notebook."
pip("transformers==5.15.0", "peft", "safetensors"); subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "torchao"])  # the installed 0.10 stops PEFT, nothing here needs it
if importlib.util.find_spec("torch") is None: pip("torch", "--index-url", "https://download.pytorch.org/whl/cpu")
import numpy as np, jax, jax.numpy as jnp, muse_jax as M
D = jax.devices(); N = len(D); assert jax.process_count() == 1, "several computers, not planned for"
ROOM = int(15.75 * 2**30) if PRACTICE else (D[0].memory_stats() or {}).get("bytes_limit", 0); assert ROOM, "the chip does not tell its memory"
def allowed():      # what this container may really use, often less than the machine has
    for f in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        if os.path.exists(f): x = open(f).read().strip(); return round(int(x) / 1e9, 1) if x.isdigit() and int(x) < 1 << 50 else "no limit"
    return "unknown"
note(jax=jax.__version__, chip=D[0].device_kind, chips=N, memory_per_chip_GiB=round(ROOM / 2**30, 2), processors=os.cpu_count(), ram_of_the_machine_GB=round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9), ram_allowed_GB=allowed(), free_disk_GB={p: round(shutil.disk_usage(p).free / 1e9) for p in (".", str(TMP))})
say(REPORT)'''))

C.append(code('''# 2. Two real blocks, one of each kind (0: positions, sees 2,048 words back; 3: no positions, sees everything), and the first 16,384 words of the table
PICK, V, LONG = [0, 3], 16384, 2304      # 2,304 words, so that the limit of 2,048 matters
web = M.Web(); config = json.loads(web.get("config.json")); (TMP / "config.json").write_text(json.dumps(config))
full = M.settings(config); c = dict(M.settings(config, PICK), words=V); say(c); assert [c["turn"], c["view"]] == [[True, False], [2048, 1 << 30]]
single, many = M.names(c); raw = {n: web.matrix(n, V if n in (single["words"], single["out"]) else None) for n in [*single.values(), *(n for ns in many.values() for n in ns)]}
np.savez(TMP / "weights.npz", **raw); note(loaded_GB=round(sum(a.nbytes for a in raw.values()) / 1e9, 2)); say(len(raw), "matrices loaded,", REPORT["loaded_GB"], "GB")

# An add-on of chance numbers at all 16 places (rank 16, alpha 32), written in the format of today's training. The original reads this very file, so the format is tested too.
RANK, ALPHA = 16, 32; SCALE = ALPHA / RANK; add = M.new_add_on(jax.random.PRNGKey(1), c, RANK)
add = {k: (a, .01 * jax.random.normal(jax.random.PRNGKey(i), b.shape)) for i, (k, (a, b)) in enumerate(add.items())}
near = dict(c, blocks=[0, 1])      # in the small original the two blocks are called 0 and 1
M.save_add_on(add, near, TMP / "add-on", RANK, ALPHA); again = M.read_add_on(TMP / "add-on", near)
assert all((np.asarray(x) == np.asarray(y)).all() for k in add for x, y in zip(add[k], again[k])); say("add-on written and read again, the same numbers")'''))

C.append(code('''%%writefile reference.py
"""The original: transformers and PEFT on the processor, in single precision. A process of its own, so that torch and JAX never meet."""
import argparse, inspect, json, sys, time
import numpy as np, torch
from safetensors.torch import save_file
from transformers import AutoTokenizer, MuseGlimmerConfig, MuseGlimmerForConditionalGeneration
from peft import PeftModel
pick, V, LONG, repo, version, TMP = json.loads(sys.argv[1]); s = json.load(open(TMP + "/config.json")); t, v = s["text_config"], s["vision_config"]
t.update(num_hidden_layers=len(pick), vocab_size=V, layer_types=[t["layer_types"][i] for i in pick], layer_rope_theta=[t["layer_rope_theta"][i] for i in pick], bos_token_id=0, eos_token_id=1, pad_token_id=2)
v.update(hidden_size=64, intermediate_size=128, num_hidden_layers=1, num_attention_heads=4, layer_types=v["layer_types"][-1:]); s.update(out_hidden_size=256, projector_hidden_size=64)      # the picture part is not used, so it is made tiny
model = MuseGlimmerForConditionalGeneration(MuseGlimmerConfig(**s)).float().eval(); at = {i: n for n, i in enumerate(pick)}; state = {}
for name, a in np.load(TMP + "/weights.npz").items():
    p = name.split(".")
    if "layers" in p: p[p.index("layers") + 1] = str(at[int(p[p.index("layers") + 1])])
    state[".".join(p)] = torch.from_numpy(a.view(np.int16)).view(torch.bfloat16).float()
r = model.load_state_dict(state, strict=False); assert not r.unexpected_keys and all("language_model" not in k and "lm_head" not in k for k in r.missing_keys), (r.unexpected_keys, r.missing_keys); del state
ids = [i for i in AutoTokenizer.from_pretrained(repo, revision=version)(inspect.getsource(argparse), add_special_tokens=False)["input_ids"] if i < V][:LONG + 1]; assert len(ids) == LONG + 1, len(ids)
words = torch.tensor([ids]); weight = torch.ones(1, LONG); weight[0, :LONG // 3] = 0; out = dict(words=words.numpy().astype(np.int32), weight=weight.numpy()); seen = []
for l in model.model.language_model.layers: l.register_forward_hook(lambda m, i, o: seen.append((o[0] if isinstance(o, tuple) else o).detach()))
def run(m, tag):
    seen.clear(); start = time.time(); y = m(input_ids=words[:, :-1], use_cache=False).logits.float(); assert len(seen) == len(pick)
    for i, h in enumerate(seen): out[f"{tag} block {i}"] = h.numpy()
    out[f"{tag} scores"] = y.detach()[:, ::16].numpy(); loss = (torch.nn.functional.cross_entropy(y[0], words[0, 1:], reduction="none") * weight[0]).sum() / weight.sum(); out[f"{tag} loss"] = np.float64(loss.item()); print(tag, "loss", loss.item(), f"{time.time() - start:.0f} s", flush=True); return loss
with torch.no_grad(): run(model, "plain")
m = PeftModel.from_pretrained(model, TMP + "/add-on", is_trainable=True).float().eval(); run(m, "add-on").backward()
g = {n.replace(".default", ""): p.grad.contiguous() for n, p in m.named_parameters() if "lora_" in n and "language_model" in n}; print(len(g), "gradients"); save_file(g, TMP + "/gradients.safetensors"); np.savez(TMP + "/original.npz", **out)'''))

C.append(code('''r = subprocess.run([sys.executable, "reference.py", json.dumps([PICK, V, LONG, M.REPO, M.VERSION, str(TMP)])], capture_output=True, text=True, env={**os.environ, "JAX_PLATFORMS": "cpu", "PJRT_DEVICE": "CPU"})
print(r.stdout[-1500:]); print(r.stderr[-2500:] if r.returncode else ""); assert r.returncode == 0; say("the original has answered")'''))

C.append(code('''# 3. The comparison, in single precision (mark 1), then in the half precision of a real training (no mark, for information)
from safetensors.numpy import load_file
O = np.load(TMP / "original.npz"); G = load_file(TMP / "gradients.safetensors"); words, weight = jnp.asarray(O["words"]), jnp.asarray(O["weight"]); alone = M.place(D[:1])[0]
def far(a, b): a, b = np.asarray(a, np.float64), np.asarray(b, np.float64); return float((np.linalg.norm(a - b, axis=-1) / np.linalg.norm(b, axis=-1)).max())
def whole(a, b): a, b = np.asarray(a, np.float64), np.asarray(b, np.float64); return float(np.linalg.norm(a - b) / np.linalg.norm(b))
def compare(W, tag):
    row = {}
    for name, ad in (("plain", None), ("add-on", add)):
        x, states = jax.jit(lambda W, ad: M.run_blocks(W, ad, words[:, :-1], c, SCALE, keep=True))(W, ad)
        for i in range(len(PICK)): row[f"{name}, block {PICK[i]}"] = far(states[i].astype(jnp.float32), O[f"{name} block {i}"])
        row[f"{name}, scores"] = far(jax.jit(lambda W, x: M.scores(W, x, c))(W, x[:, ::16]), O[f"{name} scores"])
        l = float(jax.jit(lambda W, ad: M.loss(ad, W, words, weight, c, SCALE))(W, ad)); row[f"{name}, loss"] = abs(l / float(O[f"{name} loss"]) - 1)
    g = jax.jit(jax.grad(lambda ad, W: M.loss(ad, W, words, weight, c, SCALE)))(add, W); e = {}
    for k, ab in g.items():
        for letter, t in zip("AB", ab):
            for i in range(len(PICK)): e[f"{M.LAYERS[k]} {letter} block {PICK[i]}"] = whole(t[i], G[f"base_model.model.{M.HEAD}layers.{i}.{M.LAYERS[k]}.lora_{letter}.weight"])
    worst = max(e, key=e.get); row[f"gradients ({len(e)}), worst: {worst}"] = e[worst]
    for k, x in row.items(): print(f"      {tag:18} {k:60} {x:.2e}")
    note(**{f"difference, {tag}": row}); return row
with jax.default_matmul_precision("float32"):
    W32 = M.load(raw.__getitem__, c, jnp.float32, alone); right = compare(W32, "single precision")
    wrong = {k: far(jax.jit(lambda W: M.run_blocks(W, None, words[:, :-1], dict(c, **x))[0])(W32), O["plain block 1"]) for k, x in (("positions off", dict(turn=[False, False])), ("no limit of 2,048", dict(view=[1 << 30] * 2)))}
    for k, x in wrong.items(): print(f"      made wrong on purpose, {k}: {x:.2e}")
one = max(right.values()) < 1e-3 and wrong["positions off"] > 1e-2; note(mark_1=one, made_wrong=wrong); say("MARK 1", "REACHED: our copy is right" if one else "MISSED: our copy or the test is wrong, the lines above say where")
if not PRACTICE: compare(M.load(raw.__getitem__, c, jnp.bfloat16, alone), "half precision")'''))

C.append(code('''# 4. Split over all chips: the same numbers? (mark 2)
where, put = M.place()
if N > 1:
    short = 256 if PRACTICE else LONG; words, weight = words[:, -short - 1:], weight[:, -short:]      # pretend chips give up when one of them lets the others wait too long
    with jax.default_matmul_precision("float32"):
        a = float(jax.jit(lambda W, ad: M.loss(ad, W, words, weight, c, SCALE))(W32, add)); del W32
        WS = M.load(raw.__getitem__, c, jnp.float32, where); S = M.put_state(M.new_state(add), where); w, u = (jax.device_put(np.repeat(np.asarray(t), N, 0), where("texts")) for t in (words, weight))
        b = float(jax.jit(lambda W, ad, w, u: M.loss(ad, W, w, u, c, SCALE, put=put))(WS, S["add"], w, u)); del WS, S
    two = abs(a / b - 1) < 1e-4; note(mark_2=two, loss_unsplit=a, loss_split=b); say("MARK 2", "REACHED" if two else "MISSED", a, b)
else: del W32; say("one chip, nothing to split")'''))

C.append(code('''# 5. Does the whole model fit? The compiler plans it from mere shapes, nothing is loaded (mark 3)
def trainer(c): return jax.jit(lambda s, W, words, weight: M.step(s, W, words, weight, 1e-4, c, put=put), donate_argnums=0)
def plan(long):
    a = lambda s, t: jax.ShapeDtypeStruct(s, t, sharding=where("texts")); m = trainer(full).lower(M.state_shapes(full, where), M.shapes(full, jnp.bfloat16, where), a((N, long + 1), jnp.int32), a((N, long), jnp.float32)).compile().memory_analysis()
    r = {k: round(getattr(m, k + "_size_in_bytes", 0) / 2**30, 2) for k in ("argument", "output", "alias", "temp", "generated_code")}
    return r | dict(together=round(r["argument"] + r["output"] - r["alias"] + r["temp"] + r["generated_code"], 2), peak=round(getattr(m, "peak_memory_in_bytes", 0) / 2**30, 2))
three = False; weights = 2 * (2 * full["words"] * full["width"] + len(full["blocks"]) * sum(a * b for a, b in M.sizes(full).values())); say("weights in half precision:", round(weights / 2**30, 1), "GiB, all chips together:", round(ROOM * N / 2**30, 1))
if weights > .9 * ROOM * N: say("MARK 3 MISSED before planning: the weights alone do not fit on", N, "chip(s)")
else:
    for long in (4096,) if PRACTICE else (4096, 3072, 2048):
        try: p = plan(long); ok = p["together"] <= .9 * ROOM / 2**30; say(long, "words, GiB per chip:", p, "->", "fits" if ok else "too much")
        except Exception as e: p, ok = str(e)[:700], False; say(long, "words, the compiler refuses:", p)
        note(**{f"plan, {long} words": p})
        if ok: three = long == 4096; break
    say("MARK 3", "not decided, this is the plan of the processors' compiler" if PRACTICE else "REACHED" if three else "MISSED")
note(mark_3=None if PRACTICE else three)'''))

C.append(code('''# 6. Speed of a training step with a few blocks of chance numbers (the speed does not depend on the numbers), worked out for 52
tiny = dict(full, width=256, inner=512, words=1024, heads=4, head=16)      # practice: only to see that everything runs
def try_speed(blocks, long, steps=6):
    k = dict(tiny if PRACTICE else full, blocks=list(range(blocks)), turn=full["turn"][:blocks], view=full["view"][:blocks])
    fill = lambda s: jax.jit(lambda: .01 * jax.random.normal(jax.random.PRNGKey(0), s.shape, s.dtype), out_shardings=s.sharding)()
    W = jax.tree.map(fill, M.shapes(k, jnp.bfloat16, where)); s = M.put_state(M.new_state(M.new_add_on(jax.random.PRNGKey(1), k)), where); f = trainer(k); t = []
    w = jax.device_put(np.random.default_rng(1).integers(0, k["words"], (N, long + 1), np.int32), where("texts")); u = jax.device_put(np.ones((N, long), np.float32), where("texts"))
    for _ in range(steps): a = time.time(); s, l, size = f(s, W, w, u); float(l); t.append(time.time() - a)
    row = dict(blocks=blocks, words_per_text=long, texts=N, first_step_s=round(t[0], 1), step_s=round(float(np.median(t[1:])), 4), highest_memory_so_far_GiB=round((D[0].memory_stats() or {}).get("peak_bytes_in_use", 0) / 2**30, 2)); say(row); return row
for long in (4096, 2048):
    if late(): say("two hours are over, no speed test"); break
    try:
        a, b = (try_speed(n, long) for n in ((4, 12) if N > 1 else (1, 2))); per = (b["step_s"] - a["step_s"]) / (b["blocks"] - a["blocks"]); all52 = a["step_s"] + per * (52 - a["blocks"])
        note(speed=dict(few=a, more=b, seconds_per_block=per, step_with_52_blocks_s=all52, words_per_second=N * long / all52)); say(f"52 blocks: {all52:.2f} s per step, {N * long / all52:,.0f} words per second [worked out]" + (" of a tiny pretend model, says nothing" if PRACTICE else "" if N > 1 else ", if the model fitted on this one chip")); break
    except Exception as e: say("speed test failed:", str(e)[:500])
shutil.rmtree(TMP, ignore_errors=True); say("ALL DONE"); print(json.dumps(REPORT, indent=1, default=str))'''))

HEAD = '''# Practice for the TPU without a TPU: is our JAX copy of Muse right?
- Purpose: the same cells as notebook 14, on ordinary processors with eight pretend chips. Waiting for a TPU can take a day or more, so every slip must be found here. **Marks 1 and 2 are decided here**; memory and speed need the real chips
- Needs: no accelerator, **no quota**, internet on, no attached data. About 40 minutes [guess], up to 20 GB of memory
'''
for practice, name in ((True, "14a-tpu-practice"), (False, "14-tpu-first-look")):
    nb = nbformat.v4.new_notebook(); nb.metadata["kernelspec"] = dict(display_name="Python 3", language="python", name="python3")
    for x in C:
        t = x.source
        if practice and x.cell_type == "markdown": t = HEAD + "\n".join(l for l in t.split("\n") if l.startswith(("- Loads", "- Difference", "- **Mark 1", "- **Mark 2"))) + "\n- Results: all printed lines into `training/tpu/14a-output.txt`, and report.json"
        if practice: t = t.replace("PRACTICE = False ", "PRACTICE = True ")
        if x.cell_type == "code": ast.parse(t.split("\n", 1)[1] if t.startswith("%%") else t)
        nb.cells.append((code if x.cell_type == "code" else text)(t))
    assert sum("PRACTICE = True " in x.source for x in nb.cells) == practice; nbformat.validate(nb); nbformat.write(nb, HERE.parents[1] / f"kaggle-queue/{name}.ipynb"); print("written", name, len(nb.cells), "cells, syntax fine")
