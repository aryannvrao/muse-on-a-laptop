"""Builds muse_harness_lab.ipynb. usage: build_lab_notebook.py "MODES" "TASKS" REPEATS [LANES] [HOURS] [MODEL.gguf of an attached notebook]"""
import base64, io, json, sys, zipfile
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).parent; H = HERE.parent
modes, which, repeats = sys.argv[1:4]
sys.argv, extra = [x for x in sys.argv if x != "--add-ons"], "--add-ons" in sys.argv  # with the two add-ons of the app
lanes, hours = (sys.argv[4:5] or ["10"])[0], (sys.argv[5:6] or ["6"])[0]
SUMS = json.loads((H.parent / "muse-finetune/security-coding/llama_sums.json").read_text())
SUMS |= {"model_url": SUMS["model_url"].replace("Q5_K_M", "IQ4_XS"), "model": "be1dfc821e7e89b16e372dff19dd22302385d3dde77ecf9c0e4290695734f9c7"}  # the file the laptop uses
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for f in ["agent.py", "engine.py", "extra.py", "safety.py", "tools.py", "browse.py", "docs.py", "compare.py", "vary.py", "lessons.py", "bench/run.py", "bench/tasks.py", "bench/fair.py", "bench/web_bench.py"]:
        z.write(H / f, f)
    for f in ["practice.py", "job.py", "lab.py", "smoke.py", "mini.py", "pairs.py", "test_mini.py", "tape.py"]:
        z.write(HERE / f, f)
packed = base64.b64encode(buf.getvalue()).decode()
answers = nbformat.read(H.parent / "muse-finetune/security-coding/muse_write_answers.ipynb", 4)
get, start = [c.source for c in answers.cells if c.cell_type == "code"][1:3]
old = get[get.index("SUMS = {"):get.index("def sha256")]
get = get.replace(old, "SUMS = " + json.dumps(SUMS, indent=4) + "\n\n")
if sys.argv[6:]:  # a model that an earlier notebook made, instead of the download
    cut = get.index('subprocess.run(["curl"')
    get = get[:cut] + f"""found = __import__("glob").glob("/kaggle/input/**/{sys.argv[6]}", recursive = True)
assert found, "attach the output of the conversion notebook first"
subprocess.run(["cp", found[0], str(MODEL)], check = True)
print(found[0], sha256(MODEL))
""" + get[get.index('print(f"ready after'):]
start = start.replace('"--cache-ram", "0"]', '"--cache-ram", "0", *ADD_ONS]')
assert "*ADD_ONS]" in start
add_ons = (H.parent / "research_notes/Team of 24 December/training/add_ons_cell.py").read_text("utf-8") if extra else "ADD_ONS = []"
cells = [new_markdown_cell("# Harness lab\nMany Muse agents at once on Kaggle's GPUs, to compare harness settings on small jobs with hidden checks."),
         new_code_cell(f"SLOTS, CTX = {lanes}, 65536\nimport base64, io, os, subprocess, sys, zipfile\nPACKED = '{packed}'\nzipfile.ZipFile(io.BytesIO(base64.b64decode(PACKED))).extractall('/tmp/harness')\n"
                       "os.environ.update(MUSE_PORT='8092', MUSE_CTX=str(CTX), PYTHONPATH='/tmp/harness', PYTHONHASHSEED='0')  # the same order of sets in every start, so that recorded runs can be played again\n"
                       "def show(*a):\n    p = subprocess.Popen([sys.executable, '-u', *a], cwd='/tmp/harness', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\n    for line in p.stdout:\n        print(line, end='', flush=True)\n    assert p.wait() == 0, a\n"
                       "sys.path.insert(0, '/tmp/harness')\nfrom practice import HELPERS\nsubprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *HELPERS, 'mini-swe-agent==3.1.0'], check=True)\nshow('smoke.py')\nshow('bench/tasks.py')"),
         new_code_cell(get), new_code_cell(add_ons), new_code_cell(start),
         new_code_cell(f"show('lab.py', '/kaggle/working/lab.jsonl', {modes!r}, {which!r}, '{repeats}', str(SLOTS), '{hours}')\nengine.terminate()\n"
                       "subprocess.run('tar -czf /kaggle/working/logs.tgz -C /kaggle/working logs && rm -rf /kaggle/working/logs', shell=True)\nprint('ALL DONE')")]
nb = new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"},
                                         "kaggle": {"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True}})
for i, c in enumerate(nb.cells):
    c["id"] = f"cell-{i}"
nbformat.validate(nb)
nbformat.write(nb, HERE / "muse_harness_lab.ipynb")
print(f"wrote {len(cells)} cells, {(HERE / 'muse_harness_lab.ipynb').stat().st_size // 1024} KB; {modes} on {which}, {repeats} times")
