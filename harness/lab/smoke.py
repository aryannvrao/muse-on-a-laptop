"""Quick check that the harness's tools work on this machine, before the big download."""
import sys, tempfile, time
from pathlib import Path
from tools import Tools
root, state = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
t = Tools(root, state)
run = lambda name, **a: t.run(name, a)
out, ok = run("bash", command="mkdir -p a && cd a && export X=5 && echo hi > f.txt && cat f.txt"); assert ok and "hi" in out, out
out, ok = run("bash", command="echo $X; pwd; python --version"); assert ok and "5" in out and "/a" in out, out
s = time.time(); out, ok = run("bash", command="sleep 60 & sleep 60", timeout=2); assert not ok and time.time() - s < 8, out
out, ok = run("bash", command="python -m http.server 8765", background=True); assert ok and "running" in out, out
out, ok = run("write", path="b.py", content="def f():\n    return 1\n"); assert ok, out
out, ok = run("edit", path=str(root / "a/b.py") if (root / "a/b.py").exists() else str(root / "b.py"), old="return 1", new="return 2"); assert ok, out
out, ok = run("search", pattern="return"); assert ok and "b.py" in out, out
t.close(); print("smoke.py: the tools work here")
