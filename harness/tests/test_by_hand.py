"""The hand-written changes for the loop, and the word meter."""
import json, sys, types
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "lab"), str(ROOT / "tests")]
import by_hand, spend
from test_harness import Fake, t  # noqa: F401  (t is the fixture with the tools)


def agent(t, change, *turns):
    m = types.ModuleType("patched_agent"); exec(compile(by_hand.patched(change)["agent.py"], "agent.py", "exec"), m.__dict__); e = Fake(*turns); return m.Agent(e, t, t.state), e


WRITE, RUN, LONG = [("write", {"path": "a.py", "content": "print(1)"})], [("bash", {"command": "python a.py"})], "Done, a.py prints 1. I ran it."


def test_fine_keeps_the_first_answer(t):
    a, e = agent(t, by_hand.CHANGES[0], WRITE, RUN, LONG, "FINE"); r = a.ask("Write a.py that prints 1"); assert r["answer"] == LONG and r["checks"] == 1 and "reply only with: FINE" in e.seen[-1][-1]["content"]


def test_fine_after_a_change_asks_for_the_answer(t):
    a, e = agent(t, by_hand.CHANGES[0], WRITE, RUN, LONG, [("write", {"path": "a.py", "content": "print(2)"})], RUN, "Fine.", "Now it prints 2."); r = a.ask("Write a.py that prints 1")
    assert r["answer"] == "Now it prints 2." and any("You changed files after your answer" in m["content"] for m in e.seen[-1])


def test_a_new_answer_still_counts(t):
    a, _ = agent(t, by_hand.CHANGES[0], WRITE, RUN, LONG, "Fine, but the file is called a.py."); assert a.ask("Write a.py that prints 1")["answer"].startswith("Fine, but")


def test_both_changes_fit_together_and_the_sentence_is_there():
    s = by_hand.patched(by_hand.CHANGES[1])["agent.py"]; assert "get it on the screen first" in s
    for f, old, new in by_hand.CHANGES[0]["edits"]: assert s.count(old) == 1; s = s.replace(old, new)
    compile(s, "agent.py", "exec")


def test_the_meter_counts_every_word_once(tmp_path):
    call = lambda n, a, think="": {"role": "assistant", "content": "", "reasoning_content": think, "tool_calls": [{"id": "1", "function": {"name": n, "arguments": json.dumps(a)}}]}
    M = [{"role": "user", "content": "x"}, call("bash", {"command": "python -m pytest -q 2>&1 | head -n 20"}, "h" * 340), {"role": "tool", "content": "def price(cents, percent):\n1 failed"}, call("write", {"path": "a.py", "content": "def price(cents, percent):\n    return cents - percent"}),
         {"role": "assistant", "content": "Done. " * 20}, {"role": "user", "content": "[automatic reminder, not a test of you] Compare"}, call("bash", {"command": "ls"}), {"role": "assistant", "content": "Done. " * 20}]
    f = tmp_path / "history.jsonl"; f.write_text("".join(json.dumps(m) + "\n" for m in M), "utf-8"); c = spend.spend(f)
    assert c["look"] == pytest.approx(100) and c["answer"] == pytest.approx(120 / 3.4) and c["same"] > 0 and c["check"] > 0 and sum(c[k] for k in spend.IDEAS) == pytest.approx(c["written"])
    assert spend.looks("bash", {"command": "grep -n 'a;b' x.py | head -3"}) and not spend.looks("bash", {"command": "echo 1 > a.txt"}) and not spend.looks("bash", {"command": "python - <<'P'\nprint(1)\nP"})
