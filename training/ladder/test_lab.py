import json, random, sys, threading
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import lab, limit
HAND = "Let's test small n by hand.\n\n"


def test_place():
    t = "w" * 9000 + "\n\n" + HAND * 3 + "x" * 9000; e = lab.place(t, 4); assert t[:e].endswith("by hand.") and t[:e].count("Let's test") == 3
    assert lab.place(HAND * 3 + "x" * 9000, 4) is None and lab.place("w" * 40000 + "\n\n" + HAND * 4, 4) is None and lab.place("w" * 9000 + HAND * 2, 4) is None      # too early, too late, too seldom


def world(tmp_path, monkeypatch, helps, many=30, compiles=.9):
    (tmp_path / "tests").mkdir(); I = [f"{n}/A" for n in range(many)]; (tmp_path / "tasks.json").write_text(json.dumps([dict(id=i) for i in I])); [(tmp_path / "tests" / (i.replace("/", "-") + ".json")).write_text("[]") for i in I]
    th = "w" * 9000 + "\n\n" + HAND * 3 + "x" * 9000; rows = [dict(id=i, take=k, cls="solved" if k or n >= 24 else "open", thinking=th, text="", tokens=len(th) // 4) for n, i in enumerate(I) for k in range(2)]; (tmp_path / "t.jsonl").write_text("\n".join(map(json.dumps, rows)))
    R, lock, seen = random.Random(4), threading.Lock(), []; draw = lambda: (lock.acquire(), R.random(), lock.release())[1]; monkeypatch.setattr(lab.ladder, "question", lambda t: "Q" + t["id"]); monkeypatch.setattr(limit, "setup", lambda port: (limit.TURN.__setitem__(slice(None), ["TURN"]), limit.EOT.__setitem__(slice(None), ["EOT"]))); monkeypatch.setattr(limit, "words", lambda port, text: list(text)); monkeypatch.setattr(lab, "CAP", 40000); monkeypatch.setattr(limit, "write", lambda *a: ([], " to=self<|message|>We", "length"))

    def post(port, path, body, seconds=600):
        if path == "/tokenize": return dict(tokens=["<q>"])
        s = "".join(body["prompt"]); seen.append(s); why, stop = "stop", None
        if body["stop"] == ["\n```"]: text, stop = "int main(){puts(\"7\");}\n```", "\n```"
        elif body["stop"] == [lab.OPEN] and s.count("The machine") == 1: text, stop = "One more test.\n" + lab.OPEN, lab.OPEN
        else: p = (.7 if helps else .1) if "The machine printed" in s else .2; text = "done<|eom|><|start|>assistant to=user<|message|>```cpp\n" + ("good" if draw() < p else "bad") + "\n```<|eot|>"
        return dict(choices=[dict(text=text, token_ids=list(text), finish_reason=why, stop_reason=stop)])
    monkeypatch.setattr(limit, "post", post); ran = []
    def machine(code): ran.append(code); return (True, "7") if draw() < compiles else (False, "it does not compile")
    return lab.run(tmp_path, 1, 30, tmp_path / "t.jsonl", tmp_path / "o.jsonl", 8, judge=lambda t, x, c: ("solved" if "good" in c else "wrong", "", 1), prove=lambda: None, lab=machine, last=0), seen, ran, [json.loads(l) for l in open(tmp_path / "o.jsonl")]


def test_lab_helps(tmp_path, monkeypatch, capsys):
    say, seen, ran, rows = world(tmp_path, monkeypatch, True); assert say == "ALIVE", capsys.readouterr().out
    assert len(rows) == 120 and all(r["runs"] == 2 for r in rows if r["arm"] == "lab") and all(r["runs"] == 0 for r in rows if r["arm"] == "alone") and sum(r["always"] for r in rows) == 24
    assert all(c.startswith("#include") and c.endswith("}") for c in ran) and not any("I keep testing" in s and "The machine" not in s and not s.endswith("std;\n") for s in seen)
    t = next(r["thinking"] for r in rows if r["arm"] == "lab"); assert t.count(lab.OPEN) == 2 and t.count("The machine") == 2


def test_lab_without_effect_and_broken(tmp_path, monkeypatch):
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir(); assert world(tmp_path / "a", monkeypatch, False)[0] == "DEAD"; assert world(tmp_path / "b", monkeypatch, True, compiles=.2)[0] == "BROKEN"


def test_no_room_forces_the_answer(monkeypatch):
    monkeypatch.setattr(limit, "words", lambda port, text: list(text)); limit.TURN[:] = ["TURN"]; monkeypatch.setattr(lab, "CAP", 700); calls = []
    def write(port, model, ids, most, seconds, stop=()): calls.append((most, tuple(stop), ids[-1])); return ("```cpp\nx\n```<|eot|>", 5, "stop") if ids[-1] == "TURN" else ("y" * most, most, "length")
    monkeypatch.setattr(lab, "write", write); r = lab.think(1, "m", ["<q>"], "b" * 100, True, lambda: 60, lambda c: (True, "1")); assert "```cpp" in r["text"] and calls[-1][2] == "TURN" and calls[-1][0] == lab.REST and r["runs"] == 1 and r["good"] == [False] and "was not finished" in r["thinking"]


def test_live(tmp_path, monkeypatch, capsys):
    import lab_live as live
    monkeypatch.setattr(live, "PAIR", 0)
    for name, helps, want in (("a", True, "ALIVE"), ("b", False, "DEAD")):
        d = tmp_path / name; d.mkdir(); seen = []; R = random.Random(3); lock = threading.Lock(); draw = lambda: (lock.acquire(), R.random(), lock.release())[1]; (d / "tests").mkdir(); (d / "tasks.json").write_text(json.dumps([dict(id=i) for i in live.KNOWN])); [(d / "tests" / (i.replace("/", "-") + ".json")).write_text("[]") for i in live.KNOWN]
        monkeypatch.setattr(live.ladder, "question", lambda t: "Q" + t["id"]); monkeypatch.setattr(limit, "setup", lambda port: (limit.TURN.__setitem__(slice(None), ["TURN"]), limit.EOT.__setitem__(slice(None), ["EOT"]))); monkeypatch.setattr(limit, "words", lambda port, text: list(text)); monkeypatch.setattr(lab, "CAP", 60000)

        def post(port, path, body, seconds=600):
            if path == "/tokenize": return dict(tokens=["<q>"])
            s = "".join(body["prompt"]); seen.append(s); stop = None
            if body["stop"] == ["\n```"]: text = stop = "\n```"
            elif s == "<q>": bell = draw() < .8; text = " to=self<|message|>" + "w" * 9000 + "\n\n" + HAND * (3 if bell else 1) + "x" * 5000 + "<|eom|><|start|>assistant to=user<|message|>```cpp\n" + ("good" if draw() < .2 else "bad") + "\n```<|eot|>"
            else: assert s.startswith("<q> to=self<|message|>www") and "xxx" not in s and s.count("The machine printed") == 1; text = "done<|eom|><|start|>assistant to=user<|message|>```cpp\n" + ("good" if draw() < (.6 if helps else .1) else "bad") + "\n```<|eot|>"
            return dict(choices=[dict(text=text, token_ids=list(text), finish_reason="stop", stop_reason=stop)])
        monkeypatch.setattr(limit, "post", post); say = live.run(d, 1, 30, d / "o.jsonl", 8, 6, judge=lambda t, x, c: ("solved" if "good" in c else "wrong", "", 1), prove=lambda: None, machine=lambda c: (True, "7")); assert say == want, capsys.readouterr().out
        rows = [json.loads(l) for l in open(d / "o.jsonl")]; assert sum(r["arm"] == "alone" for r in rows) == 132 and sum(r["arm"] == "lab" for r in rows) == sum(r["bell"] for r in rows if r["arm"] == "alone"); live.show(d / "o.jsonl")
    assert live.report([r for r in rows if r["n"] < 60], cut=9) == "UNSURE" and live.report([]) == "NOTHING"


def test_nothing_starts_that_cannot_end(tmp_path, monkeypatch):
    import lab_live as live
    (tmp_path / "tests").mkdir(); (tmp_path / "tasks.json").write_text(json.dumps([dict(id=i) for i in live.KNOWN])); monkeypatch.setattr(limit, "setup", lambda port: None); monkeypatch.setattr(live.ladder, "question", lambda t: "Q"); monkeypatch.setattr(limit, "post", lambda *a: dict(tokens=[1])); calls = []
    monkeypatch.setattr(lab, "think", lambda *a: (calls.append(1), live.time.sleep(.05), dict(text="", words=10, runs=0, good=[], thinking="short"))[-1]); live.run(tmp_path, 1, 1, tmp_path / "o.jsonl", 1, 6, judge=None, prove=lambda: None); assert len(calls) == 5      # 200 words a second at most: a pair would need over 130 of the 60 seconds


def test_an_unfinished_program_does_not_end_the_thought(monkeypatch):
    monkeypatch.setattr(limit, "words", lambda port, text: list(text)); limit.TURN[:] = ["TURN"]; monkeypatch.setattr(lab, "CAP", 9000)
    for text, why in (("int main(){" * 9, "length"), ("int x;<|eom|><|start|>assistant to=user<|message|>```cpp\nint y;\n```", "\n```"), ("int x;<|eot|>", "stop")):
        calls = []; monkeypatch.setattr(lab, "write", lambda port, model, ids, most, seconds, stop=(): (calls.append(tuple(stop)), (text, 9, why) if stop == ["\n```"] else ("on<|eom|><|start|>assistant to=user<|message|>```cpp\ngood\n```<|eot|>", 9, "stop"))[-1])
        r = lab.think(1, "m", ["<q>"], "b" * 100, True, lambda: 60, lambda c: 1 / 0); assert "good" in r["text"] and "int y" not in r["thinking"] and r["thinking"].count("was not finished") == 1 and calls == [("\n```",), (lab.OPEN,)] and r["good"] == [False]
