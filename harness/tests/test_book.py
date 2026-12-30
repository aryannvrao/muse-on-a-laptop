"""The open book: the whole folder read in advance, a state on disk, changed files named in the first message. The engine is a stand-in."""
import json, re, time

import pytest

import book as K, engine as eng
from test_shift import A, Fake, LONG, S, a, run      # noqa: F401  (a is the fixture)


@pytest.fixture
def disk(a, monkeypatch):
    def slot(self, action, name=None, timeout=60):
        f = eng.HOME / "saved" / (name or "none"); calls.append((self.lane, action, name))
        if action == "save": f.write_bytes(b"state")
        return not str(name).startswith("book-") or f.exists()
    calls = []; monkeypatch.setattr(Fake, "slot", slot); monkeypatch.setattr(Fake, "start_key", lambda self, m, t, e: f"{len(json.dumps(t))}-{e}")
    for n in "abcd": (a.work / f"{n}.py").write_text(f"def {n}_first(x):\n    return x + 1\n" + "# filler filler\n" * 700)
    (a.work / ".env").write_text("KEY=hidden-secret\n"); return calls


def steps(): return [m[1]["content"] for lane, m in Fake.seen if lane and "whole work folder" in m[-1]["content"][:60]]


def test_reads_all_and_starts_from_it(a, disk):
    Fake.main = [LONG, "seven"]; Fake.second = ["twenty", "SAME"] + ["OK"] * 9
    s = run(a, "What is the limit?"); T = steps(); assert len(T) > 3 and all(y.startswith(x) for x, y in zip(T, T[1:])) and T[-1].endswith("with OK.") and "hidden-secret" not in T[-1]
    b = K.Book(eng.HOME, a.work); assert b.ready(a.engine.start_key(s.agent.messages, s.agent.specs, s.agent.effort)) and b.news() == "" and "4 files, 100%" in b.about() and len(s.agent.messages) == 3
    Fake.second = ["x", "SAME"]; q = run(a, "What does a_first do?"); m = q.agent.messages; assert [x["role"] for x in m] == ["system", "user", "assistant", "user", "assistant"] and m[1]["content"] == T[-1] and m[2]["content"] == "OK"
    assert "a_first do?" in m[3]["content"] and "Date: " in m[3]["content"] and (0, "restore", b.state) in disk and len(steps()) == len(T)      # not read a second time
    assert any("read this folder in advance (4 files)" in e.get("text", "") for e in q.events)


def test_changes_are_told(a, disk):
    Fake.main = [LONG, "nine"]; Fake.second = ["twenty", "SAME"] + ["OK"] * 9; run(a, "What is the limit?")
    (a.work / "b.py").write_text("def b_new():\n    return 9\n"); (a.work / "c.py").unlink(); Fake.second = ["x", "SAME"] + ["OK"] * 9
    q = run(a, "And now?"); t = q.agent.messages[3]["content"]; assert "b.py (as it is now)" in t and "b_new" in t and "No longer there: c.py" in t and "a_first" not in t.split("Date:")[1].split("And now")[0].replace("a.py", "")
    for n in "ad": (a.work / f"{n}.py").write_text("y = 1\n" * 4000)
    assert K.Book(eng.HOME, a.work).news() is None      # too much: read again first
    Fake.main = [LONG]; Fake.second = ["x", "SAME"] + ["OK"] * 20; q = run(a, "Third?"); assert len(q.agent.messages) == 3 and "y = 1" in steps()[-1]


def test_other_thinking_level_or_switch_off_starts_plain(a, disk):
    Fake.main = [LONG, "one", "two"]; Fake.second = ["twenty", "SAME"] + ["OK"] * 9; run(a, "What is the limit?")
    s = a.new(str(a.work)); s.info["think"] = "low"; Fake.second = ["x"] * 30; run(a, "Q", s); assert len(s.agent.messages) == 3
    a.settings["shift"] = "off"; assert len(run(a, "Q2").agent.messages) == 3


def test_stops_and_goes_on(a, disk):
    b = K.Book(eng.HOME, a.work); stop = S.Once(); e = Fake(1, 1)
    class Agent: messages, specs, effort = [{"role": "system", "content": "s"}], [], "xhigh"
    Fake.second = ["OK", lambda m: (stop.set(), "OK")[1]] + ["OK"] * 9; assert b.read(e, Agent, 60000, stop) == "stopped" and 0 < b.d["done"] < len(b.d["text"])
    n = len(steps()); c = K.Book(eng.HOME, a.work); assert c.d["done"] == b.d["done"]; assert c.read(e, Agent, 60000, S.Once()) == "ready" and len(steps()[n]) > len(steps()[0]) and (1, "restore", b.state) in disk
    assert c.read(e, Agent, 60000, S.Once()) == "ready" and c.read(e, Agent, 3000, S.Once()) == "too big"
    for n in "bcd": (a.work / f"{n}.py").unlink()
    assert c.read(e, Agent, 60000, S.Once()) == "small"; c.forget(); assert not (eng.HOME / "saved" / b.state).exists() and K.Book(eng.HOME, a.work).d is None


def test_a_new_day_is_told_and_costs_nothing(a, disk, monkeypatch):
    Fake.main = ["short", "short"]; a.settings["shift"] = "off"; s = run(a, "Hi", wait=False); assert "Today is" not in s.agent.messages[1]["content"]; s.info["day"] = "2020-01-01"; run(a, "Again", s, wait=False); assert re.match(r"\[Today is \d{4}-\d\d-\d\d\.\]\n\nAgain", s.agent.messages[3]["content"])
    monkeypatch.undo(); e = eng.Engine(1); k = e.start_key([{"role": "system"}], [], "xhigh"); assert eng.NO_DATE == {"current_date": ""} and k.startswith("start-")
