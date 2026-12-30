"""Builds 25-check.ipynb: the one-command training tried with a small foreign model (Kaggle, no card)."""
import ast, base64, io, json, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; OUT = HERE.parents[1] / "kaggle-queue"; b = io.BytesIO()
with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z: [z.write(HERE / f, f) for f in ("pairs.py", "fit.py", "try_small.py")]
C = ["""# 25, check: training as one command, tried with a small foreign model
**Needs:** no graphics card, internet. **Time:** about 15 minutes. **Marks:** in try_small.py, fixed before the run.""",
     f"""import base64, io, subprocess, sys, zipfile
zipfile.ZipFile(io.BytesIO(base64.b64decode('{base64.b64encode(b.getvalue()).decode()}'))).extractall('/tmp/one')
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'peft', 'transformers'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'uninstall', '-q', '-y', 'torchao'])      # Kaggle's is too old for peft
p = subprocess.Popen([sys.executable, '-u', 'try_small.py', '/tmp/small'], cwd='/tmp/one', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for line in p.stdout: print(line, end='', flush=True)
assert p.wait() == 0"""]
FILES = f"""import base64, io, os, subprocess, sys, zipfile
zipfile.ZipFile(io.BytesIO(base64.b64decode('{base64.b64encode(b.getvalue()).decode()}'))).extractall('/tmp/one')
"""
S = (HERE.parent / "almost-repaired/src/session.py").read_text("utf-8"); INSTALL = "def uv(*a): subprocess.run(['uv', *a], check=True)\nsubprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'uv'], check=True)\n" + S[S.index("def install_training"):S.index("def run_logged")].rstrip() + "\ninstall_training()\n"
RUN = """def run(*a):
    p = subprocess.Popen([sys.executable, '-u', *a], cwd='/tmp/one', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, 'CUDA_VISIBLE_DEVICES': '0', 'UNSLOTH_DISABLE_STATISTICS': '1', 'HF_HUB_DISABLE_TELEMETRY': '1', 'DO_NOT_TRACK': '1', 'HALF': 'f16'})
    for line in p.stdout: print(line, end='', flush=True)
    assert p.wait() == 0, a
"""
base = json.loads((OUT / "33-compare.ipynb").read_text("utf-8")); import nbformat
def save(name, head, code, card):
    ast.parse(code); nb = dict(base, cells=[dict(base["cells"][0], id="cell-0", source=head), dict(base["cells"][1], id="cell-1", source=code)], metadata=dict(base["metadata"], kaggle={"accelerator": card, "isGpuEnabled": card != "none", "isInternetEnabled": True})); nbformat.validate(nbformat.from_dict(nb)); (OUT / name).write_text(json.dumps(nb, indent=1), "utf-8", newline="\n"); print("built", name)
save("25-check.ipynb", C[0], C[1], "none")
save("25-check-card.ipynb", """# 25, second check: the same training with the fast library that Muse needs
**Needs:** T4, internet. **Time:** about 15 minutes. **Marks:** the four of try_small.py, now with the loader "unsloth"; (4) goes on from a saved add-on, as Muse will from the two add-ons in the app.""", FILES + INSTALL + RUN + "for part in ('train', 'check', 'on'): run('try_small.py', '/tmp/small', 'unsloth', part)\n", "nvidiaTeslaT4")
