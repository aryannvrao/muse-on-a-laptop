import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import bench
T = dict(id="1/A", rating=2000, title="T", description="add", input_format="", output_format="", note="", time_limit=2, memory_limit=256, examples=[dict(input="1 2", output="3")])
EXP = "EXPERIMENT\nNOTES: try small\n```cpp\nint small;\n```\n```input\n5\n```"; FIN = "FINAL\n```cpp\nint good;\n```"; BAD = "FINAL\n```cpp\nint bad;\n```"


def teller(answers, log):
    A = iter(answers)
    def talk(port, text, most, effort, seconds): log.append((text, most, effort)); a = next(A); return dict(text=a[0], thinking=a[1] if len(a) > 2 else "", end=a[-1] if isinstance(a[-1], str) and a[-1] in ("stop", "length") else "stop", tokens=1000)
    return talk


def lab(code, inputs, seconds): return None if "broken" in code else [("value", "3" if "good" in code else "42") for _ in inputs]


def test_reading():
    assert bench.read(EXP) == ("experiment", "int small;\n", "5\n") and bench.read(FIN)[0] == "final" and bench.read("just words")[0] == "nothing" and bench.read("```cpp\nint x;\n```")[0] == "final"


def test_rounds_carry_notes_and_output():
    log = []; r = bench.solve(1, T, lambda: 99, teller([(EXP, "stop"), ("", "deep thought", "length"), ("handover text", "stop"), (BAD, "stop"), (FIN, "stop")], log), lab)
    assert r["program"] == "int good;\n" and r["words"] == 5000 and r["rounds"] == 4 and r["experiments"] == 1
    assert "(empty)" in log[0][0] and "try small" in log[1][0] and "42" in log[1][0] and "deep thought" in log[2][0] and log[2][2] == "low" and "handover text" in log[3][0] and "expected\n3\ngot value\n42" in log[4][0] and "int bad" in log[4][0]


def test_words_never_exceed_the_limit():
    log = []; r = bench.solve(1, T, lambda: 99, teller([(EXP, "stop")] * 20, log), lab, total=5000); assert r["words"] == 5000 and r["program"] is None and all(m <= 5000 - 1000 * i for i, (_, m, _) in enumerate(log))


def test_verdict_uses_every_problem(tmp_path, capsys):
    P = [T | dict(id=f"{i}/A") for i in range(30)]; (tmp_path / "tests").mkdir(); (tmp_path / "tasks.json").write_text(json.dumps(P)); [(tmp_path / "tests" / f"{i}-A.json").write_text("[]") for i in range(30)]
    (tmp_path / "p.jsonl").write_text("\n".join(json.dumps(dict(id=f"{i}/A", cls="solved" if (i + k) % 2 else "open", tokens=5)) for i in range(30) for k in range(4)))
    say = bench.main(tmp_path, 1, tmp_path / "p.jsonl", tmp_path / "o.jsonl", 60, 28, talk=lambda *a: dict(text=FIN, thinking="", end="stop", tokens=900), judge=lambda t, x, c: ("solved" if "good" in c else "wrong", "", 1), lab=lab)
    assert say == ("ALIVE", 28) and "bench solves 100.0%, an ordinary try 50.0%" in capsys.readouterr().out
