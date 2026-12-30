"""The tests that run by themselves after a change of code."""
import json, sys, time
import pytest
from test_harness import agent, t  # noqa: F401  (t is the fixture)

BAD, GOOD = "def f(x):\n    return x - 1\n", "def f(x):\n    return x + 1\n"
RUN = ("bash", {"command": "cd sub && python -m pytest -q -p no:cacheprovider 2>&1 | tail -5; cd .."})


@pytest.fixture
def w(t):
    (t.root / "sub").mkdir()
    (t.root / "sub/a.py").write_text(BAD)
    (t.root / "sub/test_a.py").write_text("from a import f\ndef test_f():\n    assert f(1) == 2\n")
    return t


def results(a):
    return [m["content"] for m in a.messages if m["role"] == "tool"]


def edit(old, new):
    return ("edit", {"path": "sub/a.py", "old": old, "new": new})


def test_a_failed_and_a_good_change(w):
    a, e = agent(w, [("bash", {"command": "cd sub"})], [("bash", {"command": "python -m pytest -q"})], [("edit", {"path": "a.py", "old": "x - 1", "new": "x - 2"})], [("edit", {"path": "a.py", "old": "x - 2", "new": "x + 1"})], "Repaired.", "Repaired.", "Repaired.", retest=True)
    r = a.ask("Repair f in a.py")
    out = results(a)
    assert "it fails" in out[2] and "assert -1 == 2" in out[2] and "passed (1 passed)" in out[3]
    assert r["retests"] == 2 and w.unchecked == [] and w.last_exit == 0
    assert not any("have not run anything" in m["content"] for m in a.messages if m["role"] == "user")


def test_the_same_failure_is_told_in_one_line(w):
    a, _ = agent(w, [("bash", {"command": "cd sub"})], [("bash", {"command": "python -m pytest -q"})], [("write", {"path": "b.py", "content": "y = 1\n"})], [("write", {"path": "c.py", "content": "z = 1\n"})], "x", "x", "x", retest=True)
    a.ask("Look at sub")
    out = results(a)
    assert "assert 0 == 2" in out[2] and out[3].rstrip().endswith("exactly the same way as before.]")
    assert "b.py" in " ".join(w.unchecked)  # a failed run is no proof


def test_it_stays_silent(w, tmp_path):
    from lessons import Lessons
    turns = [[("bash", {"command": "cd sub"})], [("bash", {"command": "python -m pytest -q"})], [("edit", {"path": "a.py", "old": "x - 1", "new": "x + 1"})], "x", "x", "x"]
    a, _ = agent(w, *turns)  # switched off
    a.ask("Repair f"); assert "The app ran" not in " ".join(results(a))
    (w.root / "sub/a.py").write_text(BAD); w.cwd = w.root; w.mode = "ask"
    a, _ = agent(w, *turns, retest=True)
    a.ask("Repair f"); assert "The app ran" not in " ".join(results(a))
    (w.root / "sub/a.py").write_text(BAD); w.cwd = w.root; w.mode = "work"
    b, _ = agent(w, turns[0], turns[1], [("edit", {"path": "a.py", "old": "x - 1", "new": "x +"})], [("write", {"path": "note.md", "content": "x"})], [("edit", {"path": "a.py", "old": "x +", "new": "x + 1"}), ("bash", {"command": "python -m pytest -q"})], "x", "x", "x", retest=True)
    b.ask("Repair f"); assert "syntax error" in results(b)[2] and "The app ran" not in " ".join(results(b)[2:3] + results(b)[4:])


def test_slow_tests_run_once_and_never_again(w, monkeypatch):
    import agent as ag
    monkeypatch.setattr(ag, "QUICK", 1)
    a, _ = agent(w, [("bash", {"command": "cd sub"})], [("bash", {"command": "python -m pytest -q"})], [("write", {"path": "test_slow.py", "content": "import time\ndef test_s():\n    time.sleep(30)\n"})], [("write", {"path": "b.py", "content": "y = 1\n"})], "x", "x", "x", retest=True)
    t0 = time.time(); a.ask("Add a test")
    assert a.tests is False and "The app ran" not in " ".join(results(a)) and time.time() - t0 < 15
    assert not w.last_exit or w.last_exit == 1


def test_the_command_of_an_earlier_session(w, tmp_path):
    from lessons import Lessons
    L = Lessons(w.root, tmp_path / "home"); L.tests = ["python -m pytest -q sub"]
    a, _ = agent(w, [("edit", {"path": "sub/a.py", "old": "x - 1", "new": "x + 1"})], "x", "x", "x", retest=True, lessons=L)
    a.ask("Repair f"); assert "passed (1 passed)" in results(a)[0]
    L.tests = ["rm -rf build && pytest"]; (w.root / "sub/a.py").write_text(BAD)
    a, _ = agent(w, [("edit", {"path": "sub/a.py", "old": "x - 1", "new": "x + 1"})], "x", "x", "x", retest=True, lessons=L)
    asked = []; w.ask = lambda *x: asked.append(x) or False
    a.ask("Repair f"); assert "The app ran" not in results(a)[0] and not asked


def test_folder_and_settings_stay_as_they_were(w):
    a, _ = agent(w, [RUN], [("bash", {"command": "export A=1; mkdir -p other; cd other"})], [("write", {"path": "x.py", "content": "q = 1\n"})], "x", "x", "x", retest=True)
    a.ask("Go on"); assert w.cwd.name == "other" and w.env.get("A") == "1" and (w.root / "other/x.py").exists()
