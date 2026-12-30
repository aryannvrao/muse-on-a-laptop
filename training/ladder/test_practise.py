import json, sys, threading
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import practise, tasks


def row(i, c, title, rating=2100, **k): return dict(id=i, contest_id=c, title=title, rating=rating, executable=True, input_mode="stdio", interaction_format=None, generated_checker=None, generated_tests=20, description="Sum.", output_format="One number.", note="") | k


def test_exam_stays_out():
    R = [row("1/A", "1", "Old one"), row("2/A", "2", "In the exam "), row("9/A", "9", "Same contest"), row("3/A", "3", "Old one"), row("4/A", "4", "Too easy", 1500), row("5/A", "5", "Free form", output_format="Print any of them")]
    got = practise.choose(R, [dict(id="9/B", contest_id="9", title="Other"), dict(id="8/A", contest_id="8", title="in the exam")], 1900, 2400, 10)
    assert len(got) == 1 and got[0]["title"] == "Old one"


def test_run_keeps_thinking_and_question(tmp_path):
    P = [dict(row(f"{i}/A", str(i), f"T{i}"), time_limit=2, memory_limit=256, input_format="", examples=[]) for i in range(6)]; (tmp_path / "tests").mkdir(); (tmp_path / "tasks.json").write_text(json.dumps(P)); [(tmp_path / "tests" / f"{i}-A.json").write_text("[]") for i in range(6)]; n, lock = [0], threading.Lock()
    def talk(port, t, seconds):
        with lock: n[0] += 1; k = n[0]
        if k == 5: raise OSError("gone")
        return dict(text="```cpp\nint main(){}\n```", thinking="hm", end="length" if k % 3 == 0 else "stop", tokens=100, seconds=0.01)
    c, edge = practise.run(tmp_path, 1, 3, 10, tmp_path / "book.jsonl", 4, talk=talk, judge=lambda t, T, code: ("solved", "", 1) if int(t["id"][0]) % 2 else ("wrong", "", 0), prove=lambda: None)
    B = [json.loads(l) for l in open(tmp_path / "book.jsonl", encoding="utf-8")]
    assert len(B) == 23 and all(b["thinking"] == "hm" for b in B) and all(b["question"] for b in B if b["take"] == 0) and c["open"] == 8 and edge >= 1


def test_more_room_counts_only_long_right_answers(tmp_path, capsys):
    import room
    P = [dict(row(f"{i}/A", str(i), f"T{i}", 1900 + 200 * i), time_limit=2, memory_limit=256, input_format="", examples=[]) for i in range(6)]; (tmp_path / "tests").mkdir(); (tmp_path / "tasks.json").write_text(json.dumps(P)); [(tmp_path / "tests" / f"{i}-A.json").write_text("[]") for i in range(6)]
    B = [dict(id=f"{i}/A", arm="Muse", cls="open", end="length") for i in range(5)] + [dict(id="5/A", arm="Muse", cls="open", end="stop"), dict(id="0/A", arm="LongHorizon", cls="solved", end="stop")]; (tmp_path / "l.jsonl").write_text("\n".join(map(json.dumps, B)))
    seen, loads = [], iter([80, 60, 80, 60, 60])
    def talk(port, arm, t, seconds):
        import ladder
        assert ladder.MOST == 30000; seen.append(t["id"]); k = int(t["id"][0]); return dict(text="x", end="stop" if k < 4 else "length", tokens=(9000, 20000, 25000, 12000, 30000)[k], seconds=1)
    early, late = room.main(tmp_path, 1, tmp_path / "l.jsonl", tmp_path / "o.jsonl", talk=talk, judge=lambda t, T, c: ("wrong" if t["id"] == "2/A" else "solved", "", 1), load=lambda p: next(loads), wait=0)
    assert sorted(set(seen)) == ["0/A", "1/A", "2/A", "3/A", "4/A"] and (early, late) == (4, 2) and "[(2100, '1/A')]" in capsys.readouterr().out


def test_keep_and_learn(tmp_path):
    import keep, subprocess, random
    g = random.Random(1); f = tmp_path / "practice.jsonl"; rows = [dict(id=f"{i}/A", rating=1900 + i * 10, take=k, cls="solved" if (i + k) % 3 else "open", why="", question="q" if k == 0 else "", text="t", thinking=" ".join(g.choices(["a", "bü", "∑x"], k=500)), end="stop" if (i + k) % 3 else "length", tokens=9000 + i * 100 + k, seconds=1) for i in range(40) for k in range(4)]
    f.write_text("\n".join(map(json.dumps, rows)) + "\n", encoding="utf-8"); here = Path(keep.__file__).parent
    out = subprocess.run([sys.executable, str(here / "keep.py"), "save", str(f)], capture_output=True, text=True).stdout; nb = tmp_path / "n.ipynb"; nb.write_text(json.dumps(dict(cells=[dict(cell_type="code", outputs=[dict(output_type="stream", text=("hello\n" + out).splitlines(True))])])))
    assert keep.read(keep.texts(nb)[0], tmp_path / "back") == ["practice.jsonl"] and (tmp_path / "back" / "practice.jsonl").read_bytes() == f.read_bytes()
    r = subprocess.run([sys.executable, "-X", "utf8", str(here / "learn.py"), str(f)], capture_output=True, text=True, encoding="utf-8"); assert "MARK right answers >= 150: 106" in r.stdout and "sometimes >= 35: 40" in r.stdout, r.stdout + r.stderr


def test_relay_pairs_unfinished_tries(tmp_path, capsys):
    import relay
    P = [dict(row(f"{i}/A", str(i), f"T{i}", 2000), time_limit=2, memory_limit=256, input_format="", examples=[]) for i in range(36)]; (tmp_path / "tests").mkdir(); (tmp_path / "tasks.json").write_text(json.dumps(P)); [(tmp_path / "tests" / f"{i}-A.json").write_text("[]") for i in range(36)]
    B = [dict(id=f"{i}/A", end="length" if i < 34 else "stop", thinking="RAW THOUGHTS") for i in range(36)]; (tmp_path / "p.jsonl").write_text("\n".join(map(json.dumps, B + B)) + '\n{"id": "0/')
    def talk(port, text, most, effort, seconds):
        if "RAW THOUGHTS" in text: assert effort == "low" and most == 2500; return dict(text="NOTES", thinking="", end="stop", tokens=700, seconds=1)
        if "NOTES" in text: assert most == 14000; return dict(text="good", thinking="", end="stop", tokens=9000, seconds=1)
        assert most == 14700 and "handover" not in text; return dict(text="", thinking="", end="length", tokens=14700, seconds=1)
    say = relay.main(tmp_path, 1, tmp_path / "p.jsonl", tmp_path / "o.jsonl", .05, talk=talk, judge=lambda t, T, c: ("solved", "", 1), load=lambda p: 0, wait=.01, last=2)
    assert say == ("ALIVE", 34, 34, 0) and len(relay.lines(tmp_path / "o.jsonl")) == 68 and "9700" in capsys.readouterr().out


def test_two_first(tmp_path):
    P = [dict(id=f"{i}/A", rating=2000, title="t", description="d", input_format="", output_format="", note="", time_limit=1, memory_limit=256, examples=[]) for i in range(1, 31)]; (tmp_path / "tasks.json").write_text(json.dumps(P)); (tmp_path / "tests").mkdir(); [(tmp_path / "tests" / f"{i}-A.json").write_text("[]") for i in range(1, 31)]; count = {}
    def talk(port, t, seconds):
        n = count[t["id"]] = count.get(t["id"], 0) + 1; i = int(t["id"][:-2]); good = i % 3 == 0 or i % 3 == 1 and n % 2      # every third always right, every third sometimes, every third never
        if i == 6: raise OSError("no answer")
        return dict(text="```cpp\nx\n```" if good else "", thinking="t", end="stop" if good else "length", tokens=9, seconds=0)
    practise.run(tmp_path, 1, 7, 10, tmp_path / "b.jsonl", 2, 2, talk=talk, judge=lambda t, T, code: ("solved", "", 1), prove=lambda: None); R = [json.loads(l) for l in open(tmp_path / "b.jsonl", encoding="utf-8")]; n = {i: sum(r["id"] == f"{i}/A" for r in R) for i in range(1, 31)}
    assert all(n[i] == (0 if i == 6 else 4 if i % 3 == 1 else 2) for i in n), n
    assert sorted(r["take"] for r in R if r["id"] == "4/A") == [0, 1, 2, 3]
