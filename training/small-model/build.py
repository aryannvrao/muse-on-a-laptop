"""Builds the learning test for any card from 15 GB up: python build.py look SECONDS | learn MINUTES [MODEL=.. MOST=.. LEVELS=0,1,2]. The older builds (41, 42, 43, 43a) lie in loop/runs/41 to 43.
Learned on 29 December 2026: Kaggle's machines have a /content folder too, so 43 took Kaggle for Colab (54 minutes instead of 195, results saved in the wrong place). The place is now read from KAGGLE_KERNEL_RUN_TYPE.
The mark of the build stands in the title and is the first line of the log: compare it after every upload (version 4 of 43 was the old program once more)."""
import ast, base64, hashlib, io, json, sys, zipfile
from pathlib import Path
import nbformat
HERE = Path(__file__).resolve().parent; OUT = HERE.parents[1] / "kaggle-queue"; FILES = "one/pairs.py one/fit.py one/stopgo.py small/games.py small/play.py small/loop.py small/look.py small/quickpick.py".split()
WHAT = {"look": ("43c-look", "how hard are the puzzles, how much room do small models need, how fast is a T4?", "No training, no mark. It decides model, levels and room of the learning test."),
        "learn": ("43d-learning", "does our cheap way of learning make a model solve more new problems?", "Marks: at the top of loop.py. It ends itself if the untrained model stands at the floor or the ceiling.")}


def build(what, number, *settings):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z: [z.writestr(zipfile.ZipInfo(f, (2026, 12, 29, 0, 0, 0)), (HERE.parent / f).read_bytes(), zipfile.ZIP_DEFLATED) for f in FILES]
    name, ask, note = WHAT[what]; mark = hashlib.sha256(b.getvalue() + str((number, settings)).encode()).hexdigest()[:8]; code = f"""import base64, glob, io, json, os, shutil, subprocess, sys, time, zipfile
print('BUILD {name} {mark}', flush=True); KAGGLE = 'KAGGLE_KERNEL_RUN_TYPE' in os.environ or os.path.isdir('/kaggle/working'); SAVE = '/kaggle/working' if KAGGLE else '/content'; print('on Kaggle' if KAGGLE else 'on Colab', flush=True)
zipfile.ZipFile(io.BytesIO(base64.b64decode('{base64.b64encode(b.getvalue()).decode()}'))).extractall('/tmp/t43'); t0 = time.time(); V = '/tmp/vllm_venv'
card = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True).stdout; print(card, os.cpu_count(), 'processors', flush=True); pip = [sys.executable, '-m', 'pip']; OLD = ' T4' in card
subprocess.run([*pip, 'install', '-q', 'uv', 'peft', 'transformers', 'datasets'], check=True); subprocess.run([*pip, 'uninstall', '-q', '-y', 'torchao'])
subprocess.run(['uv', 'venv', '-q', '--python', sys.executable, V], check=True); subprocess.run(['uv', 'pip', 'install', '-q', '--python', V + '/bin/python', 'vllm==0.36.0'], check=True)
if OLD: subprocess.run([sys.executable, '/tmp/t43/small/quickpick.py', glob.glob(V + '/lib/python3*/site-packages')[0]], check=True)
print(f'installed after {{(time.time() - t0) / 60:.1f}} minutes', flush=True)
p = subprocess.Popen([sys.executable, '-u', '/tmp/t43/small/{'look' if what == 'look' else 'loop'}.py', '/tmp/run43', '{number}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, PLAYER=V + '/bin/python', SAVE=SAVE, OLD_CARD='1' if OLD else '0', **{dict(s.split('=') for s in settings)!r}, OTHER='43d ', CARDS=str(max(1, len(card.split('\\n')) - 1))))
for line in p.stdout: print(line, end='', flush=True)
code = p.wait()
for f in glob.glob('/tmp/run43/*.json*'):
    n = os.path.basename(f)
    if not n.startswith(('tries', 'pairs', 'play', 'fit')): shutil.copy(f, SAVE)
if os.path.exists('/tmp/run43/results.json'): print('RESULTS', json.dumps(json.load(open('/tmp/run43/results.json'))), flush=True)
print('SAVED', sorted(os.listdir(SAVE))[:20], flush=True); assert code == 0, 'the program failed'
"""
    ast.parse(code); base = json.loads((OUT / "33-compare.ipynb").read_text("utf-8")); nb = dict(base, cells=[dict(base["cells"][0], id="cell-0", source=f"# {name} {mark}: {ask}\n{note}"), dict(base["cells"][1], id="cell-1", source=code)], metadata=dict(base["metadata"], kaggle={"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True}))
    nbformat.validate(nbformat.from_dict(nb)); f = OUT / f"{name}.ipynb"; f.write_text(json.dumps(nb, indent=1), "utf-8", newline="\n"); print("built", f.name, mark, len(code)); return f


if __name__ == "__main__": build(sys.argv[1], int(sys.argv[2]), *sys.argv[3:])
