"""Runs one test on the laptop at night, and only while nobody needs the laptop. The test must be able to go on where it stopped.
It starts only on mains, with nobody at the keyboard for 10 minutes, no game, no full screen, no Muse running and enough free memory.
It stops at once when somebody comes back, the charger is pulled, a game or full screen starts or memory gets short, and goes on when the laptop is free again.
Everything it starts lives in one Windows job: when this program ends for any reason, the engine ends too.
python night.py LOG FROM UNTIL [--after FILE] [--done FILE] [--env A=B] [--asked] [--room GB] -- COMMAND...      FROM, UNTIL: hours like 23:41"""
import argparse, ctypes, datetime as D, os, subprocess, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[3]; sys.path[:0] = [str(R / "muse-harness"), str(R / "muse-harness/bench")]
import engine as E, lanes as L, shift as S
from job import Job
QUIET, ROOM, LOW, STEP = 600, 17, float(os.environ.get("NIGHT_LOW", 1.3)), 15      # seconds without a key, GB free before the start, GB free while it runs, seconds between two looks


def quiet():
    """Seconds since the last key or mouse movement."""
    class Info(ctypes.Structure): _fields_ = [("size", ctypes.c_uint32), ("at", ctypes.c_uint32)]
    i = Info(8); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(i)); return ((ctypes.windll.kernel32.GetTickCount() - i.at) & 0xFFFFFFFF) / 1000


def front():
    """Name of the program whose window is in front (never its title)."""
    u, k = ctypes.windll.user32, ctypes.windll.kernel32; p = ctypes.c_uint32(); u.GetWindowThreadProcessId(ctypes.c_void_p(u.GetForegroundWindow()), ctypes.byref(p)); h = k.OpenProcess(0x1000, False, p.value)
    if not h: return ""
    b, n = ctypes.create_unicode_buffer(1024), ctypes.c_uint32(1024); ok = k.QueryFullProcessImageNameW(ctypes.c_void_p(h), 0, b, ctypes.byref(n)); k.CloseHandle(ctypes.c_void_p(h)); return Path(b.value).stem.lower() if ok else ""


def not_now(running, asked=False, room=ROOM):
    """Why the laptop may not be used now, or None. asked: the user wants this run now, so somebody at the keyboard or a film in the browser is no reason to wait or stop; a game is. Other programs are open then, so more memory must be free (see main)."""
    if not S.on_mains(): return "not on mains"
    if S.full_screen() and not (asked and front() in ("comet", "chrome", "msedge", "firefox", "brave", "claude")): return "something fills the screen"
    if L.battery() < 60: return "battery below 60%"
    busy = [b for b in L.busy() if not (running and b == "llama-server.exe")]
    if busy: return f"{', '.join(busy)} is running"
    free = E.memory_free() or 0
    if free < (LOW if running else room): return f"only {free:.1f} GB of memory free"
    if not asked and quiet() < (STEP + 5 if running else QUIET): return "somebody is at the laptop"


def when(text, now):
    """The next time the clock shows this hour; 07:30 asked for in the evening is tomorrow."""
    h, m = map(int, text.split(":")); t = now.replace(hour=h, minute=m, second=0, microsecond=0); return t if t >= now - D.timedelta(hours=6) else t + D.timedelta(days=1)


def run(a, say, sleep=time.sleep):
    now = D.datetime.now; begin, end = when(a.start, now()), when(a.until, now()); end += D.timedelta(days=end <= begin); say(f"from {begin:%d %H:%M} until {end:%d %H:%M}"); told = None; short = 0; first = a.room
    while now() < end:
        why = "too early" if now() < begin else f"waiting for {Path(a.after).name}" if a.after and not Path(a.after).exists() else not_now(False, a.asked, a.room)
        if why:
            if why.split(" GB")[0][:12] != (told or "")[:12]: say("waiting: " + why); told = why
            if why.startswith("only"): a.room = max(first, a.room - .025)      # 2 GB more are asked for after a stop, but the laptop may never have them: 0.1 less every minute
            sleep(STEP); continue
        told, t0, bad = None, time.time(), 0; say("start")
        with open(a.log + ".child", "ab") as out:
            j = Job(a.command, out, str(R), {**os.environ, **dict(x.split("=", 1) for x in a.env)}); why = None
            while j.p.poll() is None and not why:
                sleep(STEP); w = "time is up" if now() >= end else not_now(True, a.asked); bad = bad + 1 if w else 0
                why = w if w and (bad > 1 or "GB" not in w) else None      # short memory has to show twice
            if why: say("stopped: " + why)
            if why and "GB" in why: a.room += 2; say(f"the next start needs {a.room:.1f} GB")
            code = j.p.poll(); j.kill()
        if not why:
            say(f"ended with code {code} after {(time.time() - t0) / 60:.0f} minutes")
            if code == 0:
                if a.done: Path(a.done).write_text("done")
                return 0
            short += 1
            if short > 2: say("three failures, giving up"); return 1
        sleep(60 if a.until else STEP)
    say("the night is over"); return 2


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("log"); p.add_argument("start"); p.add_argument("until"); p.add_argument("--after"); p.add_argument("--asked", action="store_true"); p.add_argument("--done"); p.add_argument("--room", type=float, help="GB free before a start"); p.add_argument("--env", action="append", default=[]); p.add_argument("command", nargs="+")
    a = p.parse_args(); a.room = a.room or ROOM + 2.5 * a.asked      # with 17 GB and the user's programs open, the first try on 29 December was down to 0.5 GB within a minute
    sys.exit(run(a, lambda s: (print(f"{D.datetime.now():%H:%M:%S} {s}", flush=True), open(a.log, "a", encoding="utf-8").write(f"{D.datetime.now():%H:%M:%S} {s}\n"))))
