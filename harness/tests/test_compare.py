"""The compare tool: the old and the new version of a changed Python function on the same inputs. All programs here are small and harmless."""
import sys, time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import compare, desk
from test_harness import agent
from tools import SPECS, Tools

CALLS = "\n\nassert True or total([5, 5, 3], 2) or total([1], 9) or total([4, 4, 8, 1], 0)\n"
TOTAL = "def total(prices, off):\n    s = 0\n    for p in prices:\n        s += p\n    return s - off if s > off else 0\n"


@pytest.fixture
def t(tmp_path):
    root = tmp_path / "work"
    root.mkdir()
    asked = []
    x = Tools(root, tmp_path / "state", lambda why, detail: asked.append((why, detail)) or False)
    x.asked = asked
    yield x
    x.close()


def change(t, old, new, name="", calls="", file="shop.py"):
    (t.root / file).write_text(old, "utf-8")
    assert t.run("write", {"path": file, "content": new})[1]
    return t.run("compare", {"path": file, "function": name, "calls": calls})[0]


# ---- differences ----
@pytest.mark.parametrize("old,new,say", [
    ("s > off", "s >= off - 1", "result"),                       # a limit moved by one
    ("s += p", "s += p if p != 8 else 7", "result"),              # only one special value
    ("for p in prices:", "for p in prices[:-1] or prices:", "result"),
    ("return s", "prices.sort()\n    return s", "arguments"),     # changed in place
    ("return s", "print(s)\n    return s", "prints"),
])
def test_quiet_slips_are_found(t, old, new, say):
    out = change(t, TOTAL + CALLS, TOTAL.replace(old, new) + CALLS, "total")
    assert out.startswith("DIFFERENT on ") and "  total([" in out and "  old: " in out and "  new: " in out, out
    assert "not automatically a mistake" in out and (say == "result" or say in out), out


def test_the_same_after_a_clean_up(t):
    out = change(t, TOTAL + CALLS, "def total(prices, off):\n    return max(sum(prices) - off, 0)\n" + CALLS, "total")
    assert out.startswith("Same behaviour on 30") and "3 calls in shop.py" in out and "Speed was not compared" in out, out


def test_a_wanted_change_is_shown_and_not_called_wrong(t):
    out = change(t, "def price(n: int) -> int:\n    return n * 2\n", "def price(n: int) -> int:\n    return n * 3\n")
    assert out.startswith("DIFFERENT") and "price(3)\n  old: 6\n  new: 9" in out and "was it asked for?" in out and "type hints, so some may never occur" in out, out
    assert "wrong" not in out


def test_crash_in_the_new_version(t):
    out = change(t, "def first(xs: list[int]):\n    return xs[0] if xs else None\n", "def first(xs: list[int]):\n    return xs[0]\n")
    assert "DIFFERENT" in out and "first([])\n  old: None\n  new: error IndexError" in out, out


def test_crash_in_the_old_version_is_told_apart(t):
    out = change(t, "def mean(xs: list[int]):\n    return sum(xs) / len(xs)\n", "def mean(xs: list[int]):\n    return sum(xs) / len(xs) if xs else 0\n")
    assert out.startswith("Same behaviour") and "old version failed and the new one does something else" in out and "mean([])\n  old: error ZeroDivisionError" in out, out


def test_a_lost_check_counts_as_a_difference(t):
    out = change(t, "def root(n: int):\n    if n < 0:\n        raise ValueError('negative')\n    return n * n\n", "def root(n: int):\n    return n * n\n")
    assert out.startswith("DIFFERENT") and "root(-1)\n  old: error ValueError: negative\n  new: 1" in out, out


def test_default_and_text_value(t):
    old = "def cut(s: str, n=10, how='end'):\n    if how == 'start':\n        return s[-n:]\n    return s[:n]\n"
    assert "DIFFERENT" in (out := change(t, old, old.replace("n=10", "n=2"))) and "cut('" in out, out
    t.backups.clear()
    out = change(t, old, old.replace("s[-n:]", "s[:-n]"))
    assert "DIFFERENT" in out and "'start'" in out, out


@pytest.mark.parametrize("loop", ["    while True:\n        pass\n", "    while True:\n        try:\n            n = 0\n        except:\n            pass\n", "    return len(str(7 ** 7 ** 11))\n"])
def test_endless_loop_is_ended(t, loop):
    began = time.time()
    out = change(t, "def f(n: int):\n    return n\n", f"def f(n: int):\n    if n == 7:\n        return 7\n{loop}")
    assert "DIFFERENT" in out and "no answer within 2 seconds" in out and time.time() - began < 40, out


# ---- what it cannot judge ----
def test_random_results(t):
    old = "import random\ndef pick(n: int):\n    return random.random() * (n + 1)\n"
    out = change(t, old, old.replace("n + 1", "n + 2"))
    assert out.startswith("Not compared") and "different result each time" in out, out


def test_random_only_in_the_new_version(t):
    out = change(t, "import random\ndef f(n: int):\n    return n\n", "import random\ndef f(n: int):\n    return n + random.random()\n")
    assert out.startswith("DIFFERENT") and "different result each time" in out, out


def test_the_clock_is_named(t):
    old = "import datetime\ndef year(n: int):\n    return datetime.date.today().year + n\n"
    out = change(t, old, old.replace("+ n", "+ n + 0"))
    assert out.startswith("Same behaviour") and "clock" in out, out


@pytest.mark.parametrize("body,what", [
    ("open('note.txt', 'w').write(str(n))", "files"), ("open(__file__).read()", "files"), ("socket.create_connection(('127.0.0.1', 9), 1)", "the network"),
    ("subprocess.run(['cmd', '/c', 'echo'])", "other programs"), ("input()", "the keyboard"), ("os.remove(str(n))", "files")])
def test_files_network_and_programs_are_blocked(t, body, what):
    old = f"import os, socket, subprocess\ndef f(n: int):\n    try:\n        return {body}\n    except OSError:\n        return n\n"
    out = change(t, old, old.replace("return n", "return n + 1"))
    assert out.startswith("Not compared") and what in out and "blocked" in out, out
    assert sorted(x.name for x in t.root.iterdir()) == ["shop.py"]


def test_no_usable_inputs_then_with_examples(t):
    old = "def area(box):\n    return box['w'] * box['h']\n"
    out = change(t, old, old.replace("*", "+"))
    assert out.startswith("Not compared: no usable inputs") and 'calls="area(...)"' in out, out
    out, ok = t.run("compare", {"path": "shop.py", "calls": "area({'w': 2, 'h': 5}); area({'w': 3, 'h': 3})"})
    assert ok and out.startswith("DIFFERENT") and "the given calls" in out and "area({'w': " in out, out
    assert t.run("compare", {"path": "shop.py", "calls": ["area({'w': 2, 'h': 5})"]})[0].startswith("DIFFERENT")


def test_objects(t):
    old = "class Cart:\n    def __init__(self, tax: int):\n        self.tax, self.items = tax, []\n    def add(self, n: int):\n        self.items.append(n)\n        return len(self.items)\n"
    out = change(t, old, old.replace("append(n)", "append(n + self.tax)"), "add")
    assert "DIFFERENT" in out and "Cart(" in out and ").add(" in out and "items=[" in out and "objects with earlier calls were not tried" in out, out


def test_property_and_objects_that_point_at_each_other(t):
    old = "class Node:\n    def __init__(self, n: int):\n        self.n, self.kids = n, []\n        for i in range(3):\n            self.kids.append(Leaf(self))\n    @property\n    def size(self):\n        return len(self.kids) + self.n\nclass Leaf:\n    def __init__(self, up):\n        self.up = up\n"
    assert change(t, old, old.replace("len(self.kids) + self.n", "self.n + len(self.kids)")).startswith("Same behaviour")
    t.backups.clear()
    assert "Node(3).size()\n  old: 6\n  new: 3" in change(t, old, old.replace("len(self.kids) + self.n", "len(self.kids)"))


def test_the_same_error_in_another_way_is_no_difference(t):
    old = "def f(n: int):\n    if n not in (1, 2):\n        raise KeyError(n)\n    return n\n"
    assert change(t, old, "def f(n: int):\n    import fractions\n    return {1: 1, 2: 2}[n]\n").startswith("Same behaviour")


def test_hidden_state_between_calls(t):
    old = "seen = []\ndef f(n: int):\n    seen.append(n)\n    return n\n"
    out = change(t, old, old.replace("return n", "return n if len(seen) < 5 else -1"))
    assert "DIFFERENT" in out and "hidden state" in out, out


def test_async_new_and_unchanged_functions(t):
    assert "async" in change(t, "async def f(n: int):\n    return n\n", "async def f(n: int):\n    return n + 1\n")
    assert "New or renamed: g" in t.run("write", {"path": "shop.py", "content": "def g():\n    return 1\n"})[0] + t.run("compare", {"path": "shop.py", "function": "g"})[0]
    t.run("write", {"path": "new.py", "content": "def f():\n    return 1\n"})
    out, ok = t.run("compare", {"path": "new.py", "function": "f"})
    assert not ok and "new in this task" in out


# ---- limits ----
def test_big_output_and_big_results(t):
    old = "def f(n: int):\n    for i in range(2000):\n        print('x' * 50)\n    return list(range(20000)) + [n]\n"
    assert change(t, old, old.replace("range(2000)", "range(0, 2000)")).startswith("Same behaviour")
    t.backups.clear()
    out = change(t, old, old.replace("[n]", "[n + 1]"))
    assert out.startswith("DIFFERENT") and len(out) < 1500, out


def test_memory_is_limited(t):
    out = change(t, "def f(n: int):\n    return n\n", "def f(n: int):\n    return len(bytearray(3 << 30)) + n\n")
    assert "DIFFERENT" in out and "MemoryError" in out, out


def test_a_process_that_ends_itself(t):
    out = change(t, "import os\ndef f(n: int):\n    return n\n", "import os\ndef f(n: int):\n    if n == 3:\n        os._exit(0)\n    return n\n")
    assert "DIFFERENT" in out and "f(3)\n  old: 3\n  new: the process ended" in out, out


# ---- the file around the function ----
def test_neighbours_scripts_and_kinds_of_values(t):
    (t.root / "pack").mkdir()
    (t.root / "pack" / "__init__.py").write_text("")
    (t.root / "pack" / "units.py").write_text("FACTOR = 3\n")
    (t.root / "tests").mkdir()
    (t.root / "tests" / "test_a.py").write_text("import pytest\nfrom pack.a import f\n@pytest.mark.parametrize('pairs,want', [([(1, 'a'), (2, 'b')], {1}), ([(3, 'c')], set())])\ndef test_f(pairs, want):\n    assert f(pairs, want)\n")
    old = "from __future__ import annotations\nfrom dataclasses import dataclass\nfrom .units import FACTOR\n@dataclass\nclass Out:\n    n: int\ndef f(pairs, want):\n    return [Out(n * FACTOR) for n, name in pairs if n in want]\ndef main():\n    while True:\n        pass\nmain()\n"
    out = change(t, old, old.replace("n * FACTOR", "FACTOR * n"), file="pack/a.py")
    assert out.startswith("Same behaviour on ") and "2 calls in test_a.py" in out, out
    out, _ = t.run("edit", {"path": "pack/a.py", "old": "FACTOR * n", "new": "FACTOR + n"})
    out, _ = t.run("compare", {"path": "pack/a.py"})
    assert "DIFFERENT" in out and "f([(" in out and "Out(n=" in out, out


def test_a_new_version_that_cannot_be_loaded(t):
    old = "import math\ndef f(n: int):\n    return math.floor(n)\n"
    out = change(t, old, old.replace("import math", "import maths"), "f")
    assert out.startswith("The new version can't be run (ModuleNotFoundError"), out


# ---- permission ----
def test_same_ok_as_for_a_program(t):
    old = "import shutil\ndef f(n: int):\n    shutil.rmtree('C:/data')\n    return n\n"
    (t.root / "shop.py").write_text(old)
    t.run("edit", {"path": "shop.py", "old": "return n", "new": "return n + 1"})
    out, ok = t.run("compare", {"path": "shop.py", "function": "f"})
    assert not ok and "not allow" in out and "outside the work folder" in t.asked[-1][0] and "return n + 1" in t.asked[-1][1]
    t.backups.clear()
    (t.root / ".env").write_text("nothing")
    assert "holds secrets" in change(t, "def f(n: int):\n    return open('.env').read()\n", "def f(n: int):\n    return 1\n")


@pytest.mark.parametrize("mode", ["ask", "look"])
def test_modes_of_the_app(tmp_path, mode):
    (tmp_path / "work").mkdir()
    asked, ran = [], []
    d = desk.Desk(tmp_path / "work", tmp_path / "state", lambda why, detail: asked.append((why, detail)) or False, None, tmp_path / "home", None, None, lambda *a: None)
    (d.root / "a.py").write_text("def f(n: int):\n    return n\n")
    assert d.run("write", {"path": "a.py", "content": "def f(n: int):\n    return n + 1\n"})[1]
    d.mode = mode
    out, ok = d.run("compare", {"path": "a.py"})
    assert not ok and ("look-only" in out if mode == "look" else "did not allow" in out)
    assert [w for w, _ in asked] == (["runs a command"] if mode == "ask" else []) and (mode == "look" or "return n + 1" in asked[0][1])
    d.mode = "work"
    assert d.run("compare", {"path": "a.py"})[0].startswith("DIFFERENT") and len(asked) == (mode == "ask")


# ---- how Muse learns of it ----
def test_hint_after_an_edit(t):
    (t.root / "a.py").write_text("X = 1\ndef f(n):\n    return n\ndef g(n):\n    return n\n")
    assert "compare" not in t.run("edit", {"path": "a.py", "old": "X = 1", "new": "X = 2"})[0]
    out = t.run("edit", {"path": "a.py", "old": "def f(n):\n    return n", "new": "def f(n):\n    return n + 1"})[0]
    assert "call compare(path=" in out and 'function="f") now.' in out
    assert "compare" not in t.run("edit", {"path": "a.py", "old": "n + 1", "new": "n + 2"})[0]  # once per task
    assert "compare" not in t.run("write", {"path": "b.py", "content": "def f(n):\n    return n\n"})[0]
    assert "compare" not in desk.HelperTools.specs(t).__repr__()


def test_the_old_version_is_the_one_from_the_start_of_the_task(t):
    out = change(t, "def f(n: int):\n    return n\n", "def f(n: int):\n    return n + 1\n")
    t.run("edit", {"path": "shop.py", "old": "n + 1", "new": "n + 2"})
    assert "f(3)\n  old: 3\n  new: 4" in out and "f(3)\n  old: 3\n  new: 5" in t.run("compare", {"path": "shop.py"})[0]
    agent(t, "Done.")[0].ask("next task")
    assert t.since == 2
    t.run("edit", {"path": "shop.py", "old": "n + 2", "new": "2 + n"})
    assert t.run("compare", {"path": "shop.py"})[0].startswith("Same behaviour")


def test_the_description_is_short():
    d = next(s for s in SPECS if s["function"]["name"] == "compare")["function"]
    assert len(d["description"].split()) <= 25


# ---- findings of the review of 25 December ----
F = "def f(n: int):\n    return n\n"


@pytest.mark.parametrize("top,error", [("LIMIT = int('x')\n", "ValueError"), ("import maths\n", "ModuleNotFoundError")])
def test_a_new_file_that_fails_while_loading_never_passes(t, top, error):
    out = change(t, F, top + F.replace("return n", "return n + 0"), "f")
    assert out.startswith(f"The new version can't be run ({error}"), out


def test_the_same_load_error_in_both_versions_is_named(t):
    old = "import maths, os\nHERE = open(os.getcwd() + '/none.txt')\n" + F
    out = change(t, old, old.replace("return n", "return 0 + n"), "f")
    assert out.startswith("Same behaviour") and "Both versions fail while loading (ModuleNotFoundError" in out, out


def test_a_blocked_action_while_loading_is_told_and_not_called_an_error(t):
    out = change(t, F, "open('log.txt', 'w')\n" + F.replace("return n", "return 0 + n"), "f")
    assert out.startswith("Same behaviour") and "While loading, the file uses files; that was blocked" in out and "top-level code ran" in out, out
    t.backups.clear()
    out = change(t, F, "LOG = open('log.txt', 'w')\nLOG.write('x')\n" + F, "f")
    assert out.startswith("Not compared: while loading, the new version uses files") and "NameError" in out, out


def test_windows_calls_while_loading_are_blocked(t):
    old = f"import ctypes\nX = ctypes.windll.kernel32.CreateDirectoryW({str(t.root / 'made')!r}, None)\n" + F
    out = change(t, old, old.replace("return n", "return 0 + n"), "f")
    assert not (t.root / "made").exists() and "While loading, the file uses other programs; that was blocked" in out, out
    t.backups.clear()
    (t.root / "near.py").write_text(old)
    out = change(t, "import near\n" + F, "import near\n" + F.replace("return n", "return 0 + n"), "f")
    assert not (t.root / "made").exists() and "that was blocked" in out, out


def test_inputs_that_never_ran(t, monkeypatch):
    monkeypatch.setattr(compare, "TOTAL", 3)
    old = "import time\ndef f(n: int):\n    time.sleep(0.05)\n    return n\n"
    out = change(t, old, old.replace("return n", "return 0 + n"))
    assert out.startswith("Not settled: no difference on ") and "inputs never ran (time limit)" in out, out


@pytest.mark.parametrize("old,new,say", [
    ("def f(n: int):\n    x = n\n", "def f(n: int):\n    x = n + 1\n", "All results are the same (None), so this says little."),
    ("def f():\n    return 1\n", "def f():\n    return 2 - 1\n", "Few inputs, so this says little."),
])
def test_little_was_compared(t, old, new, say):
    out = change(t, old, new)
    assert out.startswith("Same behaviour") and say in out, out


def test_changed_in_place_is_not_little(t):
    out = change(t, "def f(xs: list[int]):\n    xs.sort()\n", "def f(xs: list[int]):\n    xs[:] = sorted(xs)\n")
    assert out.startswith("Same behaviour") and "says little" not in out, out


@pytest.mark.parametrize("table,add", [("[]", "T.append({})"), ("{}", "T[n] = {}"), ("set()", "T.add({})")])
def test_lists_and_dicts_of_the_module(t, table, add):
    old = f"T = {table}\ndef f(n: int):\n    {add.format('n')}\n"
    out = change(t, old, old.replace(add.format("n"), add.format("n + 1")))
    assert out.startswith("DIFFERENT on 1 of ") and "old: T = " in out and "new: T = " in out and "of the module are different" in out, out
    t.backups.clear()
    assert change(t, old, old.replace(add.format("n"), add.format("0 + n"))).startswith("Same behaviour"), out


def test_big_random_and_tangled_lists_of_the_module_do_no_harm(t):
    old = "import random, time\nBIG = list(range(200000))\nLOG = []\nclass N:\n    pass\nNET = [N() for _ in range(30)]\nfor x in NET:\n    x.all = NET\ndef f(n: int):\n    LOG.append(random.random())\n    BIG[0] = n\n    return n\n"
    began = time.time()
    out = change(t, old, old.replace("return n", "return 0 + n"), "f")
    assert out.startswith("Same behaviour on ") and time.time() - began < 15, out


def test_a_hidden_field_of_an_own_class(t):
    old = "class P:\n    def __init__(self, n):\n        self.n, self.kind = n, 'a'\n    def to_dict(self):\n        return {'n': self.n}\ndef f(n: int):\n    p = P(n)\n    p.kind = 'b'\n    return p\n"
    out = change(t, old, old.replace("p.kind = 'b'", "p.kind = 'c'"), "f")
    assert out.startswith("DIFFERENT") and "kind='c'" in out, out


def test_a_changed_default_that_every_call_passes(t):
    old = "def top(xs, k=10):\n    return sorted(xs)[:k]\n\nassert True or top([5, 3, 1, 4], 3) or top([1, 2, 9, 7, 8], 4)\n"
    out = change(t, old, old.replace("k=10", "k=2"), "top")
    assert out.startswith("DIFFERENT"), out


@pytest.mark.parametrize("again", [False, True])
def test_a_later_comment_does_not_hide_an_earlier_change(t, again):
    (t.root / "g.py").write_text(F)
    t.run("edit", {"path": "g.py", "old": "return n", "new": "return n + 1"})
    if again:
        t.since = len(t.backups)
    t.run("edit", {"path": "g.py", "old": "def f", "new": "# note\ndef f"})
    if not again:
        t.since = len(t.backups)
    out = t.run("compare", {"path": "g.py", "function": "f"})[0]
    assert out.startswith("DIFFERENT") and "Old = the file before your first edit in this conversation." in out, out
    t.since = len(t.backups)
    t.run("edit", {"path": "g.py", "old": "n + 1", "new": "1 + n"})
    out = t.run("compare", {"path": "g.py", "function": "f"})[0]
    assert out.startswith("Same behaviour") and "Old = the file when this task began. Your earlier changes to f are not in this comparison." in out, out


def test_a_very_long_expression_never_spoils_an_edit(t):
    (t.root / "q.py").write_text("def f(a):\n    return " + " + ".join(["a"] * 1200) + "\n")
    out, ok = t.run("edit", {"path": "q.py", "old": "def f(a):", "new": "def f(a):\n    a = a"})
    assert ok and out.startswith("Changed q.py.") and "Error" not in out, out
    for calls in ({}, {"calls": "f(1)"}):  # which step gives up first depends on the Python version
        out = t.run("compare", {"path": "q.py", **calls})[0]
        assert out.startswith(("Not compared", "Same behaviour")) and "Error" not in out, out
    (t.root / "q.py").write_text("def f(a):\n    return " + " + ".join(["a"] * 100000) + "\n")
    out, ok = t.run("edit", {"path": "q.py", "old": "def f(a):", "new": "def f(a):\n    a = a"})
    assert ok and out.startswith("Changed q.py."), out


def test_the_question_shows_the_change_first(t):
    old = "# git push\n" + "# filler\n" * 3000 + F  # the comment alone asks for an OK
    change(t, old, old.replace("return n", "return n + 1"), "f")
    text = t.asked[-1][1]
    assert text.index("+    return n + 1") < 1000 and text.index("MUSE_NEW") < text.index("MUSE_OLD"), text[:1000]


def test_an_exact_name_comes_first(t):
    old = "def total(n: int):\n    return n\nclass Cart:\n    def total(self):\n        return 1\n"
    assert change(t, old, old.replace("return n", "return n + 1"), "total").startswith("DIFFERENT")


def test_stop_and_the_time_limit_are_told_apart(t, monkeypatch):
    class Later:
        """Stop, pressed after `n` looks."""
        def __init__(self, n):
            self.n = n
        def is_set(self):
            self.n -= 1
            return self.n < 0
    where = (t.root / "a.py", t.root, [])
    for n in (0, 1, 2, 3, 5, 10, 20):
        stop = Later(n)
        out = compare.compare(F, F.replace("n\n", "0 + n\n"), "f", *where, stop)
        assert out == "Not compared: stopped by the user." or n >= 10 and stop.n >= 0, (n, stop.n, out)  # a quick comparison ends before the last looks
    monkeypatch.setattr(compare, "START", 2)
    monkeypatch.setattr(compare, "LATE", "loading it took more than 2 seconds")
    out = change(t, F, "import time\ntime.sleep(5)\n" + F, "f")
    assert out.startswith("Not compared") and "loading it took more than 2 seconds" in out, out


def test_unusable_calls_are_named(t):
    out = change(t, F, F.replace("return n", "return 0 + n"), calls="f(some_name)")
    assert out.startswith("Same behaviour") and "the given calls could not be used; type hints" in out, out
