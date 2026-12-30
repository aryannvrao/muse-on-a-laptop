import argparse, datetime as D, subprocess, sys, time
import pytest, night as N


@pytest.fixture
def go(tmp_path, monkeypatch):
    monkeypatch.setattr(N, "STEP", .2); monkeypatch.setattr(N.S, "on_mains", lambda: True); monkeypatch.setattr(N.S, "full_screen", lambda: False); monkeypatch.setattr(N.L, "battery", lambda: 90)
    monkeypatch.setattr(N.L, "busy", lambda: []); monkeypatch.setattr(N.E, "memory_free", lambda: 20); monkeypatch.setattr(N, "quiet", lambda: 9999); said = []
    def start(command, say=lambda s: None, minutes=1, after=None, begin=0, sleep=lambda s: time.sleep(min(s, .3))):
        t = D.datetime.now(); f = lambda m: (t + D.timedelta(minutes=m)).strftime("%H:%M")
        a = argparse.Namespace(log=str(tmp_path / "log"), start=f(begin), until=f(minutes + 1), after=after, done=str(tmp_path / "done"), env=["X=1"], asked=False, room=17, command=[sys.executable, "-c", command]); return N.run(a, lambda s: (said.append(s), say(s)), sleep), said
    return start


def left(): return subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | ? { $_.CommandLine -match '77\\.25' } | measure).Count"], capture_output=True, text=True).stdout.strip()


def test_runs_to_the_end(go, tmp_path):
    code, said = go("import os; assert os.environ['X'] == '1'"); assert code == 0 and (tmp_path / "done").exists() and "start" in said


@pytest.mark.parametrize("what", ["person", "mains", "game", "memory", "screen"])
def test_gives_the_laptop_back_and_goes_on(go, monkeypatch, tmp_path, what):
    f = tmp_path / "flag"; said_ = []; on = lambda: f.exists() and not any(s.startswith("stopped") for s in said_)      # trouble begins once the program really runs
    if what == "person": monkeypatch.setattr(N, "quiet", lambda: 1 if on() else 9999)
    if what == "mains": monkeypatch.setattr(N.S, "on_mains", lambda: not on())
    if what == "game": monkeypatch.setattr(N.L, "busy", lambda: ["cod.exe"] if on() else [])
    if what == "memory": monkeypatch.setattr(N.E, "memory_free", lambda: .5 if on() else 20)
    if what == "screen": monkeypatch.setattr(N.S, "full_screen", on)
    code, said = go(f"import pathlib; f = pathlib.Path(r'{f}'); first = not f.exists()\nif first:\n    import subprocess,sys,time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(77.25)']); f.write_text('x'); time.sleep(60)", said_.append)
    assert code == 0 and said.count("start") == 2 and sum(s.startswith("stopped") for s in said) == 1, said
    assert left() in ("0", "")      # nothing it started is left


def test_does_not_start(go, monkeypatch):
    monkeypatch.setattr(N.L, "busy", lambda: ["llama-server.exe"]); t = time.time(); real = N.D.datetime
    class Clock(real):
        @classmethod
        def now(cls): return real.now() + D.timedelta(minutes=(time.time() - t) * 40)
    monkeypatch.setattr(N.D, "datetime", Clock); code, said = go("raise SystemExit"); assert code == 2 and "start" not in said and any("llama-server" in s for s in said)


def test_gives_up_after_three_crashes(go): code, said = go("raise SystemExit(3)", minutes=5); assert code == 1 and said.count("start") == 3


def test_hours():
    now = D.datetime(2026, 12, 28, 23, 20); assert N.when("23:41", now).day == 28 and N.when("07:30", now) == D.datetime(2026, 12, 29, 7, 30) and N.when("23:41", D.datetime(2026, 12, 29, 0, 10)) .day in (28, 29)


def test_a_run_the_user_asked_for_does_not_mind_the_keyboard(monkeypatch):
    monkeypatch.setattr(N.S, "on_mains", lambda: True); monkeypatch.setattr(N.S, "full_screen", lambda: False); monkeypatch.setattr(N.L, "battery", lambda: 90); monkeypatch.setattr(N.L, "busy", lambda: []); monkeypatch.setattr(N.E, "memory_free", lambda: 20); monkeypatch.setattr(N, "quiet", lambda: 1)
    assert N.not_now(False) == N.not_now(True) == "somebody is at the laptop" and N.not_now(False, True) is N.not_now(True, True) is None
    monkeypatch.setattr(N.L, "busy", lambda: ["cod.exe"]); assert "cod.exe" in N.not_now(True, True); monkeypatch.setattr(N.L, "busy", lambda: []); monkeypatch.setattr(N.S, "full_screen", lambda: True); monkeypatch.setattr(N, "front", lambda: "comet"); assert N.not_now(True, True) is None and N.not_now(True); monkeypatch.setattr(N, "front", lambda: "witcher3"); assert N.not_now(True, True) == "something fills the screen"


def test_never_waits_for_memory_it_cannot_get(go, monkeypatch, tmp_path):      # 29 December 2026: stopped once, then 21.5 GB asked for with 21.2 free, for the rest of the night
    f = tmp_path / "flag"; said_ = []; monkeypatch.setattr(N.E, "memory_free", lambda: 17.2 if not f.exists() or any(s.startswith("stopped") for s in said_) else .5)
    code, said = go(f"import pathlib, time; f = pathlib.Path(r'{f}'); first = not f.exists(); f.write_text('x')\nif first: time.sleep(60)", said_.append, minutes=3, sleep=lambda s: time.sleep(min(s, .02))); assert code == 0 and said.count("start") == 2 and "the next start needs 19.0 GB" in said, said
