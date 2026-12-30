"""Builds the two notebooks of the fair comparison: 28a (no graphics card: proves everything and makes the 20 repair jobs) and 28b (the measurement)."""
import ast, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent.parent / "research_notes/Team of 24 December/kaggle-queue"
subprocess.run([sys.executable, HERE / "build_lab_notebook.py", "full,mini", "terminal,lookup,gym-fair.json*20", "2", "10", "7.5", "--add-ons"], check=True)
nb = json.loads((HERE / "muse_harness_lab.ipynb").read_text("utf-8"))
nb["cells"][0]["source"] = """# 28b: our agent against a simple standard harness
**Purpose:** the fair start value: 40 jobs never used for tuning (20 repairs, 10 terminal, 10 look-up), Muse with the two add-ons of the app, in our agent and in the unchanged mini-swe-agent 3.1.0, each job twice.
**Needs:** GPU T4 x2, internet. **Attach:** the output of 28a (`gym-fair.json`) and the dataset `muse-concise`. **Time:** 3 to 7.5 hours.
**Reading, fixed on 27 December before any run:** only a difference whose 95% interval over the jobs leaves out 0 counts as a difference. Our agent has to earn its place: if it is not better in jobs done and not cheaper in words written, its extra parts are taken out one by one."""
(OUT / "28b-fair-measure.ipynb").write_text(json.dumps(nb, indent=1), "utf-8", newline="\n")
first = "".join(nb["cells"][1]["source"])
first = first[:first.index("show('smoke.py')")]
prove = """show('smoke.py')
show('bench/fair.py')
show('test_mini.py')
show('-c', "import sys, re; sys.path.insert(0, 'bench'); from web_bench import Q, one\\nfor q in Q[:5]: r = one(q); print('web', 'yes' if r[1] else 'no', r[2], 'characters', round(r[3], 1), 's |', r[0])")
show('practice.py', '/kaggle/working/gym-fair.json', 'fair', '20', '27')
print('ALL DONE')"""
head = """# 28a: preparation of the fair comparison
**Purpose:** proves the 20 new jobs (each hidden check fails on the untouched folder and passes on the reference), the runner for mini-swe-agent and the web tool, and makes 20 repair jobs from packages never used before. **Needs:** no graphics card, internet on. **Time:** 10 to 25 minutes. **Pass mark:** last line ALL DONE."""
for x in (first, prove):
    ast.parse(x)
nb["cells"] = [dict(nb["cells"][0], source=head), dict(nb["cells"][1], source=first), dict(nb["cells"][1], id="cell-2", source=prove)]
nb["metadata"]["kaggle"] = {"accelerator": "none", "isGpuEnabled": False, "isInternetEnabled": True}
(OUT / "28a-fair-prepare.ipynb").write_text(json.dumps(nb, indent=1), "utf-8", newline="\n")
print("28a and 28b written")
