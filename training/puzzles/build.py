"""Kaggle notebooks for exam 55. python build.py step0|theirs|ours|bare|whole OUT.ipynb [HOURS] [COUNT]
step0: free processor, no Muse: installs the public test, repeats the published verdicts, rehearses both arms with a pretend engine. whole: row 56, our own 120 problems, our agent program and then Muse alone. The others: Muse on two T4 cards (attach the dataset muse-concise)."""
import base64, hashlib, io, json, sys, zipfile
from pathlib import Path
H = Path(__file__).resolve().parent; R = H.parents[3]; what, out = sys.argv[1], Path(sys.argv[2]); hours = sys.argv[3] if sys.argv[3:] else "10.5"; count = sys.argv[4] if sys.argv[4:] else "329"
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for f in [R / "muse-harness-next" / f"{m}.py" for m in 'agent browse compare docs engine lessons peek safety tools vary'.split()] + [R / "muse-harness/lab/job.py"] + [H / "puzzles.py", H / "fake.py", H / "judge_check.py", H / "checker.py"] + ([H / "problems.jsonl"] if what.startswith("whole") else []):
        i = zipfile.ZipInfo(f.name, (2026, 12, 30, 0, 0, 0)); i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, f.read_bytes())
packed = base64.b64encode(buf.getvalue()).decode(); mark = hashlib.sha256((packed + (H / "prepare.py").read_text("utf-8") + what + hours + count).encode()).hexdigest()[:8]
unpack = f"""SLOTS, CTX = 10, 65536
import base64, io, os, subprocess, sys, zipfile
PACKED = '{packed}'
zipfile.ZipFile(io.BytesIO(base64.b64decode(PACKED))).extractall('/tmp/harness')
os.environ.update(MUSE_PORT='8092', MUSE_CTX=str(CTX), PYTHONPATH='/tmp/harness')
def show(*a, must=True):
    p = subprocess.Popen([sys.executable, '-u', *a], cwd='/tmp/harness', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout: print(line, end='', flush=True)
    assert p.wait() == 0 or not must, a
"""
if what == "whole0":      # row 56 with a pretend engine: the way of the real run, free of charge
    rest = ["""import time
os.environ['EXAM_SET'] = 'problems.jsonl'
fake = subprocess.Popen([sys.executable, '-u', 'fake.py', 'problems.jsonl', '8092', '5'], cwd='/tmp/harness'); time.sleep(3)
for arm in ('bare', 'alone'): show('puzzles.py', arm, f'/kaggle/working/own-{arm}.jsonl', '4', '1', '24')
fake.kill(); print('ALL DONE')"""]
elif what in ("step0", "step0b"):      # b: without the judge, which passed on 31 December (903 of 907)
    rest = ["show('judge_check.py')"] * (what == "step0") + ["""import time
fake = subprocess.Popen([sys.executable, '-u', 'fake.py', '/kaggle/tmp/mc/mathconstraint/instances', '8092', '5'], cwd='/tmp/harness'); time.sleep(3)
show('puzzles.py', 'theirs', '/kaggle/working/rehearsal-theirs.jsonl', '4', '1', '40')
show('puzzles.py', 'ours', '/kaggle/working/rehearsal-ours.jsonl', '4', '1', '40')  # last: it takes the answers off the disk
fake.kill(); print('ALL DONE')"""]
else:
    lab = ["".join(c["source"]) for c in json.loads((R / "muse-harness/lab/muse_harness_lab.ipynb").read_text("utf-8"))["cells"]]; engine = lab[4].replace('"--cache-ram", "0",', '"--cache-ram", "0", "--timeout", "10800",'); assert "--timeout" in engine and "ADD_ONS = [" in lab[3]
    run = f"os.environ['EXAM_SET'] = 'problems.jsonl'\nfor arm in ('bare', 'alone'): show('puzzles.py', arm, f'/kaggle/working/own-{{arm}}.jsonl', str(SLOTS), '{hours}', '{count}')\n" if what == "whole" else ""
    rest = [lab[2], lab[3], engine, run + "engine.terminate()\nsubprocess.run('tar -czf /kaggle/working/logs.tgz -C /kaggle/working logs && rm -rf /kaggle/working/logs', shell=True)\nprint('ALL DONE')" if run else f"show('puzzles.py', '{what}', '/kaggle/working/puzzles-{what}.jsonl', str(SLOTS), '{hours}', '{count}')\nengine.terminate()\nsubprocess.run('tar -czf /kaggle/working/logs.tgz -C /kaggle/working logs && rm -rf /kaggle/working/logs', shell=True)\nprint('ALL DONE')"]
cell = lambda s, k="code": dict(cell_type=k, metadata={}, source=s.splitlines(keepends=True)) | (dict(outputs=[], execution_count=None) if k == "code" else {})
for s in [unpack, *rest, (H / "prepare.py").read_text("utf-8")]: compile(s, "cell", "exec")
gpu = what not in ("step0", "step0b", "whole0"); nb = dict(nbformat=4, nbformat_minor=5, metadata=dict(kaggle=dict(accelerator="nvidiaTeslaT4" if gpu else "none", isGpuEnabled=gpu, isInternetEnabled=True, language="python", sourceType="notebook"), kernelspec=dict(name="python3", display_name="Python 3", language="python")), cells=[cell(f"# Exam {56 if what == 'whole' else 55}, {what} [{mark}]", "markdown"), cell(("ONLY_PYTHONS = True\n" if what.startswith("whole") else "") + (H / "prepare.py").read_text("utf-8")), *map(cell, [unpack, *rest])])
out.write_text(json.dumps(nb), "utf-8"); print(what, mark, out.stat().st_size, "bytes")
