"""The second shift: a blind second answer, contradictions looked up, notes tied to exact words. The engine is a stand-in."""
import json, re, sys, threading, time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import app as A
import desk, shift as S
import engine as eng
from test_app import call

LONG = "The limit is 20 seconds. " * 20


class Fake:
    """lane 0 plays `main`; lane 1 plays `second`. An entry: text, (tool, args), or a function of the messages."""
    main, second, seen, tools = [], [], [], []
    hold = None

    def __init__(self, port=1, lane=0):
        self.port, self.lane = port, lane

    healthy = lambda self: True
    asleep = lambda self: False
    down = lambda self: True
    up = lambda self: 0
    running_lanes = lambda self: None
    start_key = lambda self, *a: "start-x.bin"
    slot = lambda self, *a, **k: True

    def chat(self, messages, tools=None, effort="high", max_tokens=0, think_max=0, temperature=None, on=lambda *a: None, stop=None):
        Fake.seen.append((self.lane, json.loads(json.dumps(messages)))); Fake.tools.append((self.lane, tools))
        if self.lane and Fake.hold:
            while not stop.is_set(): time.sleep(.01)
        x = (Fake.second if self.lane else Fake.main).pop(0) if not (stop and stop.is_set()) else ""
        x = x(messages) if callable(x) else x
        m = {"role": "assistant", "content": x if isinstance(x, str) else ""}
        if not isinstance(x, str):
            m["tool_calls"] = [{"id": f"c{len(Fake.seen)}", "type": "function", "function": {"name": x[0], "arguments": json.dumps(x[1])}}]
        if m["content"]: on("text", m["content"])
        return {"message": m, "finish": "stopped" if stop and stop.is_set() else "stop", "timings": {"prompt_n": 10, "predicted_n": 300, "predicted_per_second": 12.0, "cache_n": 100}, "seconds": .1}


@pytest.fixture
def a(tmp_path, monkeypatch):
    for m in (A.eng, S.eng): monkeypatch.setattr(m, "Engine", Fake)
    monkeypatch.setattr(A, "HOME", tmp_path / "home"); monkeypatch.setattr(eng, "HOME", tmp_path / "home"); monkeypatch.setattr(A, "SESSIONS", tmp_path / "home/sessions")
    monkeypatch.setattr(eng, "LANES", 4); monkeypatch.setattr(eng, "CTX", 65536)
    monkeypatch.setattr(S, "on_mains", lambda: True); monkeypatch.setattr(S, "full_screen", lambda: False)
    Fake.main, Fake.second, Fake.seen, Fake.tools, Fake.hold = [], [], [], [], None
    (tmp_path / "home/saved").mkdir(parents=True); (tmp_path / "work").mkdir()
    x = A.App(); x.settings["shift"] = "on"; x.work = tmp_path / "work"
    yield x
    x.shift.end()


def run(a, text, s=None, wait=True):
    s = s or a.new(str(a.work)); s.send(text); end = time.time() + 20
    while time.time() < end and (s.state != "idle" or wait and (not a.shift.thread or a.shift.thread.is_alive())): time.sleep(.02)
    return s


def twin(s): return next((e for e in reversed(s.events) if e["k"] == "twin"), None)


def test_same_answer(a):
    Fake.main, Fake.second = [LONG], ["Twenty seconds.", "SAME"]
    s = run(a, "What is the limit?"); assert twin(s)["state"] == "same"
    blind = Fake.seen[1][1]; assert LONG.strip() not in json.dumps(blind) and blind == Fake.seen[0][1]      # the same start, word for word, and not the answer
    assert Fake.tools[1][1] == Fake.tools[0][1]            # the same tool list, so that the engine shares what was read
    assert s.events[-1]["k"] == "twin" and not (s.dir / "helpers").exists() or not list((s.dir / "helpers").iterdir())


def test_contradiction_is_looked_up(a):
    (a.work / "a.py").write_text("LIMIT = 30\n")
    def pair(m):
        first = m[0]["content"].index(LONG.strip()[:20]) < m[0]["content"].index("Thirty"); pair.mine = "A" if first else "B"
        x, y = ("20 s", "30 s") if first else ("30 s", "20 s"); return f"DIFFERENT: the limit | A: {x} | B: {y}"
    other = lambda: "B" if pair.mine == "A" else "A"
    Fake.main, Fake.second = [LONG, "ok"], ["Thirty seconds.", pair, ("read", {"path": "a.py"}), lambda m: f"I looked.\nPOINT 1: {other()} | a.py line 1 says LIMIT = 30"]
    s = run(a, "What is the limit?"); t = twin(s)
    assert t["state"] == "fixed" and t["points"][0] | {} == {"what": "the limit", "said": "20 s", "other": "30 s", "verdict": "other", "why": "a.py line 1 says LIMIT = 30"}
    assert "second look" in s.agent.messages[-1]["content"] and "30 s" in s.agent.messages[-1]["content"]
    run(a, "thanks", s, wait=False); assert "second look" in json.dumps([m for lane, m in Fake.seen if lane == 0][-1])


@pytest.mark.parametrize("line, state", [("POINT 1: {mine} | proof", "kept"), ("POINT 1: OPEN | nothing found", "open"), ("no line at all", "open"), ("**POINT 1:** NEITHER | it is 40", "fixed")])
def test_verdicts(a, line, state):
    def pair(m): pair.mine = "A" if m[0]["content"].index(LONG[:20]) < m[0]["content"].index("Thirty") else "B"; return "DIFFERENT: limit | A: x | B: y"
    Fake.main, Fake.second = [LONG], ["Thirty.", pair, lambda m: line.format(mine=pair.mine)]
    s = run(a, "What is the limit?"); assert twin(s)["state"] == state


def test_the_second_muse_only_looks(a):
    (a.work / "b.txt").write_text("x")
    out = []
    Fake.main = [LONG]; Fake.second = [("write", {"path": "new.txt", "content": "x"}), ("bash", {"command": "rm b.txt"}), ("bash", {"command": "cat b.txt"}), lambda m: out.extend(x["content"] for x in m if x["role"] == "tool") or "done", "SAME"]
    run(a, "Look"); assert not (a.work / "new.txt").exists() and (a.work / "b.txt").exists()
    assert "only look" in out[0] and "Not run" in out[1] and "x" in out[2]


def test_a_new_message_stops_it(a):
    Fake.hold = True; Fake.main, Fake.second = [LONG, "Hello"], []
    s = run(a, "What is the limit?", wait=False); time.sleep(.6); assert a.shift.doing and twin(s)["state"] == "running"
    t = time.time(); run(a, "Hi", s, wait=False); assert time.time() - t < 3
    assert twin(s)["state"] == "stopped" and s.events[-1]["k"] == "done" and not a.shift.doing


def test_when_it_works_by_itself(a, monkeypatch):
    Fake.main = [LONG]; a.settings["shift"] = "off"; s = run(a, "a", wait=False); time.sleep(.5); assert not twin(s)
    a.settings["shift"] = "on"; monkeypatch.setattr(S, "on_mains", lambda: False); Fake.main = [LONG]; s = run(a, "b", wait=False); time.sleep(.5); assert not twin(s)
    Fake.second = ["same thing", "SAME"]; assert a.shift.start(s, ["check"], by_hand=True); a.shift.thread.join(5); assert twin(s)["state"] == "same"


OLD = "def price(n):\n    return n * 2\n\n\nprint(price(3), price(10))\n"
def test_changed_function_is_written_twice(a):
    (a.work / "p.py").write_text(OLD, newline="\n"); job = "In p.py, from 10 pieces on the price is 1 each."
    Fake.main = [("edit", {"path": "p.py", "old": "    return n * 2", "new": "    return n if n > 10 else n * 2"}), ("bash", {"command": "python p.py"}), LONG, LONG]
    Fake.second = ["```python\ndef price(n):\n    if n >= 10:\n        return n\n    return n * 2\n```", lambda m: "POINT 1: B | the job says from 10 pieces on" if "price(10)" in m[-1]["content"] or "n=10" in m[-1]["content"] else f"POINT 1: OPEN | {m[-1]['content'][-300:]}"]
    s = run(a, job); t = twin(s); assert t["state"] == "fixed" and "10" in t["points"][0]["what"] and "20" in t["points"][0]["said"], t
    assert "n > 10" not in json.dumps([m for lane, m in Fake.seen if lane][0])       # blind


def test_put():
    code = "import os\n\nclass K:\n    def f(self):\n        return 1\n\n    def g(self):\n        return 2\n"
    new = S.put(code, "K.f", "Here:\n```python\nimport re\ndef f(self):\n    return helper()\ndef helper():\n    return 5\n```"); d = {}; exec(new, d); assert d["K"]().f() == 5 and d["K"]().g() == 2
    assert S.put(code, "K.f", "no code") is None and S.put(code, "K.f", "```\ndef (\n```") is None


def test_notes_need_their_words(tmp_path):
    root = tmp_path / "w"; root.mkdir(); (root / "a.py").write_text("X = 1\nLIMIT = 30   # seconds\n" + "y = 2\n" * 60); c = S.Card(tmp_path, root); piece, = c.unread()
    kept, dropped = c.take(piece, "Notes:\n- The limit is 30 seconds | LIMIT = 30 # seconds\n- Invented | LIMIT = 99 # seconds\n- too short | X = 1\nX or | y is always 2 | y = 2 y = 2\n")
    assert (kept, dropped) == (2, 2) and c.notes[1][0] == "X or | y is always 2"; c = S.Card(tmp_path, root); assert "The limit is 30 seconds (a.py:2)" in c.text() and not list(c.unread())
    (root / "a.py").write_text("LIMIT = 40   # seconds\n"); assert S.Card(tmp_path, root).text() == ""       # drops out by itself
    c.forget(); assert not S.Card(tmp_path, root).notes


def test_only_changed_pieces_are_read_again(tmp_path):
    root = tmp_path / "w"; root.mkdir(); f = root / "a.py"; part = lambda n: "".join(f"def f{n}_{i}(x):\n    return x + {n * 1000 + i}\n\n" for i in range(300)); f.write_text(part(1) + part(2) + part(3))
    c = S.Card(tmp_path, root); pieces = list(c.unread()); assert len(pieces) > 2 and all(t.startswith("def ") for _, _, t in pieces) and sum(t.count("def ") for _, _, t in pieces) == 900
    for p in pieces: c.take(p, f"- piece from line {p[1]} | {p[2].splitlines()[1].strip()}")
    assert not list(c.unread()) and len(c.good()) == len(pieces)
    f.write_text(part(1) + part(9) + part(3)); again = list(c.unread()); assert 0 < len(again) < len(pieces) and "9000" in again[0][2] + again[-1][2]
    c.take(again[0], f"- new | {again[0][2].splitlines()[1].strip()}"); assert "new" in [n[0] for n in c.good()]
    (root / ".env").write_text("KEY=abcdefghijk\n" * 50); assert all(n == "a.py" for n, _, _ in S.Card(tmp_path / "other", root).unread())       # never secrets


def test_the_notes_that_fit(tmp_path):
    root = tmp_path / "w"; root.mkdir(); (root / "a.py").write_text("\n".join(f"value_{i} = {i}  # nothing" for i in range(300))); c = S.Card(tmp_path, root)
    c.notes = [[f"Colour number {i} is used by window {i}.", "a.py", f"value_{i} = {i} "] for i in range(200)] + [["The phone waits 77 seconds for an answer of Telegram.", "a.py", "value_250 = 250"]]
    t = c.text("How long does the phone wait for Telegram?"); assert "77 seconds" in t and len(t) < S.LETTERS + 500
    more = c.text("How long does the phone wait for Telegram?", S.LATER, seen="hello"); assert more.count("\n- ") == 1 and "77" in more
    assert c.text("How long does the phone wait for Telegram?", S.LATER, seen=t) == "" and c.text("Thanks!", S.LATER, seen="hello") == "" and S.without(t + "\n\nHow long?") == "How long?"


def test_explore_and_use(a):
    for n in "abcd": (a.work / f"{n}.py").write_text(f"def {n}_first(x):\n    return x + 1\n" + "# filler\n" * 40)
    def note(m): n = re.search(r"File: (\w)", m[-1]["content"])[1]; return f"- {n}_first adds one | def {n}_first(x):"
    Fake.main = [LONG, "ok"]; Fake.second = ["twenty", "SAME", note, note, note, note]
    s = run(a, "What is the limit?"); a.shift.start(s, ["explore"]); a.shift.thread.join(20); assert len(S.Card(eng.HOME, a.work).good()) == 4      # no longer by itself: the notes saved too little (book.py took their place)
    Fake.second = ["x", "SAME"]; s = run(a, "New question about b_first"); assert "b_first adds one (b.py:1)" in s.agent.messages[1]["content"] and not Fake.second
    twin_ = [m for lane, m in Fake.seen if lane][-2]; assert "adds one" not in json.dumps(twin_) and "New question" in json.dumps(twin_)       # the double does not get the notes


def test_basis(a):
    (a.work / "b.txt").write_text("x"); a.settings["shift"] = "off"
    Fake.main = [("read", {"path": "b.txt"}), ("bash", {"command": "cat b.txt"}), ("bash", {"command": "python -c 'print(1)'"}), LONG]
    s = run(a, "x", wait=False); assert s.events[-1]["basis"] == {"read": 2, "ran": 1, "web": 0}
