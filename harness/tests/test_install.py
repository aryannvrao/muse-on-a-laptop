"""Everything the installed program imports must be among the parts that install.py copies."""
import ast, sys
from pathlib import Path
N = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(N))
import install


def test_no_part_is_missing():
    own = {p.stem for p in N.glob("*.py")}; todo, seen = ["app", "muse"], set()
    while todo:
        m = todo.pop()
        if m in seen: continue
        seen.add(m); assert f"{m}.py" in install.PARTS, f"{m}.py is needed but not installed"
        for x in ast.walk(ast.parse((N / f"{m}.py").read_text("utf-8"))):
            names = [a.name for a in x.names] if isinstance(x, ast.Import) else [x.module or ""] if isinstance(x, ast.ImportFrom) else []; todo += [n.split(".")[0] for n in names if n.split(".")[0] in own]


def test_every_part_exists(): assert all((N / p).exists() for p in install.PARTS)
