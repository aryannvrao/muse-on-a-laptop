import judge as J


def problem(deaf, same, alien, said=(False,) * 4, n=4): return dict(id="x", answer="77", points=[dict(deaf=[(p, p > .5) for p in deaf], same=[(p, p > .5) for p in same], alien=[(p, p > .5) for p in alien], said=list(said)) for _ in range(n)])


def test_helps_together():
    q = [problem([.1] * 4, [.1] * 4, [.1] * 4)] * 14 + [problem([.1] * 4, [.9] * 4, [.1] * 4)] * 6; assert J.verdict(q) == "HEARING HELPS, HARMLESS, TOGETHER MORE THAN ANY ALONE"


def test_only_copying():
    q = [problem([.1] * 4, [.1] * 4, [.1] * 4)] * 14 + [problem([.1, .1, .1, .9], [.9] * 4, [.1, .1, .1, .9], (False, False, False, True))] * 6; assert J.verdict(q) == "HEARING HELPS, HARMLESS, ONLY COPYING"


def test_listening_alone_explains_it():
    q = [problem([.1] * 4, [.2] * 4, [.2] * 4)] * 20; assert "HELPS" not in J.verdict(q)


def test_dead_and_few():
    assert J.verdict([problem([.3] * 4, [.3] * 4, [.3] * 4)] * 20) == "DEAD"; assert J.verdict([problem([.3] * 4, [.9] * 4, [.3] * 4)] * 5) == "TOO FEW"


def test_place_of_the_number(): assert J.stands("a" * 50 + " 77 " + "b" * 50, "77", 60, 100) and not J.stands("a" * 50 + " 77 " + "b" * 50, "77", 40, 100) and not J.stands("1772", "77", 1, 1)
