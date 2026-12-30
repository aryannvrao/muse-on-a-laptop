import json, os
import line


def go(tmp_path, answers, jobs, hours=2, every=30, left=lambda n: {}):
    seen, now = [], [0.]; [(tmp_path / j["dir"]).mkdir(exist_ok=True) for j in jobs]; [(tmp_path / j["dir"] / j["job"]).write_text(json.dumps(dict(id=j["job"]))) for j in jobs]; here = os.getcwd()
    def main(job):
        assert os.path.exists(job["id"]); seen.append((round(now[0] / 60), job["id"])); a = answers.get(job["id"], [2]); c = a.pop(0) if len(a) > 1 else a[0]
        if isinstance(c, tuple): now[0] += 60 * c[1]; c = c[0]      # (code, minutes)
        return c
    codes = line.stand(dict(jobs=[j | dict(dir=str(tmp_path / j["dir"])) for j in jobs], every=every, hours=hours), main, lambda s: now.__setitem__(0, now[0] + s), lambda: now[0], lambda: left(len(seen))); assert os.getcwd() == here; return seen, codes


BIG, A, L = dict(dir="44", job="big", name="44"), dict(dir="46", job="a100", name="46"), dict(dir="46", job="l4", name="look", unless=["46"], after=1); count = lambda seen, x: sum(i == x for _, i in seen)


def test_the_first_job_asks_first_and_the_small_card_waits(tmp_path):
    seen, codes = go(tmp_path, {}, [BIG, A, L]); assert codes == {} and seen[:2] == [(0, "big"), (0, "a100")] and [m for m, i in seen if i == "l4"][0] == 60 and seen[-1][0] <= 120


def test_the_look_is_not_needed_after_the_whole_test(tmp_path):
    seen, codes = go(tmp_path, {"a100": [2, 0]}, [BIG, A, L]); assert codes == {"46": 0} and count(seen, "l4") == 0 and count(seen, "a100") == 2 and seen[-1][1] == "big"


def test_the_look_does_not_replace_the_whole_test(tmp_path): seen, codes = go(tmp_path, {"l4": [0]}, [BIG, A, L]); assert count(seen, "l4") == 1 and seen[-1][1] == "a100"


def test_a_run_is_never_repeated_not_even_after_a_new_start(tmp_path):
    seen, codes = go(tmp_path, {"big": [1]}, [BIG, A]); assert codes == {"44": 1} and count(seen, "big") == 1; seen, codes = go(tmp_path, {}, [BIG, A]); assert count(seen, "big") == 0 and count(seen, "a100") > 1


def test_too_few_units_takes_only_this_job_out(tmp_path): seen, codes = go(tmp_path, {"a100": [3]}, [BIG, A, L]); assert count(seen, "a100") == 1 and count(seen, "l4") > 0 and not list(tmp_path.glob("*/DONE*"))


def test_all_done_ends_the_line(tmp_path): seen, codes = go(tmp_path, {"big": [2, 0], "a100": [0]}, [BIG, A, L]); assert codes == {"44": 0, "46": 0} and len(seen) == 3


def test_a_machine_that_still_runs_stops_the_line(tmp_path):
    seen, codes = go(tmp_path, {"big": [1]}, [BIG, A], left=lambda n: {"gpu": "x"} if n else {}); assert len(seen) == 1 and codes["?"] == 1; seen, codes = go(tmp_path, {}, [A], left=lambda n: {"gpu": "x"}); assert not seen


def test_one_training_only_and_the_lab_waits_for_it(tmp_path):
    J = [BIG | dict(unless=["47"]), dict(dir="47", job="small", name="47", unless=["44"]), A | dict(once=["44", "47"])]; seen, codes = go(tmp_path, {}, J); assert count(seen, "a100") == 0 and count(seen, "small") == count(seen, "big") > 1
    seen, codes = go(tmp_path, {"small": [2, 0], "a100": [2, 0]}, J); assert codes == {"47": 0, "46": 0} and [i for _, i in seen] == ["big", "small", "big", "small", "a100", "a100"]


def test_a_run_that_broke_at_the_start_does_not_block_the_other_training(tmp_path):
    J = [BIG | dict(unless=["47"]), dict(dir="47", job="small", name="47", unless=["44"]), A | dict(once=["44", "47"])]
    seen, codes = go(tmp_path, {"small": [(1, 20)]}, J); assert count(seen, "small") == 1 and count(seen, "big") > 2 and count(seen, "a100") == 0


def test_a_long_run_that_broke_counts_as_the_training(tmp_path):
    J = [BIG | dict(unless=["47"]), dict(dir="47", job="small", name="47", unless=["44"]), A | dict(once=["44", "47"])]
    seen, codes = go(tmp_path, {"small": [(1, 200)]}, J, hours=6); assert count(seen, "big") == 1 and count(seen, "a100") > 1
