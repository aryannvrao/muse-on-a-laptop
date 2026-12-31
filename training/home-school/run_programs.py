"""Runs the programs that Muse wrote (machine.py) and compares what they print with the answer key. ONLY on Kaggle's processor, never on the laptop.
python run_programs.py PROGRAMS.json      [{"n", "arm", "tool", "text", "answer"}] -> one line each, then a JSON line that starts with RESULT"""
import json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
LIMIT = 120


def prepare(tool, text, folder):
    """-> the command. `python` means Python 3 here, a written file is started by its ending."""
    if tool == "write": p = Path(folder) / ("prog.js" if re.search(r"\bconsole\.log\b", text) else "prog.py"); p.write_text(text, "utf-8"); return ["node" if p.suffix == ".js" else "python3", str(p)]
    return ["bash", "-c", text]


def one(r):
    d = tempfile.mkdtemp(prefix="prog-"); env = dict(PATH=os.environ["PATH"], HOME=d, PYTHONIOENCODING="utf-8")
    try: p = subprocess.run(prepare(r["tool"], r["text"], d), cwd=d, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=LIMIT); out, state = p.stdout, "ran" if p.returncode == 0 else "error"; err = p.stderr
    except subprocess.TimeoutExpired as x: out, err, state = (x.stdout or b"").decode("utf-8", "replace") if isinstance(x.stdout, bytes) else x.stdout or "", "", "slow"
    finally: shutil.rmtree(d, ignore_errors=True)
    seen = re.findall(r"(?<![\d.])\d+(?![\d.]*\d)", out.replace(",", "")); return dict(n=r["n"], state=state, last=bool(seen) and seen[-1] == r["answer"], anywhere=r["answer"] in seen, numbers=len(set(seen)), out=out.strip()[-400:], err=err.strip()[-160:])


if __name__ == "__main__":
    assert os.path.isdir("/kaggle") or os.environ.get("TRY"), "only on Kaggle"
    L = json.load(open(sys.argv[1], encoding="utf-8"))
    with ThreadPoolExecutor(4) as pool: D = list(pool.map(one, L))
    for r, d in zip(L, D): print(r["n"], r["arm"], d["state"], "RIGHT" if d["last"] else "in it" if d["anywhere"] else "wrong", "| key", r["answer"], "|", d["out"][-90:].replace("\n", " / "), "|", d["err"][-90:].replace("\n", " / "), flush=True)
    print("RESULT " + json.dumps([{k: d[k] for k in ("n", "state", "last", "anywhere", "numbers", "out")} for d in D]))
