"""Builds the notebooks of the self-improvement loop: python build_loop.py CHANGES.json -> 29a (no graphics card) and 29b (two T4 cards)."""
import json, sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

HERE, QUEUE = Path(__file__).parent, Path(__file__).parent.parent.parent / "research_notes/Team of 24 December/kaggle-queue"
changes = json.loads(Path(sys.argv[1]).read_text("utf-8"))
lab = nbformat.read(QUEUE / "28b-fair-measure.ipynb", 4).cells
unpack = lab[1].source.replace("show('smoke.py')\n", "").replace("show('bench/tasks.py')", "").rstrip()
import base64, io, re, zipfile
have = set(zipfile.ZipFile(io.BytesIO(base64.b64decode(re.search(r"PACKED = '([^']+)'", unpack).group(1)))).namelist())
MORE = {n: (HERE / n).read_text("utf-8") for n in ("replay.py", "gate.py", "loop.py", "spend.py", "tape.py")}
assert "tape.py" in have
extra = f"import json\nfrom pathlib import Path\nfor n, s in json.loads({json.dumps(json.dumps(MORE))}).items(): Path('/tmp/harness', n).write_text(s, 'utf-8')\nPath('/tmp/changes.json').write_text({json.dumps(json.dumps(changes))}, 'utf-8')"
listing = "\n".join(f"- **{c['name']}**: {c['why']}" for c in changes) or "- none yet: this run only checks how well recordings repeat, and tells the failures"


def build(name, title, cells, gpu):
    for i, c in enumerate(cells): c["id"] = f"cell-{i}"
    nb = new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"},
                                            "kaggle": {"accelerator": "nvidiaTeslaT4" if gpu else "none", "isGpuEnabled": gpu, "isInternetEnabled": True}})
    nbformat.validate(nb); nbformat.write(nb, QUEUE / name); print("built", name, (QUEUE / name).stat().st_size // 1024, "KB,", len(changes), "changes")


build("29a-loop-dry.ipynb", "", [new_markdown_cell(f"# 29a: the recorded runs, played again without Muse\n**Needs:** no graphics card, internet (packages). **Attach:** the output of 28b (`logs.tgz`, `gym-fair.json`).\n**Mark, fixed on 27 December before any recording existed:** the loop is usable if at least 80% of the runs repeat exactly with the unchanged harness; otherwise the reasons are repaired first.\n{listing}"),
      new_code_cell(unpack), new_code_cell(extra), new_code_cell("show('loop.py', 'dry', '/kaggle/input', '/kaggle/working/loop', '/tmp/changes.json')\nprint(open('/kaggle/working/loop/failed.md').read()[:60000])"),
      new_code_cell("import glob\nif not glob.glob('/kaggle/input/**/tape.jsonl', recursive=True): subprocess.run('mkdir -p /tmp/spend && for f in $(find /kaggle/input -name \"*.tgz\"); do tar -xzf $f -C /tmp/spend; done', shell=True, check=True)\nshow('spend.py', '/kaggle/input', '/tmp/spend')")], False)
if changes:
    build("29b-loop-live.ipynb", "", [new_markdown_cell(f"# 29b: old and new harness go on from the same forks\n**Needs:** GPU T4 x2, internet. **Attach:** the outputs of 28b and 29a and the dataset `muse-concise`.\n**Mark:** a change is kept if the 95% interval of its gain is above 0 and it writes at most 10% more words; then it is confirmed once on new jobs.\n{listing}"),
          new_code_cell(unpack), new_code_cell(extra), *[new_code_cell(c.source) for c in lab[2:5]],
          new_code_cell("subprocess.run('mkdir -p /kaggle/working/loop && cp $(find /kaggle/input -path \"*loop/*.json*\" -maxdepth 6) /kaggle/working/loop/', shell=True, check=True)\nshow('loop.py', 'live', '/kaggle/input', '/kaggle/working/loop', '/tmp/changes.json', '2', str(SLOTS), '5')\nengine.terminate()")], True)
