"""Writes muse_tool_finetune.ipynb, with prepare_data.py embedded so there is one file to upload."""
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).parent
cells = []


def md(text):
    cells.append(new_markdown_cell(text.strip()))


def code(text):
    cells.append(new_code_cell(text.strip("\n")))


md("""
# Fine-tune Muse Glimmer 1.5 30B for tool use

1. In the right-hand panel set **Accelerator: GPU T4 x2** and **Internet: On**.
2. Leave `QUICK_TEST = True` and choose **Run All**. This checks the whole process, including the final file, on a few examples.
3. If it ends with `ALL DONE`, set `QUICK_TEST = False` and choose **Save Version > Save & Run All**. It then runs without your browser open.
4. Download `muse-tools-lora.gguf` from the finished version's **Output** tab.

Model loading and training settings are adapted from Unsloth's
[Muse Glimmer 1.5 conversational notebook](https://github.com/unslothai/notebooks) (LGPL-3.0).
Training data: [hermes_reasoning_tool_use](https://huggingface.co/datasets/interstellarninja/hermes_reasoning_tool_use) (Apache-2.0).
""")

code("""
QUICK_TEST   = True   # True: short check of every step. False: the real training run.
MAX_LEN      = 1536   # Tokens per example. Lower to 1024 if a GPU runs out of memory.
TRAIN_ROWS   = 1200
TEST_ROWS    = 24
MAX_HOURS    = 8      # Training stops here and still saves. Kaggle ends sessions at 12 hours.
""")

md("## 1. Install")
code("""
%%capture
!pip install --upgrade -qqq uv
import numpy, PIL, torch, torchvision
_keep = f'numpy=={numpy.__version__} pillow=={PIL.__version__} torch=={torch.__version__.split("+")[0]} torchvision=={torchvision.__version__.split("+")[0]}'
!uv pip install -qqq {_keep} bitsandbytes xformers unsloth
!uv pip install -qqq triton "huggingface_hub>=0.34.0" "datasets>=4.7.0,<5.0.0"
!uv pip install -qqq --no-deps --upgrade "torchao>=0.16.0"
!uv pip install -qqq transformers==5.15.0
!uv pip install -qqq --no-deps trl==1.9.2
!uv pip install -qqq --no-deps --force-reinstall "unsloth_zoo @ git+https://github.com/unslothai/unsloth-zoo" "unsloth @ git+https://github.com/unslothai/unsloth"
""")

md("## 2. Load the model across both GPUs")
code("""
import time
SESSION_START = time.time()
from unsloth import FastModel
import torch

if torch.cuda.device_count() != 2:
    raise RuntimeError("Set Accelerator to GPU T4 x2, then restart the session.")

model, processor = FastModel.from_pretrained(
    model_name = "unsloth/Muse-Glimmer-1.5-30B-unsloth-bnb-4bit",
    max_seq_length = MAX_LEN,
)
tokenizer = getattr(processor, "tokenizer", processor)

model = FastModel.get_peft_model(
    model,
    finetune_vision_layers = False,
    finetune_language_layers = True,
    finetune_attention_modules = True,
    finetune_mlp_modules = True,
    r = 8, lora_alpha = 8, lora_dropout = 0, bias = "none",
    use_gradient_checkpointing = "unsloth",
    random_state = 3407,
)
""")

md("## 3. Build the training set")
code("%%writefile prepare_data.py\n" + (HERE / "prepare_data.py").read_text(encoding="utf-8"))
code("""
import prepare_data as P
from datasets import Dataset, load_dataset

def render(messages, tools, effort):
    # The tokenizer adds the first token itself, so remove the template's copy.
    return tokenizer.apply_chat_template(
        messages, tools = tools, tokenize = False, reasoning_effort = effort,
    ).removeprefix(tokenizer.bos_token or "")

def count_tokens(text):
    return len(tokenizer(text)["input_ids"])

source = load_dataset(P.DATASET, split = "train").shuffle(seed = 3407)
train_rows, test_rows = P.build(source, render, count_tokens, TRAIN_ROWS if not QUICK_TEST else 80, TEST_ROWS, MAX_LEN)
if QUICK_TEST:
    # The longest examples, so a memory problem shows up now and not hours into the real run.
    train_rows = sorted(train_rows, key = lambda r: -count_tokens(r["text"]))[:16]
print(len(train_rows), "training examples,", len(test_rows), "held back for testing")
if not QUICK_TEST and len(train_rows) < 0.8 * TRAIN_ROWS:
    raise RuntimeError("Too few usable examples; see the skipped counts above.")
if not QUICK_TEST:
    for s, share in P.MIX.items():
        n = sum(r["scenario"] == s for r in train_rows)
        if n < 0.8 * share * TRAIN_ROWS:
            raise RuntimeError(f"Only {n} usable '{s}' examples, which would unbalance the training.")
""")

md("## 4. Set up training\nOnly tool calls and final replies are trained on. Prompts, tool results and thinking are ignored.")
code("""
from transformers import DataCollatorForSeq2Seq, TrainerCallback
from trl import SFTConfig, SFTTrainer

trainer = SFTTrainer(
    model = model,
    processing_class = tokenizer,
    train_dataset = Dataset.from_list([{"text": r["text"]} for r in train_rows]),
    args = SFTConfig(
        dataset_text_field = "text",
        eos_token = "<|eot|>",
        max_length = MAX_LEN,
        loss_type = "nll",
        per_device_train_batch_size = 1,
        gradient_accumulation_steps = 4,
        warmup_steps = 5,
        num_train_epochs = 1,
        learning_rate = 1e-4,
        logging_steps = 1 if QUICK_TEST else 5,
        optim = "adamw_8bit",
        weight_decay = 0.001,
        lr_scheduler_type = "linear",
        seed = 3407,
        output_dir = "/kaggle/working/checkpoints",
        save_strategy = "steps",
        save_steps = 2 if QUICK_TEST else 50,
        save_total_limit = 1,
        report_to = "none",
    ),
)

ID = {t: tokenizer.convert_tokens_to_ids(t) for t in ("<|start|>", "<|message|>", "<|eom|>", "<|eot|>")}
assert len(set(ID.values())) == 4 and None not in ID.values() and tokenizer.unk_token_id not in ID.values(), ID

def labels_for(ids):
    return P.label_ids(list(ids), ID["<|start|>"], {ID["<|eom|>"], ID["<|eot|>"]}, ID["<|message|>"], tokenizer.decode)

trainer.train_dataset = trainer.train_dataset.map(lambda r: {"labels": labels_for(r["input_ids"])})
trainer.data_collator = DataCollatorForSeq2Seq(tokenizer = tokenizer)
for r in trainer.train_dataset:
    assert len(r["labels"]) == len(r["input_ids"]) and any(x != -100 for x in r["labels"])
    assert list(r["input_ids"]).count(tokenizer.bos_token_id) == 1

r = trainer.train_dataset[0]
print("The model is trained to write this part of example 0:\\n")
print(tokenizer.decode([x for x in r["labels"] if x != -100]))
""")
code("""
class StopInTime(TrainerCallback):
    def on_step_end(self, args, state, control, **kw):
        if time.time() - SESSION_START > MAX_HOURS * 3600:
            print("Time limit reached; stopping and saving.")
            control.should_training_stop = True
        return control

trainer.add_callback(StopInTime())

def test_loss():
    # Lower is better. Measured on examples the model never trains on.
    model.eval()
    total = n = 0
    with torch.no_grad(), torch.autocast("cuda", dtype = torch.float16):
        for row in test_rows[:4] if QUICK_TEST else test_rows:
            ids = tokenizer(row["text"])["input_ids"]
            batch = {"input_ids": torch.tensor([ids]).cuda(), "labels": torch.tensor([labels_for(ids)]).cuda()}
            batch["attention_mask"] = torch.ones_like(batch["input_ids"])
            total += model(**batch).loss.item(); n += 1
    model.train()
    torch.cuda.empty_cache()
    return total / n

loss_before = test_loss()
print(f"Held-back loss before training: {loss_before:.4f}")
""")

md("## 5. Train")
code("""
stats = trainer.train()

# Save before anything else can fail.
ADAPTER = "/kaggle/working/muse-tools-lora"
model.save_pretrained(ADAPTER)
tokenizer.save_pretrained(ADAPTER)

b = [p for name, p in model.named_parameters() if "lora_B." in name]
assert b and all(torch.isfinite(p).all() for p in b), "The adapter contains invalid numbers."
assert any(p.count_nonzero() for p in b), "The adapter did not learn anything."
print(f"Average training loss: {stats.training_loss:.4f}")
print(f"{stats.metrics['train_runtime'] / 60:.0f} minutes for {trainer.state.global_step} steps")
for i in range(2):
    print(f"GPU {i} peak memory: {torch.cuda.max_memory_reserved(i) / 2**30:.1f} GiB")
""")
code("""
loss_after = test_loss()
print(f"Held-back loss: {loss_before:.4f} before, {loss_after:.4f} after")
if not QUICK_TEST and loss_after >= loss_before:
    print("WARNING: training did not help on unseen examples. Do not use this adapter.")
""")

md("## 6. Convert for LM Studio")
code("""
import os, subprocess, sys
from pathlib import Path

subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/ggml-org/llama.cpp", "/tmp/llama.cpp"], check = True)

# Two fixes for Muse Glimmer adapters:
# 1. Its converter reads tensor.ndim, which llama.cpp's adapter wrapper lacks.
# 2. It adds the base model's own q_norm/k_norm values, which do not belong in an adapter.
script = Path("/tmp/llama.cpp/convert_lora_to_gguf.py")
src = script.read_text()
def insert_before(src, anchor, new):
    assert src.count(anchor) == 1, f"llama.cpp changed; this patch needs updating: {anchor!r}"
    return src.replace(anchor, new + anchor)
if "def ndim(" not in src:
    src = insert_before(src, "    def dim(self) -> int:\\n",
        "    @property\\n    def ndim(self) -> int:\\n        return len(self.shape)\\n\\n")
pad = " " * 20
src = insert_before(src, pad + 'if "_norm" in dest_name:\\n',
    pad + 'if dest_name.endswith(("q_norm.weight", "k_norm.weight")):\\n' + pad + "    continue\\n")
script.write_text(src)

OUT = "/kaggle/working/muse-tools-lora.gguf"
run = subprocess.run(
    [sys.executable, str(script), ADAPTER, "--base-model-id", "unsloth/Muse-Glimmer-1.5-30B", "--outtype", "f16", "--outfile", OUT],
    capture_output = True, text = True, env = {**os.environ, "PYTHONPATH": "/tmp/llama.cpp/gguf-py", "CUDA_VISIBLE_DEVICES": ""},
)
print(run.stderr[-1500:])
run.check_returncode()
""")
code("""
# Every trained layer must be in the file, otherwise LM Studio would load a partial adapter.
check = '''
import sys
sys.path.insert(0, "/tmp/llama.cpp/gguf-py")
from gguf import GGUFReader
names = [t.name for t in GGUFReader(sys.argv[1]).tensors]
assert all(n.endswith((".lora_a", ".lora_b")) for n in names), names
print(sum(n.endswith(".lora_a") for n in names), sum(n.endswith(".lora_b") for n in names))
'''
a, b_count = map(int, subprocess.run([sys.executable, "-c", check, OUT], check = True, capture_output = True, text = True).stdout.split())
trained = sum("lora_B." in name for name, _ in model.named_parameters())
print(f"{a} adapter layers in the file, {trained} trained")
assert a == b_count == trained, "The converted file is incomplete."
print(f"ALL DONE: muse-tools-lora.gguf, {Path(OUT).stat().st_size / 2**20:.0f} MB" + (" (quick test only, do not use it)" if QUICK_TEST else ""))
""")

nb = new_notebook(cells=cells, metadata={
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
    "kaggle": {"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True}})
for i, c in enumerate(nb.cells):
    c["id"] = f"cell-{i}"
nbformat.validate(nb)
nbformat.write(nb, HERE / "muse_tool_finetune.ipynb")
print("wrote", len(cells), "cells")
