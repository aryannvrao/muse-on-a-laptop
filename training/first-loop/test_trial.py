import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import fit, trial


def test_lessons_have_full_length_and_differ():
    for w in (list(range(50, 900)), [5] * 40 + list(range(60, 99))):
        D = trial.lessons(w, 4096); a, b, c = D["learn"]; assert len(b["ask"]) + len(b["good"]) == len(b["ask"]) + len(b["bad"]) == len(c["ask"]) + 2 == 4096 and c["good"][0] != c["bad"][0] and len(c["bad"]) == 1 and {p["kind"] for p in D["held"]} == {"solve", "go"} and D["held"][1]["good"] == c["bad"]
    assert fit.cost(c) == 4096 and fit.cost(b) == 2.25 * 4096
