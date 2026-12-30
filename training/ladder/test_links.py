import json, random, sys, threading
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import ladder, limit, links


def go(tmp_path, monkeypatch, rates, many=48, tries=()):
    (tmp_path / "tests").mkdir(); I = [f"{n}/A" for n in range(many)]; (tmp_path / "tasks.json").write_text(json.dumps([dict(id=i, rating=2000, note="old note" if n % 2 else None) for n, i in enumerate(I)])); [(tmp_path / "tests" / (i.replace("/", "-") + ".json")).write_text("[]") for i in I]; (tmp_path / "key.json").write_text(json.dumps({i: "IDEA" for i in I[1:]})); R, lock, seen = random.Random(3), threading.Lock(), []; monkeypatch.setattr(limit, "TURN", [1])

    def talk(port, arm, t, seconds):
        n = t.get("note") or ""; a = "official" if "It is right" in n else "maybe" if "may be right or wrong" in n else "alone"; assert ("IDEA" in n) == (a != "alone") and arm["cap"] == 12000
        with lock: seen.append((t["id"], a, n)); x = R.random()
        return dict(text="```cpp\n" + ("good" if x < rates[a] else "bad") + "\n```", thinking="t", end="stop", tokens=100, forced=False)
    return links.run(tmp_path, 1, 30, tmp_path / "o.jsonl", tries, 8, judge=lambda t, x, c: ("solved" if "good" in c else "wrong", "", 1), prove=lambda: None, talk=talk), seen


def test_finds_the_leak(tmp_path, monkeypatch, capsys):
    leak, seen = go(tmp_path, monkeypatch, dict(alone=.25, maybe=.3, official=.85), tries=[dict(id="1/A", cls="solved")] * 2 + [dict(id="2/A", cls="open"), dict(id="2/A", cls="solved")]); assert leak == "trusting", capsys.readouterr().out
    ids = {i for i, _, _ in seen}; assert "0/A" not in ids and "1/A" not in ids and seen[0][0] == "2/A"      # no explanation, always solved, failed once
    words = {a: n for i, a, n in seen if i == "3/A"}; assert words["maybe"].replace(links.LABEL["maybe"], "") == words["official"].replace(links.LABEL["official"], "") and words["maybe"].startswith("old note") and words["alone"] == "old note"


def test_building(tmp_path, monkeypatch): assert go(tmp_path, monkeypatch, dict(alone=.2, maybe=.25, official=.3))[0] == "building"


def test_losses_add_up_and_cut_problems_stay_out(capsys):
    r = random.Random(1); rows = [dict(id=str(n), take=0, arm=a, cls=r.choice(["solved", "wrong", "open"]), tokens=1, forced=False, end="stop") for n in range(40) for a in links.LABEL][:-1]; links.report(rows); out = capsys.readouterr().out; assert "39 problems" in out
    V = [dict(alone=.2, maybe=.5, official=.6)] * 3; assert {k: round(v) for k, v in links.losses(V).items()} == dict(finding=30, trusting=10, building=40)
