"""Builds muse_speed.ipynb: which engine settings write the most answers per hour on Kaggle's two GPUs. The bench reports reading (S_PP) and writing (S_TG) speed for 16, 32 and 64 answers at once."""
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE = Path(__file__).parent
answers = nbformat.read(HERE.parent.parent / "muse-finetune/security-coding/muse_write_answers.ipynb", 4)
get = [c.source for c in answers.cells if c.cell_type == "code"][1]
cells = [new_markdown_cell("# Which settings write fastest?"), new_code_cell(get), new_code_cell('''
import re
BENCH = SERVER.parent / "llama-batched-bench"
env = {**os.environ, "LD_LIBRARY_PATH": f"{SERVER.parent}:" + os.environ.get("LD_LIBRARY_PATH", "")}
for name, extra in {"normal": ["-ub", "512"], "ub32": ["-ub", "32"], "ub16": ["-ub", "16"], "ub8": ["-ub", "8"], "row": ["-ub", "512", "-sm", "row"]}.items():
    t = time.time()
    try:
        r = subprocess.run([str(BENCH), "-m", str(MODEL), "-ngl", "999", "-ts", "1,1", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "-c", "65536", "-b", "2048", "-npp", "256", "-ntg", "24", "-npl", "16,32,64", *extra],
                           capture_output = True, text = True, errors = "replace", env = env, timeout = 420)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        out = ((e.stdout or b"") + (e.stderr or b"")).decode("utf-8", "replace") + "\\n(stopped after 7 minutes)"
    print(f"== {name}, {time.time() - t:.0f} s", *re.findall(r".*pipeline parallel.*", out)[:1], sep = "\\n")
    print("\\n".join(l for l in out.splitlines() if l.startswith("|")) or out[-1500:], flush = True)
print("ALL DONE")
''')]
nb = new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"},
                                         "kaggle": {"accelerator": "nvidiaTeslaT4", "isGpuEnabled": True, "isInternetEnabled": True}})
for i, c in enumerate(nb.cells):
    c["id"] = f"cell-{i}"
nbformat.validate(nb)
nbformat.write(nb, HERE / "muse_speed.ipynb")
print("wrote", len(cells), "cells")
