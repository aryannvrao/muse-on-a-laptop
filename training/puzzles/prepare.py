"""Exam 55, first cell (only Kaggle): the public test MathConstraint at a fixed state, its checker, and three Pythons for programs that a model writes."""
import os, subprocess, sys
from pathlib import Path
assert Path("/kaggle").exists(), "only on Kaggle"
CODE = "687a6d5510f96afdfa7229fc04b230e434e0c792"; SMS = "cf890fda5e9da0f749a40b638998bbbf2a1cd092"; T = Path("/kaggle/tmp"); T.mkdir(exist_ok=True); PY = sys.executable
def sh(c, limit=900):
    r = subprocess.run(["bash", "-c", c], capture_output=True, text=True, timeout=limit, cwd=T); assert r.returncode == 0, (c[:200], r.stdout[-800:], r.stderr[-1500:]); return r.stdout
if not globals().get("ONLY_PYTHONS"):  # row 56 needs neither the public test nor its checker
    sh(f"git clone -q --filter=blob:none --no-checkout https://github.com/vireshpati/Math-Constraint.git mc && cd mc && git sparse-checkout set --no-cone /mathconstraint/ /src/ /configs/ /results/gpt-oss-120b/mc/tools.json /results/gpt-oss-120b/mc/no_tools.json /results/kimi-k2.6/hard/tools.json /results/kimi-k2.6/hard2/tools.json && git checkout -q {CODE}")
    sh("which java || (apt-get update -qq && (apt-get install -y -qq openjdk-17-jre-headless || apt-get install -y -qq default-jre-headless))"); print(sh("java -version 2>&1").split("\n")[0], flush=True)
    sh(f"{PY} -m pip install -q pycsp3 python-sat python-dotenv pyyaml openai 'git+https://github.com/markirch/sat-modulo-symmetries@{SMS}'"); print(sh(f"{PY} -m pip freeze | grep -iE 'pycsp3|python-sat|sms|^openai'").split(), flush=True)
LAPTOP = "numpy scipy pandas matplotlib"; SOLVERS = "python-sat z3-solver==4.13.0.0"  # what the user's Python has today; what the test's authors gave to every model
for name, what in dict(theirs=SOLVERS, ours=f"{LAPTOP} {SOLVERS} sympy mpmath networkx ortools", bare=LAPTOP).items():
  if name != "theirs" or not globals().get("ONLY_PYTHONS"): sh(f"{PY} -m venv --without-pip venv-{name} && {PY} -m pip --python venv-{name}/bin/python install -q {what}" + ("" if name == "bare" else f"; {PY} -m pip --python venv-{name}/bin/python install -q pycosat || echo no pycosat"))  # pycosat has to be built, which may fail
CHECK = "import importlib.util as u; print([k for k in ('numpy', 'z3', 'pysat', 'pycosat', 'sympy', 'mpmath', 'networkx', 'ortools') if u.find_spec(k)])"
for name in sorted(p.name[5:] for p in T.glob("venv-*")): print(name, subprocess.run([f"{T}/venv-{name}/bin/python", "-c", CHECK], capture_output=True, text=True, check=True).stdout.strip(), flush=True)
print("READY", flush=True)
