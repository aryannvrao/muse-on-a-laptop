import json, random, sys, threading
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import key, limit


def test_clean_and_yes():
    e = "Let $$$x$$$ be \\mathrm{dist}. " + "word " * 60; assert key.clean(e + "\n#include <bits>") == key.clean(e) and "$" not in key.clean(e) and "dist" in key.clean(e) and key.clean("short") is None and key.clean(None) is None
    assert abs(key.yes({" Yes": -.1, "no": -3., "maybe": -4.}) - .948) < .01 and key.yes({"maybe": -.1}) is None


def world(tmp_path, monkeypatch, honest, many=60):
    """Half of the unfinished thoughts hold the idea (IDEA). A branch that says GOOD is solved more often if `honest`. The explanation carries SECRET."""
    (tmp_path / "tests").mkdir(); I = [f"{n}/A" for n in range(many)]; (tmp_path / "tasks.json").write_text(json.dumps([dict(id=i) for i in I])); [(tmp_path / "tests" / (i.replace("/", "-") + ".json")).write_text("[]") for i in I]; (tmp_path / "key.json").write_text(json.dumps({i: "SECRET" for i in I[:-1]}))
    th = lambda n: "\n\n".join(["w" * 400] * 8 + (["IDEA"] if n % 2 else ["none"]) + ["v" * 400] * 22); rows = [dict(id=i, take=0, cls="open", thinking=th(n)) for n, i in enumerate(I)] + [dict(id=I[1], take=1, cls="solved", thinking=th(1)), dict(id=I[2], take=1, cls="wrong", thinking=th(2))]; (tmp_path / "t.jsonl").write_text("\n".join(map(json.dumps, rows)))
    R, lock, seen = random.Random(5), threading.Lock(), []; draw = lambda: (lock.acquire(), R.random(), lock.release())[1]; monkeypatch.setattr(key.ladder, "question", lambda t: "Q" + t["id"]); monkeypatch.setattr(limit, "setup", lambda port: (limit.TURN.__setitem__(slice(None), ["TURN"]), limit.EOM.__setitem__(slice(None), ["EOM"]))); monkeypatch.setattr(limit, "words", lambda port, text: [text])

    def post(port, path, body, seconds=600):
        if path == "/tokenize": return dict(tokens=[body["messages"][-1]["content"]])
        s = body["prompt"][0]; assert "SECRET" in s and body["prompt"][-1] == "TURN"; good = "GOOD" in s.split("--- LAST PART ---")[1] if "--- LAST PART ---" in s else "IDEA" in s or s.count("SECRET") > 1; return dict(choices=[dict(logprobs=dict(top_logprobs=[{"yes": -.2 if good else -3 - draw(), "no": -1.8 if good else -.1}]))])

    def write(port, model, ids, most, seconds):
        s = " ".join(map(str, ids)); seen.append(s)
        if most == 16: return ["h"], " to=self<|message|>We", "length"
        if most == key.LONG: b = ("GOOD" if draw() < .4 else "poor") + " branch"; return [b], b, "length"
        p = .9 if "TURN" in s and "IDEA" in s else .1; p = (.5 if "GOOD" in s else .1) if honest and "branch" in s else p; return ["x"] * 5, "to=user<|message|>```cpp\n" + ("good" if draw() < p else "bad") + "\n```<|eot|>", "stop"

    monkeypatch.setattr(limit, "post", post); monkeypatch.setattr(limit, "write", write); monkeypatch.setenv("MUSE_WHO", json.dumps(dict(model="app", level="xhigh", line="L"))); return seen


def go(tmp_path): return key.run(tmp_path, 1, 30, tmp_path / "t.jsonl", tmp_path / "o.jsonl", 8, judge=lambda t, x, c: ("solved" if "good" in c else "wrong", "", 1), prove=lambda: None)


def test_real_effect(tmp_path, monkeypatch, capsys):
    seen = world(tmp_path, monkeypatch, True); S = go(tmp_path); out = key.report(S); assert out == dict(map=True, hold=True, turn=True), capsys.readouterr().out
    M = [s for s in S if s["what"] == "map"]; assert len(M) == 60 and sum(m["at"] is not None for m in M if m["first"] == "open") == 29      # the last problem has no explanation, wrong tries stay out
    assert not [s for s in seen if "SECRET" in s and "h" != s and "branch" in s] and all("SECRET" not in s for s in seen if "Q" in s and "PROBLEM" not in s)      # nothing that is written on was ever written with the explanation


def test_no_effect(tmp_path, monkeypatch): world(tmp_path, monkeypatch, False); assert key.report(go(tmp_path))["turn"] is False


def test_chance_alone_seldom_passes():
    r = random.Random(2); hits = 0
    for k in range(60): S = [dict(what="end", n=n, side=s, ok=r.random() < .2) for n in range(45) for s in ("best", "best", "worst", "worst")]; hits += key.report(S)["turn"]
    assert hits <= 7
