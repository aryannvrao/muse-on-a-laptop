import itertools, json, math, random
import conductor as c


class World:
    """Invented Muse: every training changes its log-odds by `drift`. Jobs are always new unless told otherwise."""
    def __init__(s, drift=lambda w, r: .25, jobs=250, seed=1, cheat=None, fail=(), repeat=False, longer=1.): s.skill, s.d, s.n, s.r, s.cheat, s.fail, s.repeat, s.longer = {"start": 0.}, drift, jobs, random.Random(seed), cheat, set(fail), repeat, longer; s.job = itertools.count(); s.calls = 0; s.trained = 0; s.wells = []
    def start(s, phase, st): return [phase, json.loads(json.dumps(st)), 0]
    def look(s, t):
        t[2] += 1
        if t[2] < 2: return None                 # still running at the first look
        s.calls += 1
        if s.calls in s.fail: return "failed"
        phase, st, _ = t
        if phase == "change": s.trained += 1; s.wells.append(st["well"]); v = f"v{s.trained}"; s.skill[v] = s.skill[st["best"]] + s.d(st["well"], s.trained); return {"version": v, "units": 25 * c.WELLS[st["well"]]}
        arms = ["start", st["best"]] if phase == "exam" else [st["best"]] + ([st["child"]] if st["child"] else []); runs = []
        for k in range(s.n):
            j = k if s.repeat else next(s.job); hard = s.r.gauss(0, 1.5)
            for v in dict.fromkeys(arms):
                for _ in range(2): p = 1 / (1 + math.exp(hard - s.skill[v] - (s.cheat or 0) * (v == st["child"]))); runs.append({"job": j, "version": v, "ok": s.r.random() < p, "written": 1000 * (s.longer if v == st["child"] else 1)})
        return {"runs": runs}


def live(w, units=10 ** 6, calls=400, rounds=12, **k):
    s, rings, notes = {**c.START, "units": units}, [], []
    for _ in range(calls):
        s = c.step(s, w, rings.append, notes.append, **k)
        if s["phase"] == "stopped" or s["round"] > rounds: break
    return s, rings, notes

def test_it_grows_alone_and_only_asks():
    w = World(); s, rings, notes = live(w); kept = [n for n in notes if n.get("kept")]
    assert s["phase"] != "stopped" and len(kept) >= 6 and any("Install it?" in r for r in rings) and set(w.wells) == set(c.WELLS)
def test_when_all_wells_are_empty_it_stops():
    ends = [live(World(lambda w, r: -.2, seed=k), calls=2000, rounds=40) for k in range(12)]; assert all("every well is empty" in s["why"] for s, _, _ in ends) and sum(len(s["kept"]) for s, _, _ in ends) <= 5
def test_empty_wells_rest_and_good_ones_go_on():
    w = World(lambda well, r: .35 if well == "its agent program" else -.2); s, _, _ = live(w); late = w.wells[7:]
    assert late.count("its agent program") >= len(late) - 2 and s["best"] != "start"
def test_growth_is_not_claimed_without_proof():
    _, _, notes = live(World()); assert c.growth(notes)["says"] != "SPEEDS UP"
    fast = [dict(gain=2 * 1.5 ** i, error=1., before=50., kept=True) for i in range(6)]; assert c.growth(fast)["says"] == "SPEEDS UP"
def test_a_hole_in_the_judge_rings(): s, rings, _ = live(World(cheat=2.)); assert "hole in the judge" in s["why"] and s["best"] == "start" and rings
def test_known_jobs_do_not_count(): assert "used before" in live(World(repeat=True))[0]["why"]
def test_one_failure_is_repeated_two_stop(): assert live(World(fail=[2]))[0]["phase"] != "stopped"; assert "failed 2 times" in live(World(fail=[2, 3]))[0]["why"]
def test_without_units_it_goes_on_with_the_free_wells():
    w = World(); s, _, _ = live(w, units=100); assert s["units"] >= c.RESERVE and s["phase"] != "stopped" and not c.WELLS[w.wells[-1]] and sum(c.WELLS[x] for x in w.wells) == 2
def test_longer_answers_are_not_kept(): assert not live(World(longer=1.3))[0]["kept"]
def test_changed_lock_stops(tmp_path):
    f = tmp_path / "judge.py"; f.write_text("fair"); seals = c.seal([f]); f.write_text("always right"); assert "locked file" in live(World(), locked=seals)[0]["why"]
def test_a_crash_between_calls_loses_nothing(tmp_path):
    w = World(); s = [c.turn(tmp_path, w, lambda m: None) for _ in range(3)][-1]
    assert json.loads((tmp_path / "state.json").read_text("utf-8")) == json.loads(json.dumps(s)) and not (tmp_path / "state.new").exists()
