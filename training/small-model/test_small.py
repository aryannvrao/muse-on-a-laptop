import collections, sys
from pathlib import Path
import pytest
sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "one")]
import games as G


@pytest.mark.parametrize("kind", list(G.LEARN | G.NEW))
def test_every_kind_is_repeatable_and_marks_its_own_key(kind):
    for l in G.LEVELS:
        seen = {G.make(kind, l, s)[0] for s in range(12)}; assert len(seen) > 10; q, key = G.make(kind, l, 3); assert (q, key) == G.make(kind, l, 3) and len(q) < 1500
        if kind != "numbers": assert G.right(kind, key, G.answer(f"So.\n**Answer: {key}**")) and not G.right(kind, key, "0x") and not G.right(kind, key, None)


def test_the_answer_is_not_nearly_always_the_same():
    for kind in G.LEARN | G.NEW:
        if kind != "numbers": k = collections.Counter(G.make(kind, 3, s)[1] for s in range(60)); assert k.most_common(1)[0][1] < 25, (kind, k.most_common(3))


def test_expressions():
    k = [[2, 3, 7], 27]; assert G.right("numbers", k, "(2 + 7) * 3") and G.right("numbers", k, "(2+7)×3 = 27") and not G.right("numbers", k, "27") and not G.right("numbers", k, "2 + 7 * 3") and not G.right("numbers", k, "__import__('os')") and not G.right("numbers", k, "3/(2-2)")


def test_reading_answers():
    assert G.answer("Answer: 5\nno\nAnswer: \\boxed{12}.") == "12" and G.answer("nothing") is None and G.right("coins", "1200", "1,200 coins") and not G.right("coins", "12", "12 or 13") and G.right("liars", "ada,ben", "Ben and Ada") and not G.right("coins", "5", "-5")


import json, random, re
import loop as L, play as P
from test_one import Tok
THOUGHT = "\n\n".join(f"Step {i}: " + "so it goes on, " * 9 for i in range(20))


def test_marking_a_try():
    s = dict(set="a", who=""); t = dict(id="a-1/coins", kind="coins", level=1, q="?", key="7"); f = lambda x, stop: P.row(s, t, 0, x, 9, stop)["cls"]
    assert f("<think>\nhm 7\n</think>\n\nAnswer: 7<|im_end|>", True) == "solved" and f("<think>hm</think>Answer: 8", True) == "wrong" and f("<think>Answer: 7", False) == "open" and f("Answer: 7", True) == "wrong"; assert P.row(s, t, 0, "<think>\nhm\n</think>\n\nx<|im_end|>", 9, True)["text"] == "x"
    rows = [dict(set="a", id="1", cls="solved"), dict(set="a", id="1", cls="open"), dict(set="a", id="2", cls="open"), dict(set="a", id="2", cls="wrong")]; assert P.again(rows, dict(set="a", tasks=[dict(id="1"), dict(id="2")])) == [dict(id="1")]


@pytest.mark.parametrize("minutes, words, cards", [(170, "TEST DONE", 1), (170, "TEST DONE", 2), (1, "no time for round 2", 1)])
def test_the_whole_loop_with_a_made_up_player(tmp_path, monkeypatch, capsys, minutes, words, cards):
    """The made-up player gets 6 points better with every training; the tables have to find that again."""
    fits, skill, asked = {}, {"": 0.}, {"practice": set(), "exam": set()}; L.SEEN.clear(); used = set(); monkeypatch.setattr(L, "CARDS", cards)
    def shell(file, spec, name, F, python=None, card=None):
        used.add(card)
        if file.name == "fit.py": D = json.loads(Path(spec["pairs"]).read_text()); assert D["learn"] and ("proof" in name or spec["rate"] in (1e-5, 1e-4)); fits[name] = {p["kind"] for p in D["learn"]}; skill[spec["out"]] = skill.get(spec.get("start"), 0.) + .06; Path(spec["out"]).mkdir(); return
        g, rows = random.Random(name), []
        for s in spec["ask"]:
            up = skill[spec["loras"][s["who"]]] if s["who"] else 0.
            for t in s["tasks"]:
                asked["exam" if s["set"] in ("exam1", "exam2", "long") else "practice"].add(t["q"])
                for k in range(s["takes"] + 2 * bool(s.get("more"))): ok = g.random() < min(1, max(0, .95 - .13 * t["level"] + up)); rows.append(dict(set=s["set"], who=s["who"], id=t["id"], kind=t["kind"], level=t["level"], take=k, tokens=900, thinking=THOUGHT, text="x", end="stop", cls="solved" if ok else "wrong"))
        Path(spec["out"]).write_text("\n".join(map(json.dumps, rows)), "utf-8")
    class T(Tok): apply_chat_template = lambda s, m, tokenize, add_generation_prompt: Tok.apply_chat_template(s, m, tokenize, add_generation_prompt)
    real = L.pairs.main; monkeypatch.setattr(L, "shell", shell); monkeypatch.setattr(L, "tokenizer", T); monkeypatch.setattr(L.pairs, "main", lambda s, question: real(s | dict(longest=99999), T(), question)); monkeypatch.setattr(L, "BASE", L.BASE | dict(longest=99999)); monkeypatch.setattr(L, "school", lambda n, easy=False: ([dict(id=f"m{easy}{i}/math", kind="math", level=1 if easy else 4, q=f"m{easy}{i}", key="1") for i in range(n)], [dict(id=f"n{i}/math", kind="math", level=4, q=f"n{i}", key="1") for i in range(n)])); monkeypatch.setattr(L, "T0", L.time.time())
    L.main(tmp_path, minutes); assert used == ({None} if cards == 1 else {0, 1}); out = capsys.readouterr().out; assert words in out and "TEST DONE" in out; assert not asked["practice"] & asked["exam"]; res = json.loads((tmp_path / "results.json").read_text())
    if minutes > 9: assert 2 < res["exam 1"]["few-4"]["practised kinds"][2] < 11 and res["exam 2"]["both-3"]["practised kinds"][2] > 8 and "exam 1, twice the room" in res and "exam 2, twice the room" in res; print(out); assert fits["fit-stopmany-4"] == {"stop", "go"} and fits["fit-climb-3"] <= {"solve", "short"} and fits["fit-both-3"] >= {"solve", "stop", "go"}


def test_gain_is_paired():
    rows = [dict(id=i, who=w, cls="solved" if (i < 50 or w == "b" and i < 60) else "wrong") for i in range(100) for w in ("a", "b")]; x = L.gain(rows, "a", "b"); assert x[:3] == [50, 60, 10] and 3 < x[3] < 6 and 14 < x[4] < 18


def test_levels_follow_the_player(): assert L.move({"path": [2, 3], "jobs": [6, 6], "liars": [1, 2]}, [dict(kind="path", take=0, cls="solved"), dict(kind="jobs", take=0, cls="solved"), dict(kind="liars", take=1, cls="open")]) == {"path": [3, 4], "jobs": [6, 6], "liars": [1, 1]} and L.nearest({1: 1., 2: .9, 3: .5, 4: .2, 5: 0.}, .5) == 3


def test_look_reports(tmp_path, monkeypatch, capsys):
    import look, loop
    def shell(file, spec, name, F, python=None, card=None):
        s = spec["ask"][0]; assert spec["budget"] == 60 and card in (0, 1) and {t["level"] for t in s["tasks"][:33]} == {0, 1, 2}
        Path(spec["out"]).write_text("\n".join(json.dumps(dict(id=t["id"], kind=t["kind"], level=t["level"], tokens=3000 if i % 2 else 1000, cls=("solved", "wrong", "open")[i % 3], thinking="th", text="Answer: 1", end="stop")) for i, t in enumerate(s["tasks"][:150])), "utf-8")
    monkeypatch.setattr(loop, "CARDS", 2); monkeypatch.setattr(loop, "shell", shell); monkeypatch.setattr(loop, "school", lambda n, easy=False: ([dict(id=f"math-{i}/math", kind="math", level=5, q="q", key="7") for i in range(n)], []))
    look.main(tmp_path, 60); o = capsys.readouterr().out; assert o.count("MODEL") == 2 and "LOOK DONE" in o and "level 2" in o and "school maths" in o and (tmp_path / "Qwen3-1.7B.jsonl").exists()


def test_kinds_that_tell_nothing_are_left_out(tmp_path, monkeypatch, capsys):
    """Hopeless and trivial kinds neither teach nor stand in the exam; with fewer than four left the test ends itself."""
    for easy, hopeless, word in (({"jobs"}, {"numbers", "grid"}, "exam:"), ({"jobs", "path"}, {"numbers", "liars", "program"}, "fewer than four kinds")):
        monkeypatch.setattr(L, "fit", lambda *a, **k: ""); monkeypatch.setattr(L, "tokenizer", Tok); L.SEEN.clear(); monkeypatch.setattr(L, "T0", L.time.time()); monkeypatch.setattr(L, "school", lambda n, easy=False: ([dict(id="e/math", kind="math", level=1, q="e", key="1")], [])); seen = []
        def play(F, name, ask, loras={}):
            if name == "round1": seen.extend({t["kind"] for t in ask[0]["tasks"]}); raise KeyboardInterrupt
            return [dict(id=t["id"], kind=t["kind"], level=t["level"], take=k, tokens=900, thinking="t", text="x", cls="solved" if t["kind"] in easy | {"math"} or t["kind"] not in hopeless and i % 2 else "wrong") for s in ask for i, t in enumerate(s["tasks"]) for k in range(s["takes"])]
        monkeypatch.setattr(L, "play", play)
        try: L.main(tmp_path, 170)
        except KeyboardInterrupt: assert set(seen) == set(G.LEARN) - easy - hopeless
        assert word in capsys.readouterr().out


def test_quick_pick_changes_only_the_file_it_should(tmp_path):
    import quickpick
    f = tmp_path / "vllm/v1/sample/ops/topk_topp_sampler.py"; f.parent.mkdir(parents=True); f.write_text("import torch\n\ndef apply_top_k_top_p(l, k, p):\n    return apply_top_k_top_p_pytorch(logits, k, p, allow_cpu_sync=0)\n\ndef apply_top_k_top_p_pytorch(a):\n    pass\n")
    quickpick.main(tmp_path); compile(f.read_text(), "x", "exec")
    with pytest.raises(AssertionError): quickpick.main(tmp_path)


def test_a_test_that_cannot_answer_ends_itself(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(L, "MOST", 2500); share = L.room_for([dict(cls="solved", tokens=t) for t in (1000, 2000, 3000, 3500, 5000)] + [dict(cls="open", tokens=6000)] * 5); assert share[0] == 6000 and L.room_for([dict(cls="solved", tokens=900)] * 9 + [dict(cls="solved", tokens=5000)])[0] == 2500
    for math, puzzle, word in (("solved", "open", "too hard or too easy"), ("wrong", "solved", "the reading of the answers is suspect")):
        monkeypatch.setattr(L, "fit", lambda *a, **k: ""); monkeypatch.setattr(L, "tokenizer", Tok); L.SEEN.clear(); monkeypatch.setattr(L, "T0", L.time.time()); monkeypatch.setattr(L, "school", lambda n, easy=False: ([dict(id="e/math", kind="math", level=1, q="e", key="1")], []))
        monkeypatch.setattr(L, "play", lambda F, name, ask, loras={}: [dict(id=t["id"], kind=t["kind"], level=t["level"], take=k, tokens=900, thinking="t", text="x", cls=math if t["kind"] == "math" else puzzle) for s in ask for t in s["tasks"] for k in range(s["takes"])])
        L.main(tmp_path, 50); o = capsys.readouterr().out; assert word in o and "practice" not in o.split("NOT VALID")[1]


FORMS = [("numbers", [[13, 15, 20], 275], "So.\nAnswer: 20 * 13 + 15", 1), ("numbers", [[13, 14], 27], "**Answer:** 13 + 14", 1), ("numbers", [[13, 14], 27], "Answer: $13 + 14 = 27$", 1), ("numbers", [[2, 3, 4], 20], "Answer: \\boxed{(2 + 3) \\times 4}", 1), ("numbers", [[2, 3, 4], 20], "Answer: **(2+3)*4**", 1),
         ("numbers", [[2, 3, 4], 20], "Answer: (2+3)*5", 0), ("numbers", [[13, 14], 27], "Answer: <your answer>", 0), ("remainders", "5", "x\n$$\n\\boxed{5}\n$$", 1), ("remainders", "5", "### Final Answer\n\\boxed{5}", 1), ("program", "43", "Answer: <your answer>41", 0), ("program", "41", "Answer: <your answer>41", 1),
         ("rewrite", "yyxyxx", "### Final Answer:\nAnswer: <YYXYX>", 0), ("rewrite", "yyxyx", "### Final Answer:\nAnswer: <YYXYX>", 1), ("coins", "1200", "Answer:\n1,200 coins", 1), ("coins", "12", "Answer: 12 or 13", 0), ("liars", "ada,ben", "Answer: \\boxed{\\text{Ben and Ada}}", 1), ("order", "ben", "The answer is Ben.", 1),
         ("order", "ben", "So the answer is **Ben**.\nI am sure.", 1), ("path", "27", " 63\n4. **A-C**: 27\n\nAnswer: <your answer>", 0), ("jobs", "21", "**Answer: 20**\n\nWait, no.\n\n**Answer: 21**", 1)]


@pytest.mark.parametrize("kind, key, text, ok", FORMS)
def test_forms_small_models_really_write(kind, key, text, ok): assert G.right(kind, key, G.answer(text)) == bool(ok)


def test_no_placeholder_to_copy(): assert "<" not in G.END and G.right("coins", "7", G.answer("Answer: 7"))


import importlib, os; os.environ["LOOKED"] = "43d"; KEPT = importlib.reload(L).LOOKED; del os.environ["LOOKED"]; importlib.reload(L)


@pytest.mark.parametrize("better, word, looked", [(.25, "HELPS", 0), (0, "NO VERDICT", 0), (-.25, "HARMS", 0), (.25, "HELPS", 1)])
def test_one_question(tmp_path, monkeypatch, capsys, better, word, looked):
    """The mix alone: one card learns, the other examines the untrained model; everybody sees the same puzzles once; one level per kind."""
    dice, asked = random.Random(1), []
    def play(F, name, ask, loras={}):
        rows = []
        for s in ask:
            asked.append((name, s["set"], s["who"], [t["id"] for t in s["tasks"]], {t["level"] for t in s["tasks"]}))
            for t in s["tasks"]:
                for k in range(s["takes"]): rows.append(dict(set=s["set"], who=s["who"], id=t["id"], kind=t["kind"], level=t["level"], take=k, tokens=900, thinking="t", text="x", end="stop", cls="solved" if dice.random() < .5 + (better if s["who"] else 0) else "wrong"))
        (F / f"{name}.jsonl").write_text("\n".join(map(json.dumps, rows)), "utf-8"); return rows
    def shell(file, spec, name, F, python=None, card=None): r = play(F, "early", spec["ask"]); assert name == "play-early" and {x["who"] for x in r} == {""}
    for k, v in dict(ONLY=["mix-4"], OLD=True, CARDS=2, MOST=2000, play=play, shell=shell, tokenizer=Tok, fit=lambda *a, **k: "folder", demand=lambda F, n, g, B, l={}: {w: dict(learn=[], held=[]) for w in g}, T0=L.time.time(), school=lambda n, easy=False: ([dict(id=f"m{easy}{i}/math", kind="math", level=1, q=f"q{i}", key="1") for i in range(n)], [])).items(): monkeypatch.setattr(L, k, v)
    if looked: monkeypatch.setattr(L, "MODEL", "Qwen/Qwen3-1.7B"); monkeypatch.setattr(L, "LOOKED", KEPT)
    L.SEEN.clear(); monkeypatch.setenv("LEVELS", "0,1"); L.main(tmp_path, 134 if looked else 160); o = capsys.readouterr().out; assert "TEST DONE" in o and "VERDICT mix-4: " + word in o, o[-900:]
    if looked: assert not {"look", "proof2"} & {x[0] for x in asked} and {i.split("/")[1] for x in asked if x[1] == "round1" for i in x[3]} == {"program", "path", "liars", "subsets", "remainders"}
    first = [x for x in asked if x[1] == "exam1"]; none = [i for x in first if x[2] == "" for i in x[3]]; mix = [i for x in first if x[2] == "mix-4" for i in x[3]]; assert sorted(none) == sorted(mix) and len(set(mix)) == len(mix) > 1000 and len(first) == 3
