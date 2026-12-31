"""Notebook for Kaggle's free processor: runs the programs Muse wrote (machine.jsonl). python build_programs.py MACHINE.jsonl OUT.ipynb NAME"""
import hashlib, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; L = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
D = [dict(n=n, arm=r["arm"], tool=r["program"][0], text=r["program"][1], answer=r["answer"]) for n, r in enumerate(L) if r["program"]]; body = json.dumps(D); mark = hashlib.sha256(body.encode()).hexdigest()[:8]
cell = lambda s, k="code": dict(cell_type=k, metadata={}, source=s.splitlines(keepends=True)) | (dict(outputs=[], execution_count=None) if k == "code" else {})
nb = dict(nbformat=4, nbformat_minor=5, metadata=dict(kaggle=dict(accelerator="none", isGpuEnabled=False, isInternetEnabled=False, language="python", sourceType="notebook"), kernelspec=dict(name="python3", display_name="Python 3", language="python")), cells=[cell(f"# {sys.argv[3]} [{mark}]\nPrograms written by Muse, {len(D)} of them. Processor only.", "markdown"), cell("%%writefile run_programs.py\n" + (H / "run_programs.py").read_text("utf-8")), cell("%%writefile programs.json\n" + body), cell("!python run_programs.py programs.json")])
Path(sys.argv[2]).write_text(json.dumps(nb), "utf-8"); print(mark, len(D), "programs of", len(L), "runs,", Path(sys.argv[2]).stat().st_size, "bytes")
