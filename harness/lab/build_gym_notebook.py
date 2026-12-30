"""Builds muse_gym.ipynb, which makes practice jobs on Kaggle without a GPU. usage: build_gym_notebook.py TRAIN TEST [SEED]"""
import sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).parent
train, test, seed = sys.argv[1], sys.argv[2], (sys.argv[3:4] or ["1"])[0]
cells = [new_markdown_cell("# Practice gym for Muse\nPuts small bugs into real Python packages and keeps those that the packages' own tests notice. No GPU needed."),
         new_code_cell("%%writefile practice.py\n" + (HERE / "practice.py").read_text("utf-8")),
         new_code_cell("import subprocess, sys\nsubprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *__import__('practice').HELPERS], check=True)\n"
                       "def show(*a):\n    p = subprocess.Popen([sys.executable, '-u', *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)\n    for line in p.stdout:\n        print(line, end='', flush=True)\n    assert p.wait() == 0, a\n"
                       f"show('practice.py', 'gym-test.json', 'test', '{test}', '{seed}')\nshow('practice.py', 'gym-train.json', 'train', '{train}', '{seed}')\nprint('ALL DONE')")]
nb = new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"},
                                         "kaggle": {"accelerator": "none", "isGpuEnabled": False, "isInternetEnabled": True}})
for i, c in enumerate(nb.cells):
    c["id"] = f"cell-{i}"
nbformat.validate(nb)
nbformat.write(nb, HERE / "muse_gym.ipynb")
print("wrote", len(cells), "cells;", train, "train and", test, "test jobs")
