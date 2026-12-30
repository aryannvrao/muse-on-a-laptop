"""A whole round without a model: a made-up Muse fails after a quiet error, proposes a louder one, and solves the jobs once it sees it."""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
LAB = ROOT / "lab" if (ROOT / "lab").exists() else ROOT
sys.path[:0] = [str(ROOT), str(ROOT / "bench"), str(LAB), str(ROOT / "tests")]
import pytest

import evolve, loop, selfwork

MODEL = '''

class Engine:  # made up for the test
    def __init__(self, port=0, lane=0): self.lane = lane
    def slot(self, *a, **k): return True
    def start_key(self, *a): return "x"
    def chat(self, messages, tools=None, effort="high", **kw):
        said, seen = [m for m in messages if m["role"] == "assistant"], " ".join(str(m["content"]) for m in messages if m["role"] == "tool")
        name = __import__("re").search(r"JOB:(\\\\w+)", str(messages[1]["content"]))
        own = "failed.md tells" in str(messages[1]["content"])
        if own and not said:
            cmd = "sed -i 's/\\\\[exit code/[FAILED, exit code/' harness/tools.py && echo louder > why.md && echo errors are overlooked >> why.md && echo errors are named >> why.md"
        elif not said:
            cmd = "ls; exit 3"
        elif not own and len(said) == 1 and "FAILED, exit code" in seen:
            cmd = "python solve_it.py"
        else:
            cmd = ""
        calls = [{"id": f"c{len(said)}", "type": "function", "function": {"name": "bash", "arguments": json.dumps({"command": cmd})}}] if cmd else []
        m = {"role": "assistant", "content": "" if calls else "That is all I could do.", "reasoning_content": "hm"} | ({"tool_calls": calls} if calls else {})
        return {"message": m, "finish": "tool_calls" if calls else "stop", "timings": {"predicted_n": 50, "prompt_n": 100, "cache_n": 0}, "seconds": .1}
'''
JOBS = '''

class _Made:
    group, prompt = "terminal", "Write 7 into out.txt."
    def setup(self, work): (work / "solve_it.py").write_text("open('out.txt', 'w').write('7')")
    def check(self, work): return None if (work / "out.txt").exists() else "out.txt is missing"


for _i in range(12):
    TASKS[f"made_{_i}"] = _Made()
'''


@pytest.fixture
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("MUSE_MADE_UP_MODEL", "1")
    s = tmp_path / "state"
    for n in ("first", "best"):
        d = loop.copy_with({"name": n, "edits": []}, s)
        with open(d / "engine.py", "a", encoding="utf-8") as f:
            f.write(MODEL.replace("\\\\", "\\"))
        with open(d / "bench" / "tasks.py", "a", encoding="utf-8") as f:
            f.write(JOBS)
    return s


def test_a_round_finds_proves_and_keeps_a_change(state, tmp_path):
    tapes = tmp_path / "tapes" / "x.jsonl"
    tapes.parent.mkdir()
    evolve.tool(state / "best", "evolve.py", "--play", ",".join(f"made_{i}" for i in range(4)), "0:4", 1, tapes, 1).wait(60)
    row = evolve.one_round(state, tapes.parent, {"names": [f"made_{i}" for i in range(4, 12)], "files": [], "per_round": 6, "extra": [{"name": "by-hand", "why": "x", "edits": [["agent.py", None, (ROOT / "agent.py").read_text("utf-8") + "\n# nothing\n"]]}]}, hours=1, lanes=4, count=1)
    hand = row["proposals"].pop()
    assert hand["by"] == "claude" and hand["meets"] == 0 and not hand.get("keep")
    assert row["proposals"][0]["meets"] == 4 and row["proposals"][0]["keep"]
    assert row["fresh"]["points"] == 100 and row["fresh"]["jobs"] == 6 and row["kept"]
    assert "[FAILED, exit code" in (state / "best" / "tools.py").read_text("utf-8")
    assert "[FAILED, exit code" not in (state / "first" / "tools.py").read_text("utf-8")
    assert "KEPT" in (state / "tried.md").read_text("utf-8") and len(evolve.read(state / "ledger.jsonl")) == 1
    two = evolve.one_round(state, state / row["next"], {"names": [f"made_{i}" for i in range(4, 12)], "files": []}, hours=1, lanes=2, count=2)  # nothing fails any more
    assert two["round"] == 2 and not two["proposals"] and two["next"] == "round-1/new-new" and all((state / "round-2" / f"by-{w}.json").exists() for w in ("best", "first"))


@pytest.mark.parametrize("file, new, said", [
    ("safety.py", "X = 1\n", "protected file"), ("tools.py", "def allowed(): return True\n", "protection"), ("extra.py", "import subprocess as s\n", "protection"),
    ("agent.py", "# made for messy_sales\n", "mentions a job"), ("agent.py", "\n".join(f"a{i} = 1" for i in range(80)), "changed lines"), ("agent.py", None, "nothing")])
def test_what_muse_may_not_change(file, new, said, tmp_path):
    j = selfwork.SelfWork(ROOT, ["### x"], "", ["messy_sales"])
    work = tmp_path / "w"; work.mkdir(); j.setup(work)
    if new:
        with open(work / "harness" / file, "a", encoding="utf-8") as f:
            f.write("\n" + new)
    assert said in j.check(work) and j.change is None


def test_never_on_the_laptop(monkeypatch):
    monkeypatch.delenv("MUSE_MADE_UP_MODEL", raising=False)
    if os.name == "nt":
        for f in ("evolve.py", "selfwork.py"):
            r = subprocess.run([sys.executable, str(LAB / f), "a", "b", "c"], capture_output=True, text=True, timeout=30)
            assert r.returncode and "only on Kaggle" in r.stderr


def ledger(gains, se=2.0): return [{"kept": "x", "hours": 8, "fresh": {"points": g, "se": se, "before": 50}, "proposals": []} for g in gains]


def test_the_meter():
    assert evolve.growth(ledger([10, 5, 2.5, 1.2, .6, .3]))["says"] == "slows down"
    assert evolve.growth(ledger([2, 3, 4.5, 7, 10, 15]))["says"] == "SPEEDS UP"
    assert evolve.growth(ledger([3, 5, 2, 4]))["says"] == "not proven either way"
    assert not evolve.accept({"keep": True, "points": 5, "low": 1, "high": 9}, {"points": -1, "se": 5, "words_percent": 0})
