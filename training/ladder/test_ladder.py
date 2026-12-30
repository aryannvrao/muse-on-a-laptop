"""Tests with invented problems and a stand-in for Muse. No C++ program runs here, the judge is replaced; native.prove() and proof.py try the real one on Kaggle."""
import json, random, re, sys, time
from pathlib import Path
import pytest
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parents[2] / "Invention of 24 December/third"), str(HERE.parent / "almost-repaired/src")]
import answers, faults, ladder, native, tasks


def row(i, rating, **k): return dict(id=f"{i}/A", contest_id=str(i), index="A", title=f"T{i}", rating=float(rating), executable=True, input_mode="stdio", interaction_format=None, generated_checker=None, generated_tests=20, description="Count.", output_format="One number.", note=None, input_format="n", examples=[dict(input="1", output="1")], time_limit=2.0, memory_limit=256.0, official_tests=[]) | k


def test_only_fair_problems_and_every_step_in_turn():
    R = [row(i, 1600 + 100 * (i % 20)) for i in range(60)] + [row(90, 1500), row(91, 2000, output_format="Print any of them."), row(92, 2000, generated_checker="x"), row(93, 2000, generated_tests=0), row(94, 2000, title="T1"), row(95, None or 2000, interaction_format="ask")]
    P = tasks.pick(R); n = len({tasks.step(r["rating"]) for r in P}); assert len(P) == 60 and len({r["title"] for r in P}) == 60 and n == 9
    assert [tasks.step(r["rating"]) for r in P[:9]] == list(range(1600, 3201, 200)); assert P == tasks.pick(R[::-1]) or {r["id"] for r in P} >= {r["id"] for r in tasks.pick(R[::-1])} - {"94/A"}
    assert {r["id"] for r in tasks.pick(R, {"3/A", "4/A"})} == {"3/A", "4/A"}


def test_biggest_tests_and_some_by_lot(tmp_path):
    pa = pytest.importorskip("pyarrow"); import pyarrow.parquet as pq
    rows = [dict(problem_id=p, input="x" * (n + 1), output="y", test_i=n) for p in ("1/A", "1/B") for n in range(40)] + [dict(problem_id="1/A", input="x" * (tasks.MOST + 1), output="y", test_i=99)]
    pq.write_table(pa.Table.from_pylist(rows), tmp_path / "t.parquet"); T = tasks.choose(tmp_path / "t.parquet", {"1/A"})
    assert set(T) == {"1/A"}; L = [len(t["input"]) for t in T["1/A"]]; assert L[-3:] == [38, 39, 40] and len(L) == len(set(L)) == 10


def test_height_finds_the_truth_and_exists_at_the_ends():
    r = random.Random(2); R = [dict(rating=d, cls="solved" if r.random() < 1 / (1 + 10 ** ((d - 2450) / 400)) else "wrong") for d in [1600 + 200 * (i % 9) for i in range(1800)]]
    assert abs(ladder.height(R) - 2450) < 60 and ladder.height([dict(rating=3000, cls="solved")] * 5) > 3000 and ladder.height([dict(rating=1600, cls="wrong")] * 5) < 1600


def stand_in(better):
    def talk(port, arm, t, seconds):
        r = random.Random(t["id"] + arm["model"]); time.sleep(.001); ok = r.random() < 1 / (1 + 10 ** ((t["rating"] - 2400 - better * (arm["model"] == "b")) / 400))
        return dict(text=f"```cpp\n{'right' if ok else 'wrong'}\n```", end="stop" if r.random() < .95 else "length", tokens=1000, seconds=.001)
    return talk


@pytest.mark.parametrize("better", [0, 600])
def test_whole_ladder(tmp_path, monkeypatch, better):
    monkeypatch.setattr(native, "prove", lambda: None); monkeypatch.setattr(native, "judge", lambda t, T, code: ("solved", "", 1) if code.strip() == "right" else ("wrong", "another answer", 0)); (tmp_path / "tests").mkdir(); P = tasks.pick([row(i, 1600 + 100 * (i % 20)) for i in range(400)]); (tmp_path / "tasks.json").write_text(json.dumps(P))
    for t in P: (tmp_path / "tests" / (t["id"].replace("/", "-") + ".json")).write_text("[]")
    out = ladder.main(tmp_path, 0, 8, 10, dict(a=dict(model="a"), b=dict(model="b")), book=str(tmp_path / "book.jsonl"), talk=stand_in(better)); m, lo, hi = out["b", "all"]
    assert (lo > 0 and out["b"][0] - out["a"][0] > 300) if better else lo < 0 < hi; R = [json.loads(l) for l in open(tmp_path / "book.jsonl")]; assert len({(r["id"], r["arm"]) for r in R}) == len(R) and all(r["cls"] != "late" for r in R)


def test_stops_in_time_and_leaves_late_ones_out(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(native, "prove", lambda: None); monkeypatch.setattr(native, "judge", lambda *a: ("solved", "", 1)); (tmp_path / "tests").mkdir(); P = tasks.pick([row(i, 1600 + 100 * (i % 20)) for i in range(60)]); (tmp_path / "tasks.json").write_text(json.dumps(P)); [(tmp_path / "tests" / (t["id"].replace("/", "-") + ".json")).write_text("[]") for t in P]
    def talk(port, arm, t, seconds):
        if t["rating"] == 2000: raise TimeoutError("late")
        time.sleep(.2); return dict(text="```cpp\nx\n```", end="stop", tokens=80000, seconds=.2)      # 16,000 words would take 0.05 s
    t0 = time.time(); ladder.main(tmp_path, 0, 2, 361 / 60 + .02, dict(a={}), book=str(tmp_path / "b.jsonl"), talk=talk); assert time.time() - t0 < 60 and "came too late" in capsys.readouterr().out


def test_program_of_an_answer():
    assert answers.code_block("draft\n```cpp\nint a;\n```\ntext\n```text\n5\n```\n```C++\nint b;\n```\n```\n7\n```").strip() == "int b;" and answers.code_block("no code") is None and "{e}" not in ladder.question(row(1, 2000)) and "2.0 seconds" in ladder.question(row(1, 2000))
    assert native.same("Yes 3", "YES  3\n", False) and native.same("0.3333334", "0.3333333", True) and not native.same("0.34", "0.33", True) and not native.same("1 2", "1", True)


def test_one_small_fault_and_nothing_else():
    code = "#include <vector>\n#define N (1 < 2)\nusing namespace std;\nint main() {\n  vector<int> a; int n; cin >> n;\n  for (int i = 0; i < n; i++) if (a[i] == 1 && i+1 > 2) cout << a[i - 1] << 1;\n}\n"
    seen = {faults.spoil(code, k) for k in range(60)}; new = {tuple(sorted(set(re.split("(?<=[;)]) ", s)) - set(re.split("(?<=[;)]) ", code)))) for s in seen}; assert len(seen) == len(new) == 6 and code not in seen
    assert all("vector<int>" in s and "cin >> n" in s and "(1 < 2)" in s and "<< 1;" in s and abs(len(s) - len(code)) < 2 for s in seen) and faults.spoil("int main() {}", 1) is None


def test_easy_and_hard_version():
    P = {r["id"]: r for r in (row(5, 1800, id="5/F1", index="F1"), row(5, 2200, id="5/F2", index="F2"), row(6, 1800, id="6/E1", index="E1", input_format="other"), row(6, 2000, id="6/E2", index="E2"), row(7, 1800, id="7/D1", index="D1"))}
    assert faults.pairs(P) == {"5/F1": "5/F2"}


def test_rounds_together():
    R = lambda i, arm, cls: dict(id=i, arm=arm, cls=cls)
    rows = [R(i, a, "solved" if a == "B" or i % 2 else "wrong") for i in range(40) for a in "AB" for _ in range(2)] + [R(99, "A", "solved"), R(0, "B", "late")]
    d, lo, hi = ladder.pool(rows)["B"]; assert d == 50 and 30 < lo < 50 < hi < 70                    # 99 has no B, "late" does not count
    same = ladder.pool([R(i, a, "solved" if i % 3 else "wrong") for i in range(30) for a in "AB"])["B"]; assert same == (0, 0, 0)
    one = ladder.pool([R(i, a, "solved" if a == "A" and i < 6 else "wrong") for i in range(12) for a in "AB" for _ in range(1 + (a == "B"))])["B"]; assert one[0] == -50 and one[2] < 0
