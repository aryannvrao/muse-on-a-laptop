"""One run on a rented Colab machine without a browser: asks for a card, looks at which card really came, uploads, runs, downloads, ALWAYS gives the machine back.
python colab_run.py JOB.json      job: notebook, cards (in order of wish), memory (least MiB the card must have), units (most this run may use), keep (units that must stay on the account), minutes, up {here: there}, down {there: here}, log, every + hours (ask again for a card)
The notebook runs on the machine by itself; here we only read along. So a lost connection or a sleeping laptop does not end it (28 December: one lost connection killed a run of 35 minutes).
Uses Google's own command line (google-colab-cli). The user signs in once by hand; this file never sees or reads the sign-in. Ends with 0 = done, 2 = no card free or no answer about the units, 3 = not enough units, 1 = failed."""
import json, os, re, subprocess, sys, threading, time
from pathlib import Path
PRICE = {"A100": 13.1, "G4": 12.35, "L4": 2.73, "T4": 1.8, "H100": 25., "V6E1": 4.5, "V5E1": 3.2}      # units an hour, highest seen (December 2026); V6E1 = TPU with 32 GB (a user measured 4.08 in July), V5E1 = 16 GB
TOOL = os.environ.get("COLAB_TOOL") or str(Path.home() / ".muse-tools/colab/Scripts/colab.exe")
ASKS, GAP, DAY = Path(__file__).with_name("asks.json"), 55, 8      # when we asked for a card; least minutes between two asks; most asks in 24 hours. 29 December: paying users were blocked from Colab after quick automatic repeats (colabtools 6455, 6482, 6552), and we had asked 123 times in a night
CARD = """import subprocess, sys
try: t = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.strip()
except FileNotFoundError: t = subprocess.run([sys.executable, "-c", "import jax; d = jax.devices()[0]; print(d.platform, d.device_kind + ',', (d.memory_stats() or {}).get('bytes_limit', 0) >> 20)"], capture_output=True, text=True).stdout.strip()
print("CARD", t)
"""      # a TPU is looked at by a program of its own, so that it is free again for the job
LATE = 120      # after a request that was cut off: so many seconds later we look whether the machine came after all, and give it back
PAUSE = 30      # seconds between two looks at a running job
RUN = """import json, sys
from IPython.core.interactiveshell import InteractiveShell
try: from google.colab import runtime; runtime.unassign = lambda: print("(the laptop fetches the results first and then gives the machine back)", flush=True)
except ImportError: pass
sh = InteractiveShell.instance(); sh.run_line_magic("colors", "nocolor")
for c in json.load(open("/content/job.ipynb"))["cells"]:
    if c["cell_type"] == "code" and not sh.run_cell("".join(c["source"])).success: sys.exit(1)
"""
FUSE = """import os, time
t0, f = time.time(), "/content/job.seen"; open(f, "w").close()
while time.time() - t0 < %d and not (os.path.exists("/content/job.code") and time.time() - os.path.getmtime(f) > 1800): time.sleep(20)
from google.colab import runtime; runtime.unassign()
"""      # the laptop is gone for good: the machine ends itself
START = """import os, subprocess, sys
if not os.path.exists("/content/job.log"):      # asked twice after a lost answer: still one run
    open("/content/job.log", "w").close(); open("/content/job_run.py", "w").write(%r); open("/content/job_fuse.py", "w").write(%r)
    go = lambda *a: subprocess.Popen(a, cwd="/content", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); go(sys.executable, "/content/job_fuse.py")
    go("bash", "-c", "nice -n 5 " + sys.executable + " -u /content/job_run.py > /content/job.log 2>&1; echo $? > /content/job.code")
print("STARTED")
"""
LOOK = """import json, os; os.path.exists("/content/job.seen") and os.utime("/content/job.seen")
end = open("/content/job.code").read().strip() if os.path.exists("/content/job.code") else ""
with open("/content/job.log", "rb") as h: h.seek(%d); b = h.read(60000)
if not end: b = b[:b.rfind(b"\\n") + 1]
print("LOOK " + json.dumps([len(b), end, b.decode("utf-8", "replace")]))
"""
say = lambda *a: print(time.strftime("%H:%M:%S"), *a, flush=True)


def call(*a, wait=180, log=None):
    """One command of the tool -> (code, text). stdin is closed: if it wanted a sign-in, it fails instead of waiting."""
    env = dict(os.environ, PYTHONUTF8="1", COLUMNS="200", NO_COLOR="1", COLAB_CLI_ASSIGN_RETRIES="0", COLAB_CLI_REQUEST_TIMEOUT=str(max(120, wait - 60))); tool = TOOL.split("|")
    try:
        if log is None: r = subprocess.run([*tool, *map(str, a)], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=wait, env=env); return r.returncode, r.stdout + r.stderr
        with open(log, "a", encoding="utf-8") as h: return subprocess.run([*tool, *map(str, a)], stdin=subprocess.DEVNULL, stdout=h, stderr=subprocess.STDOUT, timeout=wait, env=env).returncode, ""
    except subprocess.TimeoutExpired: return 124, "no answer in time"


def units(text):
    """The balance out of the tool's text, or None. Unknown counts as not enough."""
    m = re.search(r"(?:balance|remaining|left|available)\D{0,40}?(\d[\d,]*(?:\.\d+)?)", text, re.I) or re.search(r"(\d[\d,]*(?:\.\d+)?)\s*(?:compute )?units?\s*(?:left|remaining|available)", text, re.I); return float(m[1].replace(",", "")) if m else None


def may_ask():
    """The brake: Google may block accounts that ask too often. True only if the last ask is long enough ago and there were few in 24 hours; then this ask is written down.
    MUSE_WORD=1: the user has just said "try now" (set by hand for one start, never in a queue). It lifts the number of the day for ONE ask, and only if there was none for six hours."""
    now = time.time(); L = [t for t in (json.loads(ASKS.read_text("utf-8")) if ASKS.exists() else []) if now - t < 86400]; wait = max(GAP * 60 - (now - max(L, default=0)), 0 if len(L) < DAY else 86400 - (now - sorted(L)[-DAY]))
    if wait > 0 and os.environ.pop("MUSE_WORD", "") == "1" and now - max(L, default=0) > 6 * 3600: say("one extra ask on the user's word"); wait = 0
    if wait > 0: say(f"not asked: {len(L)} asks in the last 24 hours, the next one is allowed in {wait / 60:.0f} minutes"); return False
    ASKS.write_text(json.dumps(L + [now]), "utf-8"); return True


def running():
    """{address: line} of every machine on the account, also one that Google assigned although our request had already failed here."""
    return {m[1]: m[0] for m in re.finditer(r"^\[[^\]]*\] (\S+) \|.*$", call("sessions")[1], re.M)}


def give_back(name):
    for k in range(16):
        code, text = call("stop", "-s", name); _, there = call("sessions")
        if code == 0 and name not in there: say("machine given back"); return True
        if "No active sessions" in there: say("no machine is running"); return True
        time.sleep(min(60, 5 * k))
    say(f"!! THE MACHINE '{name}' MAY STILL BE RUNNING. Please end it on colab.research.google.com -> Runtime -> Manage sessions"); return False


def gone(name):
    code, there = call("sessions"); return code == 0 and name not in there


def tell(name, file, text, sign, late, tries=6):
    """Lets the machine run a small piece of Python -> what it prints after the sign, or None."""
    for k in range(tries):
        file.write_text(text, "utf-8"); m = re.search(rf"^{sign}(.*)$", call("exec", "-s", name, "-f", file, "--timeout", 20, wait=45)[1], re.M)
        if m: return m[1]
        if k + 1 < tries and late.wait(min(PAUSE, 10 * k)): return None


def fetch(name, there, here, late, tries=6):
    for k in range(tries):
        code, text = call("download", "-s", name, there, here, wait=1800)
        if code == 0 or late.wait(min(PAUSE, 10 * k)): break
    say("downloaded" if code == 0 else "download FAILED:", there, "" if code == 0 else text.strip()[-160:]); return code == 0


def hand_in(name, bench, sent):
    """Workbench: files that appear in the folder `bench` here go to /content/bench there; the notebook runs every .py of them, one after another, with everything still loaded. So a mistake costs minutes and not the rented machine."""
    for p in sorted(Path(bench).glob("*")):
        if p.is_file() and p.name not in sent and time.time() - p.stat().st_mtime > 2:
            code, text = call("upload", "-s", name, p, "/content/bench/" + p.name, wait=900); say("handed in" if code == 0 else "not handed in yet:", p.name, "" if code == 0 else text.strip()[-120:])
            if code: return      # keeps the order: the next look tries this file again
            sent.add(p.name)


def follow(name, file, log, late, down={}, bench=None, pause=None):
    """Reads along until the job on the machine has ended -> its exit code. Nobody else may use the machine meanwhile: two readers at once throw each other out.
    A line "FETCH /path/file" of the job brings that file home at once as early-NAME: what is home survives a machine that disappears later."""
    n, lost, sent, pause = 0, 0, set(), pause or PAUSE
    while not late.is_set():
        if bench: hand_in(name, bench, sent)
        r = tell(name, file, LOOK % n, "LOOK ", late, 1)
        if r is None:
            lost += 1
            if lost == 1: say("no answer; the run goes on by itself, I keep asking")
            if lost >= 3 and gone(name): say("the machine is gone"); return 1
        else:
            size, end, part = json.loads(r); n += size; lost and say("connected again"); lost = 0
            with open(log, "a", encoding="utf-8") as h: h.write(part)
            for there in dict.fromkeys(re.findall(r"^FETCH (\S+)$", part, re.M)): p = Path(down.get(there) or there.rsplit("/", 1)[-1]); fetch(name, there, p.with_name("early-" + p.name), late, 2)
            if size: continue
            if end: return int(end)
        late.wait(pause)
    return 1


def main(job):
    j = dict(cards=["G4", "A100"], memory=75000, keep=40, roomy=True, up={}, down={}, log="colab.log") | job; cost = lambda c: PRICE[c] * j["minutes"] / 60
    code, text = call("usage"); have = units(text) if code == 0 else None
    if have is None: say("the balance cannot be read (signed in?), so nothing is started now:", text.strip()[-200:]); return 2
    cards = [c for c in j["cards"] if cost(c) <= j["units"] and have - cost(c) >= j["keep"]]; say(f"{have:.1f} units; possible within the limits: {cards or 'none'}")
    if not cards: return 3
    probe = Path(j["log"]).with_suffix(".probe.py"); probe.write_text(CARD, "utf-8"); name = None
    for c in cards:
        if not may_ask(): break
        kind = "--tpu" if c[0] == "V" else "--gpu"; before = running(); name = time.strftime("muse%m%d%H%M") + c.lower(); code, text = call("new", "-s", name, kind, c, *["--high-mem"] * (j["roomy"] and c[0] != "V"), wait=900 if c[0] == "V" else 300)      # a TPU machine takes minutes to start; on 31 December the tool gave up after its own 120 seconds
        if code and "rejected" in text: code, text = call("new", "-s", name, kind, c, wait=300)      # G4 with more memory was refused outright on 28 December
        if code: say(c, "not given:", *re.findall(r"HTTP \d+", text)[:1], text.strip().replace("\n", " ")[-160:]); LATE and "timed out" in text and time.sleep(LATE); [give_back(a) for a in running() if a not in before]; name = None; continue
        code, text = call("exec", "-s", name, "-f", probe, "--timeout", 120); m = re.search(r"CARD (.+), (\d+)", text)
        if m and int(m[2]) >= j["memory"]: say(f"card: {m[1]}, {m[2]} MiB"); break
        say(f"asked for {c}, got", m[0][5:] if m else "no readable card", "-> back"); give_back(name); name = None
    if not name: say("no big card free"); return 2
    t0, late = time.time(), threading.Event(); clock = threading.Timer(j["minutes"] * 60, lambda: (late.set(), say("time limit"), give_back(name))); clock.daemon = True; clock.start(); fine = False
    try:
        for here, there in j["up"].items():
            code, text = call("upload", "-s", name, here, there, wait=900)
            if code: code, text = call("upload", "-s", name, here, there, wait=900)
            if code: say("upload failed:", here, text.strip()[-160:]); return 1
        code, text = call("upload", "-s", name, j["notebook"], "/content/job.ipynb", wait=300)
        if code or tell(name, probe, START % (RUN, FUSE % (j["minutes"] * 60 + 600)), "STARTED", late) is None: say("the run could not be started:", text.strip()[-160:]); return 1
        say(f"{len(j['up'])} files uploaded, the run has started"); code = follow(name, probe, j["log"], late, j["down"], j.get("bench"), j.get("pause")); fine = code == 0; say("the run ended with code", code)
        for there, here in j["down"].items():
            if late.is_set(): break
            fine &= fetch(name, there, here, late)
    finally:
        clock.cancel(); back = clock.join(1500) is None if late.is_set() else give_back(name);      # at the time limit the clock gives it back; without waiting, this program could end first
        say(f"{(time.time() - t0) / 60:.0f} minutes used"); call("usage", log=j["log"])
    return 0 if fine and back and not late.is_set() else 1


def patient(job, sleep=time.sleep, clock=time.time):
    """No card free: asks again every job["every"] minutes for job["hours"] hours. One job, one run: after a run, good or bad, it never starts another."""
    end, step = clock() + 3600 * job.get("hours", 0), 60 * job.get("every", 40)
    while (code := main(job)) == 2 and clock() + step < end: sleep(step)
    return code


if __name__ == "__main__": sys.exit(patient(json.loads(Path(sys.argv[1]).read_text("utf-8"))))
