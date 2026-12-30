"""python build_reader.py [reverse] [800]: test 43f (800: test 43g) as a Kaggle notebook without a card (reader.py). To be imported into NOTEBOOK, which has 43d's saved answers attached."""
import ast, base64, hashlib, io, json, sys, zipfile
from pathlib import Path
import nbformat
HERE = Path(__file__).resolve().parent; OUT = HERE.parents[1] / "loop/runs/43"; order = "reverse" if "reverse" in sys.argv else "forward"; place = "800" if "800" in sys.argv else "1600"; name = "43g" if place == "800" else "43f"; b = io.BytesIO()
with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z: [z.writestr(zipfile.ZipInfo(f, (2026, 12, 29, 0, 0, 0)), (HERE.parent / f).read_bytes(), zipfile.ZIP_DEFLATED) for f in "one/pairs.py one/stopgo.py small/games.py small/loop.py small/reader.py".split()]
mark = hashlib.sha256(b.getvalue() + (order + place).encode()).hexdigest()[:8]; code = f"""import base64, hashlib, io, os, subprocess, sys, tarfile, time, urllib.request, zipfile
from pathlib import Path
print('BUILD {name} {order} {mark}', os.cpu_count(), 'processors', flush=True); print(subprocess.run("lscpu | grep -E 'Model name|Flags' | grep -o -E 'Model name.*|avx512f|avx512_vnni|amx_int8' | sort -u; free -g | head -2", shell=True, capture_output=True, text=True).stdout, flush=True)
zipfile.ZipFile(io.BytesIO(base64.b64decode('{base64.b64encode(b.getvalue()).decode()}'))).extractall('/tmp/t43f')
x = urllib.request.urlopen('https://github.com/ggml-org/llama.cpp/releases/download/b13792/llama-b13792-bin-ubuntu-x64.tar.gz', timeout=300).read(); assert hashlib.sha256(x).hexdigest() == '7529fb6e7737c5cabea88703ca02d604482d3557c81c079ae6a5c9054fac32b5', 'not the file we know'
tarfile.open(fileobj=io.BytesIO(x)).extractall('/tmp/llama', filter='data'); server = next(Path('/tmp/llama').rglob('llama-server')); print(server, flush=True)
from huggingface_hub import hf_hub_download
model = hf_hub_download('Qwen/Qwen3-1.7B-GGUF', 'Qwen3-1.7B-Q8_0.gguf', revision='90862c4b9d2787eaed51d12237eafdfe7c5f6077', local_dir='/tmp/reader'); print(model, os.path.getsize(model) // 10**6, 'MB', flush=True)
p = subprocess.Popen([sys.executable, '-u', '/tmp/t43f/small/reader.py', str(server), model, '600', '{order}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, LD_LIBRARY_PATH=str(server.parent), PLACE='{place}'))
for line in p.stdout: print(line, end='', flush=True)
assert p.wait() == 0, open('/tmp/server.log').read()[-3000:]
"""
ast.parse(code); cell = lambda i, kind, s: dict(id=f"cell-{i}", cell_type=kind, metadata={}, source=s, **(dict(outputs=[], execution_count=None) if kind == "code" else {}))
nb = dict(cells=[cell(0, "markdown", f"# {name} {order} {mark}: did the lessons change the thinking, or only the handing in?\nNo card. Marks: at the top of reader.py."), cell(1, "code", code)], metadata=dict(kaggle=dict(accelerator="none", isGpuEnabled=False, isInternetEnabled=True, language="python", sourceType="notebook"), kernelspec=dict(display_name="Python 3", language="python", name="python3"), language_info=dict(name="python")), nbformat=4, nbformat_minor=5)
nbformat.validate(nbformat.from_dict(nb)); f = OUT / f"{name}-reader-{order}.ipynb"; f.write_text(json.dumps(nb, indent=1), "utf-8", newline="\n"); print("built", f, mark, len(code))
