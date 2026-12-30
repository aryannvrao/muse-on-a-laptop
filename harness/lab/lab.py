"""Many harness runs side by side on one engine: python lab.py OUT.jsonl MODE[,MODE] GROUP|TASK|FILE.json*COUNT[,...] REPEATS LANES HOURS
FILE.json holds practice jobs made by practice.py. The mode mini is the unchanged mini-swe-agent with the same model."""
import collections, glob, json, os, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue

sys.path.insert(0, str(Path(__file__).parent / "bench"))
import engine as eng
import fair
import mini
import pairs
import practice
from run import one
from tasks import TASKS

out, modes, which = Path(sys.argv[1]), sys.argv[2].split(","), sys.argv[3].split(",")
repeats, lanes, end = int(sys.argv[4]), int(sys.argv[5]), time.time() + float(sys.argv[6]) * 3600
packages = {}
for x in [x for x in which if ".json" in x]:
    name, _, count = x.partition("*")
    file = (glob.glob(f"/kaggle/input/**/{name}", recursive=True) or [name])[0]
    found = json.loads(Path(file).read_text("utf-8"))[:int(count or 10**6)]
    if any(j["report"] for j in found):  # Muse writes these bug reports itself, from what the failing tests show
        def ask(text, e):
            r = e.chat([{"role": "user", "content": text}], effort="low", max_tokens=1500)
            return (r["message"].get("content") or "").strip() if r["finish"] == "stop" else ""

        def prepare(job):
            j, lane = job
            try:
                if not j.get("text"):  # a second model gets the same reports as the first
                    j["text"] = practice.report(j, lambda q: ask(q, eng.Engine(lane=lane))) if j["report"] else None
            except Exception as e:
                print("no report:", j["package"], type(e).__name__, str(e)[:150], flush=True)
        with ThreadPoolExecutor(lanes) as pool:
            for name in {j["package"]: j["version"] for j in found}.items():
                practice.fetch(*name)
            list(pool.map(prepare, [(j, i % lanes) for i, j in enumerate(found)]))
        (out.parent / Path(file).name).write_text(json.dumps(found), "utf-8")
        print(sum(bool(j.get("text")) for j in found), "bug reports, for example:\n", next((j["text"] for j in found if j.get("text")), "")[:900], flush=True)
    for i, j in enumerate(found):
        TASKS[f"{j['package']}-{i}"] = practice.Job(j, x)
        packages[f"{j['package']}-{i}"] = "bug reports" if j.get("text") else "failing tests"
jobs = [(m, n) for _ in range(repeats) for n, t in TASKS.items() if n in which or t.group in which for m in modes]
free, lock, done = Queue(), threading.Lock(), []
[free.put(i) for i in range(lanes)]


def go(job):
    if time.time() > end:
        return
    lane = free.get()
    try:
        # the repair jobs come from real packages, so the answer could be looked up: only the look-ups get the web tool
        r = mini.one(*job, out.parent / "logs", lane, 2700) if job[0] == "mini" else one(*job, 0, out.parent / "logs", eng.Engine(lane=lane), 2700, TASKS[job[1]].group == "lookup")
        with lock, open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(r) + "\n")
            done.append(r)
        laptop = r["written"] / 14 + r["read"] / 105
        print(f"{len(done)}/{len(jobs)} {'PASS' if r['ok'] else 'fail'} {r['mode']:18} {r['task']:13} {r['steps']:3} steps {r['written']:6} written {r['read']:6} read, about {laptop / 60:4.1f} min on the laptop  {r['why'] or ''}"[:230], flush=True)
    except Exception:
        print("BROKEN", job, traceback.format_exc()[-600:], flush=True)
    finally:
        free.put(lane)


with ThreadPoolExecutor(lanes) as pool:
    list(pool.map(go, jobs))
for m in modes:
    d = [r for r in done if r["mode"] == m]
    if d:
        each = lambda k: sum(r[k] for r in d) / len(d)
        print(f"== {m:20} {sum(r['ok'] for r in d):3} of {len(d):3} passed | {each('steps'):.1f} steps, {each('written'):.0f} written, {each('read'):.0f} read, {(each('written') / 14 + each('read') / 105) / 60:.1f} laptop minutes each")
by = collections.defaultdict(lambda: [0, 0])
for r in done:
    k = packages.get(r["task"], r["task"]), r["mode"]
    by[k][0] += r["ok"]; by[k][1] += 1
for (t, m), (a, b) in sorted(by.items()):
    print(f"   {t:14} {m:20} {a} of {b}")
if len(modes) == 2:
    pairs.report(done, *modes)
