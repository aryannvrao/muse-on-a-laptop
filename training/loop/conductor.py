"""The conductor: runs Muse's improvement loop without a human, one step per call. python conductor.py STATE_FOLDER   (a timer calls it every hour)
practise (best and newest version side by side on NEW jobs) -> judge -> make a new version -> practise ...
New versions come from five wells in turn, because one well alone runs dry (spring.py): training on given tasks; training on harder tasks that Muse made itself; changes to its agent program; add-ons of other people; a newer open base model.
A well that gave nothing twice rests for eight rounds. Without card units the loop goes on with the wells that need none.
It owns no intelligence and no rights: it starts runs, waits, counts, keeps or drops. Only fixed rules decide. The judge, the exam, the rules and this file are locked (hashes): a version of Muse can never change what measures it.
It stops and rings when something is odd. It never touches the Muse app: a better version is laid ready and the user is asked.
Rule from keep_rule.py: keep a version when it is better with at least 80% certainty. "machine" does the outside work: start(step, state) -> ticket, look(ticket) -> None | "failed" | result."""
import hashlib, json, math, random, sys, time
from pathlib import Path

SURE, BELIEF, SPREAD = .80, 2., 6.          # points a training is worth on average and its spread, before looking
MARKED, UNITS, RESERVE = 300, 45, 20        # marked runs needed for a training; most units one training may cost; units never touched
WELLS = {"given tasks": True, "its own harder tasks": True, "its agent program": False, "add-ons of others": False, "a newer base model": True}      # True: costs card units
EMPTY, REST = 2, 8                           # empty rounds in a row before a well rests, and for how many rounds
FAILS, JUMP, FALL, EXAM = 2, 15., -5., 4    # brakes: failed runs in a row, a gain too good to be true, loss in the locked exam, rounds between exams
LONGER = 1.10                               # a version that writes over 10% more is not kept
START = {"phase": "practise", "round": 1, "best": "start", "child": None, "kept": [], "marked": 0, "units": 0, "well": None, "turn": 0, "empty": {}, "rest": {}, "fails": 0, "since_exam": 0, "ticket": None, "used_jobs": [], "why": ""}


def compare(runs, best, child, draws=2000, seed=1):
    """Paired by job. -> gain in points, its error, certainty that the child is better, words of the child against the best."""
    per = {}
    for r in runs: per.setdefault(r["job"], {}).setdefault(r["version"], []).append(r)
    P = [(j[best], j[child]) for j in per.values() if best in j and child in j]; n, rnd = len(P), random.Random(seed); ok = lambda L: sum(x["ok"] for x in L) / len(L)
    if n < 20: return {"jobs": n, "gain": 0., "error": 99., "sure": 0., "words": 1., "before": 0.}
    d = [100. * (ok(c) - ok(b)) for b, c in P]; m = sum(d) / n; s = [sum(rnd.choices(d, k=n)) / n for _ in range(draws)]; mid = sum(s) / draws; e = max((sum((x - mid) ** 2 for x in s) / draws) ** .5, 100 / n)
    w = 1 / e ** 2; w0 = 1 / SPREAD ** 2; after, sd = (m * w + BELIEF * w0) / (w + w0), (w + w0) ** -.5
    words = lambda k: sum(sum(x["written"] for x in p[k]) / len(p[k]) for p in P)
    return {"jobs": n, "gain": round(m, 2), "error": round(e, 2), "sure": round(.5 * (1 + math.erf(after / sd / 2 ** .5)), 3), "words": round(words(1) / max(1, words(0)), 3), "before": round(100 * sum(ok(b) for b, _ in P) / n, 1)}


def next_well(s):
    """Whose turn is it? None: every well rests."""
    names = list(WELLS)
    for i in range(len(names)):
        k = (s["turn"] + i) % len(names); w = names[k]
        if s["rest"].get(w, 0) <= s["round"] and (not WELLS[w] or (s["marked"] >= MARKED and s["units"] - UNITS >= RESERVE)): return w, (k + 1) % len(names)
    return None, s["turn"]


def growth(ledger):
    """Do the gains grow or shrink from round to round? Factor 1 = steady, over 1 = exponential; only an interval wholly over 1 counts as proof."""
    sys.path[:0] = [str(Path(__file__).resolve().parents[4] / "muse-harness" / "lab")]; import evolve
    return evolve.growth([dict(fresh=dict(points=x["gain"], se=x["error"], before=x["before"]), kept=x["kept"], hours=1) for x in ledger if "kept" in x])


def seal(files): return {str(f): hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files}


def step(s, machine, ring, note, locked=None):
    """One call: look at the running step, or decide the next one. Returns the new state."""
    s = {**s}
    def stop(why): s.update(phase="stopped", ticket=None, why=why); note({"round": s["round"], "stopped": why}); ring(why); return s
    if s["phase"] == "stopped": return s
    if locked and seal(locked) != locked: return stop("a locked file has changed")
    if s["ticket"] is None:
        if s["phase"] == "change":
            w, turn = next_well(s)
            if not w: return stop("every well is empty: the loop needs something new from outside")
            s.update(well=w, turn=turn)
        s["ticket"] = machine.start(s["phase"], s); return s
    got = machine.look(s["ticket"])
    if got is None: return s
    s["ticket"] = None
    if got == "failed":
        s["fails"] += 1; note({"round": s["round"], "phase": s["phase"], "failed": s["fails"]}); return stop(f"{s['phase']} failed {s['fails']} times") if s["fails"] >= FAILS else s
    s["fails"] = 0
    if s["phase"] == "change":
        s.update(phase="practise", child=got["version"], units=s["units"] - got["units"], marked=0 if WELLS[s["well"]] else s["marked"], round=s["round"] + 1); note({"round": s["round"], "made": got["version"], "well": s["well"], "units_left": s["units"]}); return s
    if s["phase"] == "exam":                # hidden questions, the best version against the very first one; seen by nobody but this line
        c = compare(got["runs"], "start", s["best"]); s["since_exam"] = 0; note({"round": s["round"], "exam": c})
        if c["gain"] <= FALL: return stop(f"locked exam: {s['best']} is {-c['gain']:.0f} points below the start")
        ring(f"Muse {s['best']} is ready: {c['gain']:+.0f} points in the locked exam. Install it?") if c["sure"] >= .95 else None
        s["phase"] = "change"; return s
    old = set(s["used_jobs"]); again = {r["job"] for r in got["runs"]} & old
    if again: return stop(f"{len(again)} jobs were used before")
    s["used_jobs"] = s["used_jobs"] + sorted({r["job"] for r in got["runs"]}); s["marked"] += len(got["runs"])
    if s["child"]:
        c = compare(got["runs"], s["best"], s["child"]); keep = c["sure"] >= SURE and c["words"] <= LONGER; note({"round": s["round"], "best": s["best"], "child": s["child"], "well": s["well"], **c, "kept": keep})
        if c["gain"] > JUMP and c["gain"] > 3 * c["error"]: return stop(f"{s['child']} gained {c['gain']:.0f} points at once: look for a hole in the judge")
        if keep: s.update(best=s["child"], kept=s["kept"] + [s["child"]], empty={**s["empty"], s["well"]: 0}, since_exam=s["since_exam"] + 1)
        else:
            n = s["empty"].get(s["well"], 0) + 1; s["empty"] = {**s["empty"], s["well"]: n}
            if n >= EMPTY: s["rest"] = {**s["rest"], s["well"]: s["round"] + REST}; s["empty"][s["well"]] = EMPTY - 1      # after its rest one more empty round is enough
        s["child"] = None
    s["phase"] = "exam" if s["since_exam"] >= EXAM else "change" if s["marked"] >= MARKED else "practise"; return s


def turn(folder, machine, ring, locked=()):
    """Called by the timer. The state is written whole or not at all, so a crash or a reboot loses nothing."""
    folder = Path(folder); f, seals = folder / "state.json", folder / "locked.json"; s = json.loads(f.read_text("utf-8")) if f.exists() else dict(START)
    if locked and not seals.exists(): seals.write_text(json.dumps(seal(locked)), "utf-8")
    def note(x):
        with open(folder / "ledger.jsonl", "a", encoding="utf-8") as out: out.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M"), **x}) + "\n")
    s = step(s, machine, ring, note, json.loads(seals.read_text("utf-8")) if seals.exists() else None); t = f.with_suffix(".new"); t.write_text(json.dumps(s), "utf-8"); t.replace(f); return s


if __name__ == "__main__": sys.exit("The machine (Kaggle and Colab commands) is not connected yet: see automatic-loop.md, step 2.")
