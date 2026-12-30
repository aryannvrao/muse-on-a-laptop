import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import stopgo as S
from test_one import Tok
text = lambda ids: "".join(map(chr, ids)); T = "\n\n".join(f"Step {i}: " + "so it goes on and on, " * 8 for i in range(20)); R = dict(id="7/A", take=0, cls="solved", tokens=900, thinking=T, text="42", end="stop")


def test_places_are_paragraph_ends_away_from_the_borders():
    P = S.places(T); assert len(P) == 5 and all(T.startswith("\n\n", p) and 300 <= p <= len(T) - 300 for p in P) and S.places("one paragraph " * 99) == [] and [abs(p / len(T) - s) < .05 for p, s in zip(P, S.SHARES)] == [True] * 5


def test_choose_what_the_marks_prove():
    y, n = (True, "42"), (False, "wrong one"); m = lambda *v: dict(zip((10, 20, 30, 40, 50), v))
    assert S.choose(R, m([n, n], [n, n], [y, y], [y, y], [y, y])) == [("stop", 30, "42"), ("go", 20, "wrong one")]
    assert S.choose(R, m([y, y], [n, n], [y, n], [y, y], [y, y])) == [("stop", 40, "42"), ("go", 20, "wrong one")]      # an early hit by luck does not count
    assert S.choose(R, m(*[[y, y]] * 5)) == [("stop", 10, "42")] and S.choose(R, m(*[[n, n]] * 5)) == [("go", 50, "wrong one")] and S.choose(R, m(*[[y, n]] * 5)) == []
    cut = dict(R, cls="open", end="length"); assert S.choose(cut, m(*[[n, n]] * 4, [y, y])) == [("stop", 50, "42")] and S.choose(cut, m(*[[n, n]] * 5)) == []      # nobody knows whether going on would have helped


def test_pair_parts_where_the_ways_part():
    p = S.places(T)[1]; a = S.pair(Tok(), "Q", R, "stop", p, "42", "high"); assert text(a["ask"]) == "[user high]Q[/][bot]<t>" + T[:p] and text(a["good"]) and "</t>42[/]".startswith(text(a["good"])) and text(a["bad"]) and T[p:].startswith(text(a["bad"])) and len(a["good"]) == S.STOP and len(a["bad"]) == 1 and a["scale"] == S.BETA
    b = S.pair(Tok(), "Q", R, "go", p, "wrong", "high"); assert T[p:].startswith(text(b["good"])) and "</t>wrong[/]".startswith(text(b["bad"])) and len(b["good"]) == 1 and len(b["bad"]) == S.STOP and a["good"][0] != a["bad"][0]


def test_build_keeps_the_balance_and_the_length():
    y, n = (True, "42"), (False, "no"); P = S.places(T); F = [(dict(R, id=f"{i}/A"), {p: [y, y] if i < 90 or k > 2 else [n, n] for k, p in enumerate(P)}) for i in range(100)]
    o = S.build(F, Tok(), lambda i: "Q", 99999, level="high"); k = [p["kind"] for v in o.values() for p in v]; assert k.count("go") == 10 and k.count("stop") == 20 and o["held"]; assert not any(S.build(F, Tok(), lambda i: "Q", 500, level="high").values()) and sum(map(len, S.build(F, Tok(), lambda i: "Q", 99999, level="high", most=7).values())) == 7
    assert len(S.probes([dict(R, id="1/A", take=i) for i in range(4)] + [dict(R, id="2/A", cls="wrong")])) == 10


def test_cut_thoughts_give_at_most_half_of_the_stops_and_stand_mixed():
    y, n = (True, "42"), (False, "no"); P = S.places(T); F = [(dict(R, id=f"{i}/A", cls="open" if i < 40 else "solved"), {p: [n, n] if k < 3 else [y, y] for k, p in enumerate(P)}) for i in range(60)]
    o = S.build(F, Tok(), lambda i: "Q", 99999, share=0, level="high")["learn"]; stop = [int(p["id"].split("/")[0]) < 40 for p in o if p["kind"] == "stop"]; assert len(stop) == 40 and sum(stop) == 20 and 0 < sum(stop[:20]) < 20 and sum(p["kind"] == "go" for p in o) == 20
