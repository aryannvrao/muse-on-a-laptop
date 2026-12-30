"""Builds 36a (no card): the ladder of contest problems and the proof that its judge is fair. unpack() is also used by terminal/build.py for the G4 notebook."""
import ast, base64, io, json, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; OUT = HERE.parents[1] / "kaggle-queue"; FROM = {"safe_run.py": HERE.parents[2] / "Invention of 24 December/third", "closed.py": HERE.parent / "almost-repaired/src"}


def unpack(*more):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in ("tasks.py", "native.py", "proof.py", "ladder.py", "answers.py", "faults.py", "safe_run.py", "closed.py", *more): z.write(FROM.get(f, HERE) / f, f)
    return f"import base64, io, os, subprocess, sys, zipfile\nzipfile.ZipFile(io.BytesIO(base64.b64decode('{base64.b64encode(buf.getvalue()).decode()}'))).extractall('/tmp/climb')"


if __name__ == "__main__":
    show = "\ndef show(*a):\n    p = subprocess.Popen([sys.executable, '-u', *a], cwd='/tmp/climb', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\n    for line in p.stdout: print(line, end='', flush=True)\n    assert p.wait() == 0, a\n"
    cells = ["""# 36a: a ruler for thinking, and is it fair?
**Purpose:** Muse solves 90 to 95% of all our tasks, so they cannot show whether it thinks better. This ladder has contest problems with an official difficulty from 1600 to 3500. **Source:** open-r1/codeforces, test part (CC-BY 4.0). Only an exam, never training material.
**Needs:** no graphics card, internet. **Time:** 20 to 60 minutes. **Marks, fixed on 28 December before the run:** at least 60 problems on which accepted programs of people pass; at least 80% of the refused programs of people caught there.
**Safety:** all programs run as the user nobody, without network, files or other processes; if a limit does not hold, everything stops first.""",
             unpack() + show + "show('tasks.py', '/tmp/ladder')", "show('proof.py', '/tmp/ladder')\nsubprocess.run('tar -czf /kaggle/working/ladder.tgz -C /tmp/ladder tasks.json sure.json tests', shell=True, check=True)\nprint(os.path.getsize('/kaggle/working/ladder.tgz') // 10**6, 'MB | ALL DONE')"]
    second = ["""# 36b: does the judge of the ladder catch wrong programs?
**Why:** 36a showed that accepted programs of people pass (453 of 471). Refused programs of people do not exist for contests this new. So: one small fault by rule in accepted programs, and programs for the easy version of a problem at the tests of the hard version.
**Needs:** no graphics card, internet. **Time:** 30 to 60 minutes. **Marks:** in faults.py, fixed on 28 December, 03:35, before the run. **Safety:** as in 36a.""", unpack() + show + "show('tasks.py', '/tmp/ladder')\nshow('-c', \"import tasks; tasks.OTHER = 1000; tasks.prepare('/tmp/all')\")", "show('faults.py', '/tmp/ladder', '/tmp/all')\nprint('ALL DONE')"]
    base = json.loads((OUT / "33-compare.ipynb").read_text("utf-8")); import nbformat
    for name, C in (("36a-ladder-proof.ipynb", cells), ("36b-ladder-faults.ipynb", second)):
        for c in C[1:]: ast.parse(c)
        nb = dict(base, cells=[dict(base["cells"][0], id="cell-0", source=C[0])] + [dict(base["cells"][1], id=f"cell-{i}", source=c) for i, c in enumerate(C) if i], metadata=dict(base["metadata"], kaggle={"accelerator": "none", "isGpuEnabled": False, "isInternetEnabled": True}))
        nbformat.validate(nbformat.from_dict(nb)); (OUT / name).write_text(json.dumps(nb, indent=1), "utf-8", newline="\n"); print("built", name, (OUT / name).stat().st_size // 1024, "KB")
