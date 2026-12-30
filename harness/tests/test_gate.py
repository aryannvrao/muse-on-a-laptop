"""The judge of a harness change: right on made-up runs whose truth is known, and the whole way from recording to verdict with a scripted model."""
import json, random, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "bench"), str(ROOT / "lab"), str(ROOT / "tests")]
import gate, replay, run
from tasks import TASKS
from test_tape import TURNS, Job, Script


def world(rnd, effect, meet=.2, jobs=40, repeats=2, k=2):
    """Runs of an old harness; the change matters in some of them and there adds `effect` to the chance."""
    control, dry, old, new, plain = [], [], [], [], []
    for j in range(jobs):
        p = rnd.betavariate(1, 1)
        for q in range(repeats):
            name, was, hit = f"{j}-{q}", rnd.random() < p, rnd.random() < meet
            row = {"run": name, "task": str(j), "was": was, "was_written": 1000}
            control.append(row | {"ok": was, "fork": None}); dry.append(row | {"fork": 3 if hit else None})
            better = min(1, max(0, p + effect)) if hit else p
            if hit:
                old += [{"run": name, "ok": rnd.random() < p, "written": 1000} for _ in range(k)]; new += [{"run": name, "ok": rnd.random() < better, "written": 1000} for _ in range(k)]
            plain.append(100 * ((rnd.random() < better) - was))
    return gate.judge(control, dry, old, new, say=lambda x: None), sum(plain) / len(plain)


def test_unbiased_and_far_sharper_than_two_full_measurements():
    rnd = random.Random(3)
    R = [world(rnd, .5) for _ in range(150)]
    mean = lambda x: sum(x) / len(x)
    sd = lambda x: (sum((v - mean(x)) ** 2 for v in x) / len(x)) ** .5
    forked, whole = [r["points"] for r, _ in R], [w for _, w in R]
    print(f"forked {mean(forked):.2f} +- {sd(forked):.2f}, two full measurements {mean(whole):.2f} +- {sd(whole):.2f}, kept {mean([r['keep'] for r, _ in R]):.0%}")
    assert abs(mean(forked) - mean(whole)) < 1.2 and sd(forked) < .5 * sd(whole)


def test_a_change_without_effect_is_rarely_kept():
    rnd = random.Random(4)
    assert sum(world(rnd, 0)[0]["keep"] for _ in range(200)) <= 14


def test_from_recording_to_verdict(tmp_path, monkeypatch):
    monkeypatch.setitem(TASKS, "numbers", Job())
    for k in range(3):
        run.one("full:checks=off", "numbers", 0, tmp_path / "tapes" / str(k), Script(TURNS), 60, web=False)
    monkeypatch.setattr(replay.eng, "Engine", lambda lane=0: Script([[("bash", {"command": "echo 1 > out.txt"})], "Done."]))

    def start(out, *a):
        monkeypatch.setattr(sys, "argv", ["replay.py", str(tmp_path / out), str(tmp_path / "tapes"), *a]); replay.main()
        return gate.lines(tmp_path / out)
    control = start("control.jsonl", "dry")
    assert len(control) == 3 and all(r["fork"] is None and r["ok"] for r in control)
    before = run.Tools.run
    changed = lambda self, n, a: (before(self, n, a)[0] + "\n[a hint that misleads]", True) if "mktemp" in str(a) else before(self, n, a)
    monkeypatch.setattr(run.Tools, "run", changed)
    dry = start("dry.jsonl", "dry")
    assert [r["fork"] for r in dry] == [2] * 3 and all(r["saved_words"] == 100 for r in dry)
    (tmp_path / "forks.json").write_text(json.dumps({r["run"]: r["fork"] for r in dry}))
    new = start("new.jsonl", "live", str(tmp_path / "forks.json"), "2", "0:2")
    assert len(new) == 6 and not any(r["ok"] for r in new)
    old = [r | {"ok": True} for r in new]
    v = gate.judge(control, dry, old, new)
    assert v["points"] == -100 and v["forked"] == 3 and not v["keep"]
