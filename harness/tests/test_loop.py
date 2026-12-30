"""The whole turn without a model: record, copy the harness with a change, play dry in processes of their own, tell the failures."""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "bench"), str(ROOT / "lab"), str(ROOT / "tests")]
import pytest

import loop, run
from test_tape import Script


def test_one_turn(tmp_path):
    meets = [[("bash", {"command": "ls; exit 3"})], "I could not do it."]
    not_ = [[("bash", {"command": "ls"})], "I could not do it."]
    for k, turns in enumerate((meets, not_)):
        run.one("full:checks=off", "messy_sales", 0, tmp_path / "tapes" / str(k), Script(turns), 60, web=False)
    line = next(l for l in (ROOT / "tools.py").read_text("utf-8").splitlines() if "[exit code" in l)
    changes = [{"name": "louder", "why": "test", "edits": [["tools.py", line, line.replace("[exit code", "[FAILED, exit code")]]}]
    (tmp_path / "c.json").write_text(json.dumps(changes), "utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(loop.HERE / "loop.py"), "dry", str(tmp_path / "tapes"), str(tmp_path / "out"), str(tmp_path / "c.json")], capture_output=True, text=True, encoding="utf-8", timeout=80)
    print(r.stdout[-2500:], r.stderr[-1500:])
    assert "ALL DONE" in r.stdout and "without a fork 2, the same result as recorded in 2" in r.stdout
    F = json.loads((tmp_path / "out" / "forks-louder.json").read_text())
    assert len(F) == 1 and list(F.values()) == [1] and next(iter(F)).startswith("0/")
    told = (tmp_path / "out" / "failed.md").read_text("utf-8")
    assert told.count("### messy_sales") == 2 and "exit 3" in told


def test_a_failed_run_is_told_beside_one_that_worked(tmp_path):
    ok = [[("bash", {"command": f"python -c \"import sys; sys.path[:0] = [r'{ROOT / 'bench'}']; from tasks import TASKS; from pathlib import Path; TASKS['messy_sales'].solve(Path('.'))\""})], "Done."]
    for k, turns in enumerate(([[("bash", {"command": "ls"})], "I could not do it."], ok)):
        run.one("full:checks=off", "messy_sales", 0, tmp_path / "tapes" / str(k), Script(turns), 60, web=False)
    (tmp_path / "c.json").write_text("[]")
    subprocess.run([sys.executable, "-X", "utf8", str(loop.HERE / "loop.py"), "dry", str(tmp_path / "tapes"), str(tmp_path / "out"), str(tmp_path / "c.json")], capture_output=True, timeout=80)
    told = (tmp_path / "out" / "failed.md").read_text("utf-8")
    assert told.count("### messy_sales") == 1 and "ANOTHER RUN DID THE SAME JOB" in told and "-> bash {\"command\": \"python -c" in told


def test_a_change_that_does_not_fit_is_refused(tmp_path):
    with pytest.raises(ValueError, match="occurs 0 times"):
        loop.copy_with({"name": "x", "edits": [["tools.py", "this text is nowhere", ""]]}, tmp_path)
