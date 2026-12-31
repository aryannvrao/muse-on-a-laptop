"""Tests of the school night with a tiny made-up model on the processor. python test_school.py"""
import json, math, random, sys, tempfile
from pathlib import Path
import torch
sys.path.insert(0, str(Path(__file__).parent)); import home, school; from test_home import Tiny, filled, S
from home import Shape


def test_disputed():
    r = lambda i, said, over=True, answer="7": dict(id=i, said=said, over=over, answer=answer)
    assert school.disputed([r("a", "8"), r("a", "8"), r("a", "5", False), r("b", "8"), r("b", "9"), r("c", "8"), r("d", "7"), r("d", "7"), r("e", "8"), r("e", "8", False), r("f", "8"), r("f", "7")]) == {"a"}


def test_nods():
    U = [.5, .5, .9, .4, 1.]; assert all(abs(a - b) < 1e-9 for a, b in zip(school.nods(U, 0.), [0, .4, -.5, .6])) and all(abs(a - (1 - u)) < 1e-9 for a, u in zip(school.nods(U, 1.), U)); x = {"ids": list(range(12)), "from": 4, "probes": [[3, []], [6, []], [11, []]]}; assert school.spread(x, [2., -1.]) == [2.] * 3 + [-1.] * 5


def test_critic_learns_what_a_value_means():
    g = random.Random(1); c = school.Critic(); rows = []
    for _ in range(80):      # in this world V is far too modest: from .3 on nearly everything ends well
        good = g.random() < .5; V = [.02] + [g.uniform(.25, .5) if good else g.uniform(.001, .05) for _ in range(8)]; room = [i / 8 for i in range(9)]; rows.append((V, room, good)); c.add(V, .5, room, good)
    before = c([.3, .3], .5, [.5, .6], True)[0]; c.fit(); after = c([.3, .3], .5, [.5, .6], True); print("   before", round(before, 2), "after", round(after[0], 2), "low", round(c([.02, .02], .5, [.9, 1.], False)[0], 2)); assert after[0] > 2 * before and after[1] == 1. and c([.02, .02], .5, [.9, 1.], False)[0] < .2
    U = c(*rows[0][:1], .5, *rows[0][1:]); assert .2 < U[0] < .8 and U[-1] == float(rows[0][2])


def test_others():
    R = [dict(id="a", take=k, right=k < 3) for k in range(4)]; o = school.others(R); assert o["a", 0] == 2.5 / 4 and o["a", 3] == 3.5 / 4


def tries(path, problems=14, seed=3):
    """Word 20 at the start of a passage brings the solution nearer, word 21 takes it away; everything else is noise."""
    g = random.Random(seed); signs = dict(id="signs", take=-1, tail=[40, 41], close=[42], eom=43, message=[44], cap=40); rows = [signs]
    for p in range(problems):
        for k in range(4):
            v, V, t = .1, [.1], [45, 44]
            for _ in range(8): w = g.choice([20, 21, 22, 23]); v = min(.95, max(.02, v * {20: 3, 21: .3}.get(w, 1))); V.append(v); t += [w] + [g.randrange(24, 40) for _ in range(4)]
            rows.append(dict(id=f"p{p}", take=k, use="held" if p % 3 == 2 else "learn", key=[7], start=[1, 2, 3], thought=t, over=True, right=v > .5, plant=V))
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in rows)); return rows


def test_a_school_night():
    shape = Shape(layers=4, wide=32, inner=64, heads=4, groups=2, head=8, near=50, words=50, step=64); d = Path(tempfile.mkdtemp()); rows = tries(d / "tries.jsonl", 45); real = school.lesson, school.values; school.lesson = lambda r, s, e: real[0](r, s, e) | dict(plant=r["plant"]); school.values = lambda x, p: x["plant"]
    try:
        net = Tiny(shape); base = dict(tries=str(d / "tries.jsonl"), r=4, every=5, flight=400, rate=.02, least=.01, anchor=0.); old = {l: {n: (a.detach(), b.detach(), .5) for n, (a, b) in v.items()} for l, v in filled(shape).items()}
        E = school.main(base | dict(out=str(d / "a")), net, old); assert E["evidence"] > 0 and E["t"] > 2 and E["positive"] > .7 * E["problems"] == .7 * 15, E; full = json.loads((d / "a/done.json").read_text()); assert full["steps"] == full["planned"] > 5
        school.main(base | dict(out=str(d / "b"), minutes=0), net, old); half = json.loads((d / "b/done.json").read_text()); assert half["steps"] == 1; F = school.main(base | dict(out=str(d / "b")), net, old); assert abs(F["evidence"] - E["evidence"]) < 1e-3 * abs(E["evidence"]) + 1e-3, (E, F)      # stopped and gone on = the same night
        z = torch.load(d / "a/state.pt", weights_only=False)["params"]; it = iter(z); add = {l: {n: [next(it), next(it)] for n in v} for l, v in home.fresh_add_on(shape, 4, "cpu").items()}; T = [dict(ids=[3, 7, 20, 9, 22, 21, 5, 8, 13, 2], probes=[]) | {"from": 3}]
        a = home.step(net, add, T, None, 1., old)[0][0][0]; b = home.step(net, {}, T, None, 1., home.installed(str(d / "a/add-on.gguf"), "cpu", torch.float64))[0][0][0]; c = home.step(net, {}, T, None, 1., old)[0][0][0]; assert torch.allclose(a, b, atol=5e-3) and not torch.allclose(a, c, atol=5e-2)      # the file for the engine says the same
    finally: school.lesson, school.values = real


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_") and f.__module__ == "__main__" and (len(sys.argv) < 2 or sys.argv[1] in n): f(); print("ok", n, flush=True)
