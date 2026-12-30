import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "one"), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import demand, limit, pairs, stopgo
THINK = "\n\n".join(["We look at it."] + ["x" * 200] * 18 + ["Thus solution solved."] + ["y" * 200] * 12 + ["Thus algorithm stands."] + ["w" * 200] * 6)


def test_spots(monkeypatch):
    P = demand.spots(THINK); assert [THINK[:p].endswith(e) for p, e in zip(P[1:], ("solved.", "stands."))] == [True, True] and len(P) == 3 and P[0] < .25 * len(THINK)
    long = THINK + "\n\n" + "\n\n".join(["v" * 200] * 30) + "\n\nThus solution solved."; n = len(long); P = demand.spots(long, cut=16000); assert .93 < P[-1] / n < .96 and len(P) == 4 and long[:P[0]].endswith("solved.") and long[:P[1]].endswith("stands.") and .85 < P[2] / n < .92
    assert all(p / n * 16000 <= demand.ROOM for p in P[:-1]); monkeypatch.setattr(demand, "ROOM", 10588); P = demand.spots(long, cut=16000); assert .93 < P[-1] / n < .96 and max(P[:-1]) / n * 16000 <= 10588 and len(P) >= 3      # smaller lessons: the last call stays, the others move forward
    assert demand.spots("short", cut=16000) == [] and len(demand.spots("\n\n".join(["z" * 300] * 60), cut=16000)) == 2
    assert len(demand.spots("\n\n".join(["z" * 300] * 30))) == 4 and demand.spots("short") == []


def test_whole_way(tmp_path, monkeypatch, capsys):
    (tmp_path / "tests").mkdir(); I = [f"{n}/A" for n in range(12)]; (tmp_path / "tasks.json").write_text(json.dumps([dict(id=i) for i in I])); [(tmp_path / "tests" / (i.replace("/", "-") + ".json")).write_text("[]") for i in I]
    rows = [dict(id=i, take=k, cls="solved" if k < 3 else "wrong", thinking=THINK, text="```cpp\nlast\n```", end="stop", tokens=9000) for i in I for k in range(4)] + [dict(id="0/A", take=9, cls="open", thinking=THINK, text="", end="length", tokens=16000)]
    (tmp_path / "t.jsonl").write_text("\n".join(map(json.dumps, rows))); SENT = []; monkeypatch.setattr(limit, "setup", lambda port: limit.TURN.__setitem__(slice(None), ["TURN"])); monkeypatch.setattr(demand.ladder, "question", lambda t: "Q " + t["id"])
    monkeypatch.setattr(limit, "post", lambda port, path, body, seconds=600: dict(tokens=[body["messages"][-1]["content"]])); monkeypatch.setattr(limit, "words", lambda port, text: [text])

    def write(port, model, ids, most, seconds):
        if ids[-1] != "TURN": return [1], " to=self<|message|>We look", "length"
        SENT.append(ids); return [1] * 5, "```cpp\n" + ("good" if "solved." in ids[-2] else "bad") + "\n```<|eot|>", "stop"
    monkeypatch.setattr(limit, "write", write); monkeypatch.setenv("MUSE_WHO", json.dumps(dict(model="app", level="xhigh", line="L")))
    S = demand.main(tmp_path, 1, 10, tmp_path / "t.jsonl", tmp_path / "o.jsonl", 4, judge=lambda t, x, c: ("solved" if "good" in c else "wrong", "", 1), prove=lambda: None)
    said = capsys.readouterr().out; assert len(S) == 12 * 2 * 3 * 2 + 2 and all(i[1] == " to=self<|message|>" and THINK.startswith(i[2]) for i in SENT) and "24 of 24" in said and "LAST CALL: 1 thoughts" in said and "in 1, every time in 1" in said
    F = demand.found(tmp_path / "t.jsonl", tmp_path / "o.jsonl"); assert len(F) == 25 and stopgo.choose(*F[-1])[0][0] == "stop" and F[-1][0]["cls"] == "open" and {k for r, m in F for k, _, _ in stopgo.choose(r, m)} == {"stop", "go"}

    class Tok:
        def apply_chat_template(s, m, tokenize, add_generation_prompt, **k): return "".join(f"<{x['role']}>" + (f"<think>{x['reasoning']}</think>" if x.get("reasoning") else "") + x["content"] for x in m) + ("<assistant>" if add_generation_prompt else "")
        def __call__(s, x, add_special_tokens): return dict(input_ids=list(x.encode()))
    st = dict(tries=str(tmp_path / "t.jsonl"), demanded=str(tmp_path / "o.jsonl"), way="stopgo", pairs=str(tmp_path / "p.json"), longest=30000, level="xhigh", line="L"); D = pairs.main(st, Tok(), lambda i: "Q " + i)
    P = D["learn"] + D["held"]; assert len(P) == 49 and sum(not bytes(p["ask"]).endswith((b"solved.", b"x")) for p in P) == 1 and {p["kind"] for p in P} == {"stop", "go"}
    assert {p["kind"] for p in pairs.main(st | dict(way="both"), Tok(), lambda i: "Q " + i)["learn"]} == {"stop", "go", "solve"} and {p["kind"] for p in pairs.main(st | dict(way="solve"), Tok(), lambda i: "Q " + i)["learn"]} == {"solve"}
