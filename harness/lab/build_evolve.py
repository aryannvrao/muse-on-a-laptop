"""Builds 31a (no graphics card: the loop's tests on Linux, new jobs) and 31b (one round of evolve.py with Muse on two T4): python build_evolve.py"""
import base64, io, re, zipfile
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).parent; H, QUEUE = HERE.parent, HERE.parent.parent / "research_notes/Team of 24 December/kaggle-queue"
lab = nbformat.read(QUEUE / "28b-fair-measure.ipynb", 4).cells
first = lab[1].source
LAB = ["practice.py", "job.py", "lab.py", "smoke.py", "mini.py", "pairs.py", "tape.py", "replay.py", "gate.py", "loop.py", "selfwork.py", "evolve.py"]
names = [n for n in zipfile.ZipFile(io.BytesIO(base64.b64decode(re.search(r"PACKED = '([^']+)'", first).group(1)))).namelist() if n not in LAB and not n.startswith("test_")]
TESTS = ["evolve", "loop", "gate", "tape", "harness", "safety", "compare", "browse"]
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for n in names + ["desk.py"] + [f"tests/test_{t}.py" for t in TESTS]:
        z.write(H / n, n)
    for n in LAB:  # on Kaggle all files lie in one folder; job.py is the Linux one
        z.write(HERE / n, n)
unpack = re.sub(r"PACKED = '[^']+'", f"PACKED = '{base64.b64encode(buf.getvalue()).decode()}'", first).replace("show('smoke.py')\n", "").replace("show('bench/tasks.py')", "").rstrip()
check = f"""import re
P = {{t: subprocess.Popen([sys.executable, '-m', 'pytest', '-q', '--tb=short', '-p', 'no:cacheprovider', f'tests/test_{{t}}.py'], cwd='/tmp/harness', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for t in {TESTS}}}
bad = []
for t, p in P.items():
    said = p.communicate()[0]; print('==', t, '|', said.strip().splitlines()[-1], flush=True)
    new = [l[:200] for l in said.splitlines() if l.startswith(('FAILED', 'ERROR')) and not re.search(r'test_asks|test_children_end_with_the_session|test_windows_calls_while_loading', l)]  # those need Windows paths or programs
    if p.returncode: print('\\n'.join(l[:260] for l in said.splitlines() if l.startswith('E  '))[:6000] if new else '   only the ones that need Windows', flush=True)
    if new: bad.append(t); print('NEW FAILURES', *new, sep='\\n   ', flush=True)
print('TESTS PASSED' if not bad else f'TESTS FAILED: {{bad}}', flush=True)"""
jobs = "show('practice.py', '/kaggle/working/gym-new.json', 'train', '120', '312')\nprint('ALL DONE' if not bad else 'JOBS DONE, tests failed')"
import json, sys
extra = json.loads(Path(sys.argv[1]).read_text("utf-8")) if sys.argv[1:] else []  # changes written by hand, same form as for loop.py
go = f"EXTRA = {json.dumps(json.dumps(extra))}\n" + """import glob, json
from pathlib import Path
state = Path('/kaggle/working/state'); state.mkdir(exist_ok=True)
if old := sorted(glob.glob('/kaggle/input/**/state.tgz', recursive=True)):
    subprocess.run(['tar', '-xzf', old[-1], '-C', '/kaggle/working'], check=True)
rows = [json.loads(l) for l in open(state / 'ledger.jsonl')] if (state / 'ledger.jsonl').exists() else []
tapes = state / rows[-1]['next'] if rows and rows[-1].get('next') else Path('/kaggle/input')
file = glob.glob('/kaggle/input/**/gym-new.json', recursive=True)[0]
new = {'names': [f"{j['package']}-{i}" for i, j in enumerate(json.load(open(file)))], 'files': [file], 'per_round': 24, 'extra': json.loads(EXTRA)}
Path('/tmp/new.json').write_text(json.dumps(new)); print(len(rows), 'rounds so far |', len(new['names']), 'new jobs | recordings from', tapes, flush=True)
try:
    show('evolve.py', str(state), str(tapes), '/tmp/new.json', '8', str(SLOTS), '10')
finally:
    engine.terminate()
    for f in state.glob('round-*/by-*.json'):
        for c in json.loads(f.read_text()): print('\\n=====', c['name'], '|', c['why'], '\\n' + c.get('diff', ''), flush=True)
    subprocess.run('tar -czf /kaggle/working/state.tgz -C /kaggle/working state && rm -rf /kaggle/working/state', shell=True)"""


def build(name, cells, gpu):
    for i, c in enumerate(cells): c["id"] = f"cell-{i}"
    for c in cells[1:]: compile(c.source, name, "exec")
    nb = new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"},
                                            "kaggle": {"accelerator": "nvidiaTeslaT4" if gpu else "none", "isGpuEnabled": gpu, "isInternetEnabled": True}})
    nbformat.validate(nb); nbformat.write(nb, QUEUE / name); print("built", name, (QUEUE / name).stat().st_size // 1024, "KB")


build("31a-evolve-check.ipynb", [new_markdown_cell("# 31a: the self-improvement loop on Linux, without Muse\n**Needs:** no graphics card, internet. Runs the loop's tests (a whole round with a made-up model) and makes 120 new repair jobs from packages the comparison never used. **Pass mark:** TESTS PASSED and ALL DONE."),
      new_code_cell(unpack), new_code_cell(check), new_code_cell(jobs)], False)
build("31b-evolve-round.ipynb", [new_markdown_cell("# 31b: one round of the self-improvement loop\n**Needs:** GPU T4 x2, internet. **Attach:** the outputs of 28b (recordings) and 31a (`gym-new.json`), the dataset `muse-concise`, and from round 2 on the output of the last round (`state.tgz`).\n**Only after 29a:** at least 80% of the recordings must repeat exactly. **Mark, fixed before the first round:** a change is kept if it is proven at the forks, gains on the new jobs as well, both together above 0 (95%), and at most 10% more words."),
      new_code_cell(unpack), *[new_code_cell(c.source) for c in lab[2:5]], new_code_cell(go)], True)
build("31c-tests.ipynb", [new_markdown_cell("# 31c: only the tests of 31a again\n**Needs:** no graphics card, internet. **Pass mark:** TESTS PASSED (the tests that need Windows are named and left out)."), new_code_cell(unpack), new_code_cell(check)], False)
