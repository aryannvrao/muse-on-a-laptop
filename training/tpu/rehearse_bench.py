"""The bench files with a tiny invented Muse, on the laptop: python rehearse_bench.py FILE.py...   (finds slips in names and shapes before the rented chip does)"""
import os, sys, time, traceback; from pathlib import Path
os.environ.setdefault("MUSE4_KIND", "bfloat16"); HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "home")]
import numpy as np, home, school, torch, jax, muse4 as M, write4 as T, test_write4 as Y
S = home.Shape; S.wide, S.inner, S.words, S.layers, S.near = Y.WIDE, Y.INNER, Y.WORDS, Y.L, 64; net, _ = Y.tiny(); net.shape, net.used, net.dev, net.kind, net.loaded = S(), lambda: {}, "cpu", torch.float32, 0; g = np.random.default_rng(4); ids = lambda n: [int(x) for x in g.integers(20, 500, n)]
SIGNS = dict(id="signs", take=-1, tail=ids(6), close=[13], eom=5, message=[12], cap=120); K = [str(i % 10).encode() for i in range(512)]; K[13] = b"}$"; STOP = [13]
PROBLEMS = {f"omni/{i}": dict(id=f"omni/{i}", use="learn" if i % 3 else "exam", hard=4., answer=str(i), key=ids(2), start=ids(20 + i % 9)) for i in range(60)}
ROWS = [dict(id=p["id"], take=k, use="learn" if i % 4 else "held", answer=p["answer"], key=p["key"], start=p["start"], thought=[9, 12] + ids(int(g.integers(50, 119))), over=bool(k % 2), said=str(i if k % 2 else i + 1), right=bool(k % 2), chance=.5) for i, p in enumerate(list(PROBLEMS.values())[:12]) for k in range(4)]
G = {k: v for k, v in globals().items() if k in "home school torch np jax M T net SIGNS ROWS PROBLEMS K STOP os sys time".split()} | {"MUSE": "", "__name__": "bench"}
for f in sys.argv[1:]:
    t = time.time(); print("===", f, flush=True)
    try: exec(compile(Path(f).read_text("utf-8").replace("time.time() + 60", "time.time() + 12"), f, "exec"), G); print(f"=== {f} done in {time.time() - t:.0f} s", flush=True)
    except BaseException: print(f"=== {f} FAILED", traceback.format_exc()[-900:], flush=True)
