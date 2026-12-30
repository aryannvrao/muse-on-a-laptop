import sys, threading, time
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import engine as E, race


class Lane:
    """A stand-in for the engine: writes `words` words, then ends."""
    def __init__(self, name, words, finish="stop", forced=False, broken=False): self.name, self.words, self.finish, self.forced, self.broken, self.began, self.stopped, self.wrote = name, words, finish, forced, broken, False, False, 0
    def chat(self, messages, tools, effort, on, stop, **more):
        self.began = True
        if self.broken: raise E.EngineError("gone")
        for k in range(self.words):
            if stop.is_set(): self.stopped = True; return dict(message=dict(content=""), finish="stopped", timings={}, seconds=0)
            time.sleep(.0004); self.wrote += 1; on("think", "w")
        return dict(message=dict(content=self.name, reasoning_content="t" + (" I have thought long enough; now the next step." if self.forced else ""), tool_calls=[dict(id="1")]), finish=self.finish, timings={}, seconds=1)


def go(lanes, after=100, **k): r = race.run(lanes[0], lanes[1:], [], after=after, **k); time.sleep(.05); return r


def test_short_thought_runs_alone():
    L = [Lane("a", 50), Lane("b", 5), Lane("c", 5)]; r = go(L); assert r["message"]["content"] == "a" and r["race"]["lanes"] == 1 and not L[1].began


def test_first_to_finish_wins_and_the_others_stop():
    L = [Lane("a", 5000), Lane("b", 200), Lane("c", 5000)]; r = go(L); assert r["message"]["content"] == "b" and r["race"]["winner"] == 1 and r["race"]["how"] == "finished" and L[0].stopped and L[2].stopped and L[0].wrote < 2500


def test_refused_answer_does_not_end_the_race():
    L = [Lane("a", 1500), Lane("bad", 100), Lane("c", 5000)]; r = go(L, good=lambda m: m["content"] != "bad"); assert r["message"]["content"] == "a"
    L = [Lane("bad", 20), Lane("b", 50)]; assert go(L, good=lambda m: m["content"] != "bad")["message"]["content"] == "b"      # refused before the others had joined


def test_a_thought_ended_by_the_limit_waits():
    L = [Lane("a", 300, forced=True), Lane("b", 900)]; assert go(L)["message"]["content"] == "b"
    L = [Lane("a", 300, forced=True), Lane("b", 600, finish="length")]; r = go(L); assert r["message"]["content"] == "a" and r["race"]["how"] == "at the limit"


def test_errors_and_the_users_stop():
    L = [Lane("a", 900), Lane("b", 1, broken=True)]; assert go(L)["message"]["content"] == "a"
    L = [Lane("a", 1, broken=True), Lane("b", 30)]; assert go(L)["message"]["content"] == "b"
    with pytest.raises(E.EngineError): go([Lane("a", 1, broken=True), Lane("b", 1, broken=True)])
    s = threading.Event(); threading.Timer(.2, s.set).start(); L = [Lane("a", 9000), Lane("b", 9000)]; r = go(L, stop=s); assert r["finish"] == "stopped" and all(x.stopped for x in L)


def test_room(): assert race.room(3000, 4, ctx=98304) == 4 and race.room(40000, 4, ctx=98304) == 1 and race.room(20000, 4, ctx=98304) == 2
