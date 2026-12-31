"""The workbench for a rented TPU: python build_bench.py OUT_FOLDER -> notebook, job and the folder `bench` with everything the first steps need. Later steps are simply put into the folder while the machine runs; a file STOP ends it."""
import json, shutil, sys; from pathlib import Path
HERE = Path(__file__).resolve().parent; P = Path("SCRATCH/home"); CELL = '''import os, re, sys, time, traceback
os.makedirs("/content/bench", exist_ok=True); G, SEEN, T0, LAST = {"__name__": "bench"}, set(), time.time(), time.time(); print("the workbench is open", flush=True)
while time.time() - T0 < 60 * MINUTES and time.time() - LAST < 60 * IDLE and not os.path.exists("/content/bench/STOP"):
    for f in sorted(n for n in os.listdir("/content/bench") if re.match(r"\\d\\d.*\\.py$", n) and n not in SEEN):
        code = open("/content/bench/" + f, encoding="utf-8").read()
        if not code.rstrip().endswith("# end"): continue      # not all here yet
        SEEN.add(f); t = time.time(); print(f"=== {f}", flush=True)
        try: exec(compile(code, f, "exec"), G); print(f"=== {f} done in {time.time() - t:.0f} s", flush=True)
        except BaseException: print(f"=== {f} FAILED after {time.time() - t:.0f} s", traceback.format_exc()[-1800:], flush=True)
        LAST = time.time(); break
    time.sleep(2)
print("the workbench is closed", flush=True)
'''


def cell(minutes, idle): return f"MINUTES, IDLE = {minutes}, {idle}\n" + CELL


if __name__ == "__main__":
    out = Path(sys.argv[1]); minutes = int(sys.argv[2]) if len(sys.argv) > 2 else 285; b = out / "bench"; shutil.rmtree(b, ignore_errors=True); b.mkdir(parents=True); add = (Path.home() / ".muse-harness/add-on.gguf").read_bytes(); piece = 9900000
    for i in range(0, len(add), piece): (b / f"a-{i // piece:02d}.bin").write_bytes(add[i:i + piece])
    for f in (HERE / "muse4.py", HERE / "write4.py", HERE / "teach4.py", HERE / "round4.py", HERE.parent / "home/home.py", HERE.parent / "home/school.py", P / "tries.jsonl", P / "tpu/problems.jsonl"): shutil.copy(f, b / f.name)
    (b / "manifest.json").write_text(json.dumps({f.name: f.stat().st_size for f in sorted(b.iterdir())})); [shutil.copy(f, b / f.name) for f in sorted((HERE / "bench").glob("*.py"))]
    (out / "workbench.ipynb").write_text(json.dumps(dict(nbformat=4, nbformat_minor=5, metadata={}, cells=[dict(cell_type="code", id="bench", metadata={}, execution_count=None, outputs=[], source=cell(minutes, 45))])), "utf-8")
    (out / "job.json").write_text(json.dumps(dict(notebook=str(out / "workbench.ipynb"), cards=["V6E1"], memory=30000, units=22, keep=40, minutes=minutes + 5, roomy=False, up={}, down={}, bench=str(b), pause=10, log=str(out / "colab.log")), indent=1), "utf-8"); print(len(list(b.iterdir())), "files,", round(sum(f.stat().st_size for f in b.iterdir()) / 1e6), "MB")
