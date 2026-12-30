"""Recorded runs: the unchanged harness plays to the end without a model, a changed one forks exactly where it asks something else."""
import copy, json, sys, time
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "bench"), str(ROOT / "lab")]
import engine as eng
import run
import tape
from tasks import TASKS


class Script:
    """A model that says prepared things; counts how often it was asked."""
    lane, port = 0, 0

    def __init__(self, turns):
        self.turns, self.asked = list(turns), 0

    def slot(self, *a): return True

    def start_key(self, *a): return "x"

    def chat(self, messages, tools=None, effort="high", **kw):
        self.asked += 1
        say = self.turns.pop(0)
        if isinstance(say, Exception):
            raise say
        calls = [{"id": f"c{self.asked}_{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(say)] if isinstance(say, list) else []
        m = {"role": "assistant", "content": "" if calls else say, "reasoning_content": "hm"} | ({"tool_calls": calls} if calls else {})
        return {"message": m, "finish": "tool_calls" if calls else "stop", "timings": {"predicted_n": 50, "prompt_n": 100, "cache_n": 0}, "seconds": .1}


class Job:
    group, prompt = "terminal", "Write the numbers 1 to 3 into out.txt, one per line."

    def setup(self, work): (work / "in.txt").write_text("a\n" * 400)

    def check(self, work): return None if (work / "out.txt").exists() and (work / "out.txt").read_text().split() == ["1", "2", "3"] else "out.txt is wrong"


TURNS = [[("bash", {"command": "pwd; date; ls"})], [("bash", {"command": "sleep 0.2; mktemp; echo 'done in 0.31s'"})], [("bash", {"command": "printf '1\\n2\\n3\\n' > \"$PWD/out.txt\"; cat out.txt"})], "The numbers are in out.txt."]


@pytest.fixture
def recorded(tmp_path, monkeypatch):
    monkeypatch.setitem(TASKS, "numbers", Job())
    r = run.one("full:checks=off", "numbers", 0, tmp_path / "logs", Script(TURNS), 60, web=False)
    assert r["ok"] and r["steps"] == 4
    f = tmp_path / "logs" / r["log"] / "tape.jsonl"
    time.sleep(1.1)  # another clock, another folder, another log name
    return tape.load(f), tmp_path


def play(recorded, turns=(), mode="full:checks=off", **kw):
    t, tmp = recorded
    p = []

    def player(engine, folder, state):
        p.append(tape.Player(engine, t, folder, state, **kw))
        return p[0]
    try:
        r = run.one(mode, "numbers", 0, tmp / f"again{time.time()}", Script(turns) if turns is not None else None, 60, web=t["start"]["web"], play=player)
    except tape.Fork as e:
        r = str(e)
    return r, p[0]


def test_the_unchanged_harness_needs_no_model(recorded):
    r, p = play(recorded, None, dry=True)
    assert r["ok"] and r["steps"] == 4 and p.fork is None and p.i == 4


def test_a_changed_tool_result_forks_there_and_the_model_goes_on(recorded, monkeypatch):
    old = run.Tools.run
    monkeypatch.setattr(run.Tools, "run", lambda self, n, a: (old(self, n, a)[0] + "\n[a new hint]", True) if "mktemp" in str(a) else old(self, n, a))
    r, p = play(recorded, None, dry=True)
    assert r.startswith("message") and p.fork == 2
    s = [[("bash", {"command": "echo 1 > out.txt"})], "Done."]
    r, p = play(recorded, s)
    assert p.fork == 2 and r["steps"] == 4 and not r["ok"]


def test_other_prompt_forks_at_once_and_the_old_harness_can_go_on_from_any_step(recorded):
    r, p = play(recorded, None, mode="full:checks=off+line=0", dry=True)
    assert p.fork == 0
    r, p = play(recorded, [[("bash", {"command": "seq 3 > out.txt"})], "Done."], at=1)
    assert p.fork == 1 and p.why == "asked for" and r["ok"] and r["steps"] == 3


def test_a_new_limit_matters_only_where_an_answer_meets_it(recorded):
    t = recorded[0]
    ask = lambda **kw: tape.Player(None, t, t["start"]["folder"], t["start"]["state"]).other(t["asks"][0]["messages"], t["asks"][0]["tools"], t["asks"][0]["effort"], **({"max_tokens": t["asks"][0]["max_tokens"], "think_max": t["asks"][0]["think_max"], "temperature": None} | kw))
    assert ask() == "" and ask(think_max=60) == "" and ask(think_max=40) == "limits" and ask(think_max=10**6) == "" and ask(max_tokens=49) == "limits" and ask(temperature=.5) == "settings"
    t["asks"][0]["reply"]["message"]["reasoning_content"] = "hm I have thought long enough; now the next step."
    assert ask(think_max=10**6) == "limits"


def test_web_results_and_engine_errors_come_from_the_tape(tmp_path, monkeypatch):
    monkeypatch.setitem(TASKS, "numbers", Job())
    old, n = run.Tools.run, []
    monkeypatch.setattr(run.Tools, "run", lambda self, name, a: (n.append(1) or (f"news number {len(n)}", True)) if name == "web" else old(self, name, a))
    turns = [[("web", {"search": "x"})], eng.EngineError("engine error 400: the request exceeds the available context size"), "Notes: x.", [("bash", {"command": "seq 3 > out.txt"})], "Done."]
    r = run.one("full:checks=off", "numbers", 0, tmp_path / "logs", Script(turns), 60)
    rec = tape.load(tmp_path / "logs" / r["log"] / "tape.jsonl"), tmp_path
    r2, p = play(rec, None, dry=True)
    assert len(n) == 1 and p.fork is None and (r2["ok"], r2["steps"], r2["shortened"]) == (r["ok"], r["steps"], r["shortened"])


def test_a_continued_run_is_a_full_recording_again(recorded):
    r, p = play(recorded, [[("bash", {"command": "seq 3 > out.txt"})], "Done."], at=1)
    f = next(Path(recorded[1]).glob(f"again*/{r['log']}/tape.jsonl"))
    r2, p2 = play((tape.load(f), recorded[1]), None, dry=True)
    assert r2["ok"] and p2.fork is None and r2["steps"] == 3


def test_noise_is_ignored_and_results_are_not():
    m = lambda s: tape.calm({"role": "tool", "content": s})["content"]
    for a, b in (("Python 3.13.16", "Python 3.13.18"), ("total 72\ndrwx------ 3 root root  4096 Dec 27 10:05 .\n-rw-r--r-- 1 root root   893 Dec 27 10:05 a.py", "total 12\ndrwx------ 3 root root 4096 Dec 28 00:05 .\n-rw-r--r-- 1 root root 893 Dec 28 00:05 a.py"),
                 ("2 failed in 0.31s", "2 failed in 1.31s\n[took 12 s]"), ("../muse-gym/tmpj709gkz2/x", "../muse-gym/tmp1gww1z6c/x"), ("time 1.295", "time 2.69")):
        assert m(a) == m(b)
    for a, b in (("-rw-r--r-- 1 root root 893 Dec 27 10:05 a.py", "-rw-r--r-- 1 root root 894 Dec 27 10:05 a.py"), ("total 12 items", "total 13 items"), ("8 passed", "9 passed"), ("0.95", "0.96")):
        assert m(a) != m(b)
