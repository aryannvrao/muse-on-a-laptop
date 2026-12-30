import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import fit, pairs


class Tok:      # a small template: thoughts in <t>, answer after it
    def apply_chat_template(s, m, tokenize, add_generation_prompt, reasoning_effort="high"):
        out = "".join(f"[user {reasoning_effort}]{x['content']}[/]" if x["role"] == "user" else f"[bot]<t>{x['reasoning_content']}</t>{x['content']}[/]" for x in m); return out + "[bot]" * add_generation_prompt
    def __call__(s, x, add_special_tokens): return dict(input_ids=[ord(c) for c in x])


def row(i, cls, n, end="stop", text="prog"): return dict(id=i, take=0, cls=cls, tokens=n, thinking=f"I think {i} {n}", text=text if end == "stop" else "", end=end)


def test_choose():
    R = [row("1/A", "solved", 5000), row("1/A", "open", 16000, "length"), row("1/A", "wrong", 7000), row("2/A", "solved", 3000), row("2/A", "solved", 9000), row("3/A", "solved", 5000), row("3/A", "solved", 6000), row("4/A", "open", 16000, "length"), row("1/A", "late", 0)]
    P = pairs.choose(R); assert sorted((i, k, a["tokens"], b["tokens"]) for i, k, a, b in P) == [("1/A", "solve", 5000, 7000), ("1/A", "solve", 5000, 16000), ("2/A", "short", 3000, 9000)]
    assert len(pairs.choose([row("5/A", "solved", 100 + i) for i in range(2)] + [row("5/A", "open", 16000 + i, "length") for i in range(9)])) == 3


def test_written_and_main(tmp_path):
    t = Tok(); text = lambda ids: "".join(map(chr, ids)); a, b = pairs.written(t, "Q", row("1/A", "solved", 5), "high"); assert text(a) == "[user high]Q[/][bot]" and text(b) == "<t>I think 1/A 5</t>prog[/]"
    assert text(pairs.written(t, "Q", row("1/A", "open", 9, "length"), "high")[1]) == "<t>I think 1/A 9"
    (tmp_path / "r.jsonl").write_text("\n".join(json.dumps(row(f"{i}/A", c, n, e)) for i in range(200) for c, n, e in (("solved", 5, "stop"), ("open", 9, "length"))))
    o = pairs.main(dict(tries=str(tmp_path / "r.jsonl"), pairs=str(tmp_path / "p.json"), longest=60, held=.15), t, lambda i: "Q"); assert len(o["learn"]) + len(o["held"]) == 200 and 10 < len(o["held"]) < 60 and not {p["id"] for p in o["learn"]} & {p["id"] for p in o["held"]}
    assert pairs.main(dict(tries=str(tmp_path / "r.jsonl"), pairs=str(tmp_path / "p.json"), longest=30), t, lambda i: "Q")["learn"] == []
    R = [dict(row("1/A", "solved", 5000), thinking="short and right"), dict(row("1/A", "open", 16000, "length"), thinking="long " * 99), dict(row("1/A", "wrong", 9000), thinking="wrong " * 99), row("2/A", "solved", 3000), row("2/A", "solved", 9000)]; (tmp_path / "s.jsonl").write_text("\n".join(map(json.dumps, R))); S = dict(tries=str(tmp_path / "s.jsonl"), pairs=str(tmp_path / "p.json"), longest=9999, held=0.)
    p = {q["kind"] + str(len(q["bad"]) > len(q["good"])): q for q in pairs.main(S, t, lambda i: "Q")["learn"]}; assert set(p) == {"solveTrue", "solveFalse", "shortFalse"} and len(p["solveFalse"]["bad"]) == len(p["solveFalse"]["good"])      # a cut try is compared over the same stretch, a wrong one to its end
    assert {q["kind"] for q in pairs.main(S | dict(kinds=["solve"]), t, lambda i: "Q")["learn"]} == {"solve"}


def test_pull_and_order():
    l, w = fit.pull(1, 1, 1, 1, 200); assert abs(l - math.log(2)) < 1e-9 and w == .5
    assert fit.pull(.98, 1, 1, 1, 200)[1] < .05 and fit.pull(1, .98, 1, 1, 200)[1] > .95 and fit.pull(9, 0, 0, 9, 200)[0] > 1000
    e = 1e-6; g = (fit.pull(1 + e, 1, 1, 1.01, 200)[0] - fit.pull(1 - e, 1, 1, 1.01, 200)[0]) / (2 * e); assert abs(g - 200 * fit.pull(1, 1, 1, 1.01, 200)[1]) < .01      # the pull is the slope of the pair loss, up to the fixed factor "scale"
    o = fit.order(10, 4, 2, 1); assert [len(x) for x in o] == [4, 4, 2] * 2 and sorted(sum(o[:3], [])) == list(range(10))


def test_balance():
    assert fit.balance(["stop"] * 90 + ["go"] * 45 + ["solve"] * 5) == {"stop": .75, "go": 1.5} and fit.balance(["stop"] * 9) == fit.balance([]) == {}


def test_lessons_by_the_rule_of_the_exam(tmp_path):
    """A cut-off try whose answer stood at the cut is no bad example; one without the answer is; lessons of the weak sorts only fill up."""
    t = Tok(); R, D = [], []

    def add(i, *what):
        for c, n in what:
            if c in ("stood", "failed", "asked not", "half"): D.extend(dict(n=len(R), first="open", place=p, ok=ok) for p, v in {"stood": [(100, (0, 0)), (900, (1, 1))], "failed": [(100, (1, 1)), (900, (0, 0))], "half": [(900, (1, 0))], "asked not": []}[c] for ok in v); R.append(row(i, "open", n, "length"))
            else: R.append(row(i, c, n))
    add("1/A", ("solved", 50), ("stood", 160)); add("2/A", ("solved", 50), ("failed", 160)); add("3/A", ("solved", 50), ("asked not", 160)); add("4/A", ("stood", 160), ("failed", 161)); add("5/A", ("solved", 50), ("half", 160), ("wrong", 70)); add("6/A", ("solved", 40), ("solved", 90)); add("7/A", ("stood", 160), ("wrong", 80))
    (tmp_path / "r.jsonl").write_text("\n".join(map(json.dumps, R))); (tmp_path / "e.jsonl").write_text("\n".join(map(json.dumps, D))); end = pairs.saved(tmp_path / "e.jsonl"); assert end == {1: 1, 3: 0, 6: 1, 7: 0, 9: .5, 13: 1}
    C = {(i, k) for i, k, _, _ in pairs.choose(R, end=end)}; assert C == {("1/A", "hand"), ("2/A", "solve"), ("3/A", "unsure"), ("4/A", "stood"), ("5/A", "solve"), ("5/A", "unsure"), ("6/A", "short"), ("7/A", "stood")}
    assert {(i, k) for i, k, _, _ in pairs.choose(R)} == {("1/A", "solve"), ("2/A", "solve"), ("3/A", "solve"), ("5/A", "solve"), ("6/A", "short"), ("7/A", "x")} - {("7/A", "x")}      # without marks at the cut: as before
    S = dict(tries=str(tmp_path / "r.jsonl"), demanded=str(tmp_path / "e.jsonl"), pairs=str(tmp_path / "p.json"), longest=60, held=0, kinds=["solve"]); o = pairs.main(S, t, lambda i: "Q")["learn"]; assert [q["sort"] for q in o] == ["solve", "solve", "stood", "stood", "unsure", "unsure", "hand"] and {q["kind"] for q in o} == {"solve"}
    pairs.LEAST = 3
    try: assert [q["sort"] for q in pairs.main(S, t, lambda i: "Q")["learn"]] == ["solve", "solve", "stood", "stood"]
    finally: pairs.LEAST = 40
    one = fit.cost(o[0]); few = pairs.main(S | dict(words=2.5 * one), t, lambda i: "Q")["learn"]; assert [q["sort"] for q in few[:2]] == ["solve", "solve"] and sum(map(fit.cost, few)) <= 2.5 * one
    tight = pairs.main(S | dict(longest=33), t, lambda i: "Q")["learn"]; assert all(len(q["ask"]) + len(q["good"]) <= 33 and len(q["bad"]) <= len(q["good"]) or q["sort"] != "stood" for q in tight)


def test_stop_or_go_takes_at_most_a_third_of_the_reading(tmp_path, monkeypatch):
    import types, stopgo; monkeypatch.setitem(sys.modules, "demand", types.SimpleNamespace(found=lambda *a: []))      # the real one needs the card's machine
    t = Tok(); R = [row(f"{i}/A", c, 50) for i in range(30) for c in ("solved", "wrong")]; (tmp_path / "r.jsonl").write_text("\n".join(map(json.dumps, R))); (tmp_path / "e.jsonl").write_text("")
    F = [dict(id=f"{i}/B", kind=("stop", "go")[i % 2], ask=[1] * 98, good=[2], bad=[3], scale=.5) for i in range(60)]; monkeypatch.setattr(stopgo, "build", lambda *a: dict(learn=list(F), held=[]))
    S = dict(tries=str(tmp_path / "r.jsonl"), demanded=str(tmp_path / "e.jsonl"), pairs=str(tmp_path / "p.json"), longest=400, held=0, kinds=["solve"], way="both"); every = pairs.main(dict(S), t, lambda i: "Q")["learn"]; size = lambda v: sum(map(fit.cost, v)); fork = lambda v: [q for q in v if q["kind"] != "solve"]
    assert len(fork(every)) == 60 and len(every) == 90      # no limit: everything
    few = pairs.main(S | dict(words=3000), t, lambda i: "Q")["learn"]; assert size(few) <= 3000 and 900 <= size(fork(few)) <= 1000 and size(few) > 2800 and {q["kind"] for q in few} == {"solve", "stop", "go"}
    more = pairs.main(S | dict(words=6000), t, lambda i: "Q")["learn"]; assert len(more) - len(fork(more)) == 30 and size(fork(more)) > 2000 and 5900 <= size(more) <= 6000      # every other lesson is in: what is left goes to the forks
    much = pairs.main(S | dict(words=size(every)), t, lambda i: "Q")["learn"]; assert len(much) == 90      # room is left: the forks put aside come back
    alone = pairs.main(S | dict(words=2000, way="stopgo"), t, lambda i: "Q")["learn"]; assert len(alone) == 20      # nothing else to read: no third


def test_steer():
    """The rate climbs while the lessons do not carry yet, rests on the way, falls when they carry too far, and keeps its bounds."""
    assert fit.steer(1, .1, .5, 10) == 2 and fit.steer(1, .3, .5, 10) == 1 and fit.steer(1, 1.2, .5, 10) == .5 and fit.steer(8, 0, .5, 10) == 10 and fit.steer(.3, 9, .5, 10) == .25 and fit.steer(4, -1, .5, 10) == 8
    for power in (.002, .01, .05, .3):      # lead won per step at the start rate; the lead follows the sum of the steps
        lead, boost = 0, 1
        for k in range(24):
            lead += power * boost
            if k % 3 == 2: boost = fit.steer(boost, lead, 1. * (k + 1) / 24, 10)
        assert (.4 < lead < 3) or power == .002 and lead < .4, (power, lead)
