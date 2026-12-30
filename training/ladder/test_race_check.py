import sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import race_check as R


def test_race():
    r = lambda i, k, c, n: dict(id=i, take=k, cls=c, tokens=n); assert R.race([r(1, 0, "open", 9), r(1, 1, "solved", 8)]) == 1 and R.race([r(1, 0, "wrong", 3), r(1, 1, "solved", 8)]) == 0 and R.race([r(1, 0, "open", 9)] * 2) == 0
    rows = [x for n in range(40) for x in (r(n, 0, "open" if n % 4 == 0 else "solved", 9), r(n, 1, "solved", 8), r(n, 2, "wrong", 1))]; assert R.report(rows) is True
    assert R.report([x for n in range(40) for x in (r(n, 0, "wrong" if n % 4 == 0 else "solved", 5), r(n, 1, "solved", 8))]) is False and R.report(rows[:9]) is None


def test_a_cut_thought_is_asked_first():
    r = lambda i, k, c, n: dict(id=i, take=k, cls=c, tokens=n); rows = [x for n in range(40) for x in (r(n, 0, "open", 9), r(n, 1, "open" if n % 4 == 0 else "solved", 8))]
    asked = [dict(n=k, place=p, ok=ok, first=x["cls"]) for k, x in enumerate(rows) for p, ok in ((5, False), (9, True), (9, True))]; R.last_calls(rows, asked)
    assert rows[0]["called"] == 1 and "called" not in rows[3] and R.race(rows[:2]) == 1 and R.report(rows) is False      # everybody had the answer: racing wins nothing
