import says


def test_only_plain_statements():
    assert [says.says(x) for x in ("Thus solution solved.", "All good.", "Remainder 150. Matches sample output 150.", "Thus algorithm stands.", "The sum stays below n. Good.")] == ["stands", "stands", "match", "stands", ""]
    assert not any(map(says.says, ("Is algorithm correct?", "But this solution is not correct.", "We need to find greedy algorithm.", "If the formula holds, then we continue.", "Let prev = 0.")))


def test_places():
    t = "\n\n".join(["All good."] + ["x" * 400] * 9 + ["Thus solution solved."] + ["y" * 100] * 5 + ["All good."] + ["z" * 900] * 2 + ["Seems correct."] + ["w"]); P = says.places(t)
    assert len(P) == 2 and t[:P[0][0]].endswith("solved.") and t[:P[1][0]].endswith("Seems correct.") and len(says.places(t, most=1)) == 1 and says.places("short") == []
