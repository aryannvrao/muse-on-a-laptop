"""Saves result files inside the notebook itself (its printed output stays in Google Drive) and reads them out again. No key, no permission.
python keep.py save FILE...            prints one packed text between KEEP and KEPT, slowly enough for Colab
python keep.py read NOTEBOOK.ipynb OUT_FOLDER"""
import base64, hashlib, io, json, lzma, re, sys, tarfile, time
from pathlib import Path


def pack(files):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w") as t: [t.add(f, arcname=Path(f).name) for f in files]
    return lzma.compress(b.getvalue(), preset=9)


def save(files, line=20000, wait=.03):
    b = pack(files); s = base64.b85encode(b).decode(); print(f"KEEP {len(s)} {hashlib.sha256(b).hexdigest()}", flush=True)
    for i in range(0, len(s), line): print(s[i:i + line], flush=True); time.sleep(wait)
    print("KEPT", flush=True)


def read(text, out):
    text = text.replace("\r", ""); m = re.search(r"^KEEP (\d+) ([0-9a-f]{64})\n(.*?)\nKEPT", text, re.S | re.M); assert m, "nothing kept here"
    s = m[3].replace("\n", ""); assert len(s) == int(m[1]), f"{len(s)} of {m[1]} signs"; b = base64.b85decode(s); assert hashlib.sha256(b).hexdigest() == m[2], "damaged"
    with tarfile.open(fileobj=io.BytesIO(lzma.decompress(b))) as t: t.extractall(out, filter="data"); return t.getnames()


def texts(notebook): return ["".join(o.get("text", [])) for c in json.loads(Path(notebook).read_text("utf-8"))["cells"] for o in c.get("outputs", []) if o.get("output_type") == "stream"]


if __name__ == "__main__":
    if sys.argv[1] == "save": save(sys.argv[2:])
    else: print([read(t, sys.argv[3]) for t in texts(sys.argv[2]) if "\nKEPT" in t])
