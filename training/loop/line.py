"""One waiting line for all rented machines: every few minutes each job in turn asks for the cards it can use; the first job comes first. Never two machines at once, and no job runs twice.
python line.py LINE.json      line: jobs [{"dir": folder of the job, "job": its file, "name": name of the test, "unless": [tests that make it needless once they have run], "once": [it asks only after one of these has run], "after": hours to wait before it asks}], every (minutes), hours
The jobs are those of colab_run.py. "unless" and "once" count a run that ended well or took more than an hour, not one that broke at the start.
A job without a free card is asked again; a job that ran, well or badly, leaves the line and gets a mark DONE-name in its folder, so that a new start does not repeat it. If a machine is still running after a job, the line stops: a person must look."""
import json, os, sys, time
from pathlib import Path
import colab_run as C


def stand(line, main=C.main, sleep=time.sleep, clock=time.time, running=C.running):
    t0, codes, out = clock(), {}, set(); done = lambda j: (Path(j["dir"]) / f"DONE-{j['name']}").exists()
    def counts(j):
        f = Path(j["dir"]) / f"DONE-{j['name']}"
        if not f.exists(): return False
        code, took = (f.read_text().split() + ["0"])[:2]; return code == "0" or float(took) > 60
    if running(): C.say("a machine is already running, the line does not start"); return {"?": 1}
    while True:
        names = {j["name"] for j in line["jobs"] if counts(j)}; J = [j for j in line["jobs"] if not done(j) and j["name"] not in out and not names & set(j.get("unless", []))]; ran = False
        if not J: C.say("the line is empty"); break
        for j in J:
            if clock() - t0 < 3600 * j.get("after", 0) or j.get("once") and not names & set(j["once"]): continue
            here = os.getcwd(); os.chdir(j["dir"]); t = clock()
            try: C.say(f"--- {j['name']}"); code = main(json.loads(Path(j["job"]).read_text("utf-8")))
            finally: os.chdir(here)
            if code == 2: continue
            codes[j["name"]] = code; C.say(f"=== {j['name']} ended with code {code}")
            if code == 3: out.add(j["name"]); continue      # not enough units
            (Path(j["dir"]) / f"DONE-{j['name']}").write_text(f"{code} {(clock() - t) / 60:.0f}"); ran = True
            if running(): C.say("!! a machine is still running after the job, the line stops"); return codes | {"?": 1}
            break      # after a run the first job asks first again
        if ran: continue
        if clock() - t0 + 60 * line["every"] > 3600 * line["hours"]: C.say("the time is over, not run:", [j["name"] for j in J]); break
        sleep(60 * line["every"])
    return codes


if __name__ == "__main__": sys.exit(max(stand(json.loads(Path(sys.argv[1]).read_text("utf-8"))).values(), default=2))
