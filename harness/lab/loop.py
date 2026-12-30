"""One turn of the self-improvement loop: python loop.py dry|live TAPES OUT CHANGES.json [TIMES] [LANES] [HOURS]
CHANGES.json: [{"name", "why", "edits": [[file, old text, new text], ...]}]. Every change gets its own copy of the harness.
dry   without a graphics card: which recordings repeat exactly, where does each change fork, and the stories of the failed runs.
live  old and new harness go on from the same forks at the same time, half of the lanes each; then gate.py judges."""
import json, os, shutil, subprocess, sys, tarfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE if (HERE / "agent.py").exists() else HERE.parent  # on Kaggle all files lie in one folder
LAB = lambda root: root / HERE.relative_to(ROOT)
sys.path[:0] = [str(ROOT)] if (ROOT / "agent.py").exists() else []  # before lab, whose job.py is only for Linux
sys.path.append(str(HERE))


def copy_with(change, folder):
    d = folder / change["name"]
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "engine", "engine-*", "logs", "*.ipynb"))
    for file, old, new in change["edits"]:
        if old is None:  # the whole file, from selfwork.py
            (d / file).write_text(new, "utf-8"); continue
        s = (d / file).read_text("utf-8")
        if s.count(old) != 1:
            raise ValueError(f"{change['name']}: the text to change occurs {s.count(old)} times in {file}: {old[:80]}")
        (d / file).write_text(s.replace(old, new), "utf-8")
    subprocess.run([sys.executable, "-m", "compileall", "-q", str(d)], check=True)
    return d


def start(root, out, tapes, *a):
    out.unlink(missing_ok=True)
    env = {**os.environ, "PYTHONPATH": str(root), "PYTHONHASHSEED": "0", "PYTHONIOENCODING": "utf-8"}
    return subprocess.Popen([sys.executable, "-u", str(LAB(root) / "replay.py"), str(out), str(tapes), *map(str, a)], cwd=root, env=env)


def rows(f): return [json.loads(x) for x in f.read_text("utf-8").splitlines()] if f.exists() else []


def tapes_in(folder, to):
    """The recordings as they are, or unpacked from logs.tgz, next to the jobs they belong to."""
    folder = Path(folder)
    if not list(folder.rglob("tape.jsonl")):
        for f in folder.rglob("logs.tgz"):
            with tarfile.open(f) as z:
                z.extractall(to, filter="data")
        for f in folder.rglob("gym*.json"):
            shutil.copy2(f, to / f.name)
        folder = to
    return folder


def story(tape):
    """A failed run in few lines: what was asked, what Muse did, how it ended."""
    import tape as T
    t = T.load(tape)
    r, last = t["end"]["result"], t["asks"][-1]
    M = last["messages"] + ([last["reply"]["message"]] if "reply" in last else [])
    out = [f"### {r['task']} | {r['steps']} steps, {r['written']} words | {r['how']} | {r['why']}", "task: " + " ".join(M[1]["content"].split())[-500:]]
    for m in M[2:]:
        for c in m.get("tool_calls") or []:
            out.append(f"  -> {c['function']['name']} {c['function']['arguments'][:260]}")
        if m["role"] != "assistant":
            out.append(f"     {m['role']}: {' '.join(str(m['content']).split())[:200]}")
        elif m.get("content"):
            out.append("  says: " + " ".join(m["content"].split())[:300])
    return "\n".join(out[:2] + (out[2:] if len(out) < 40 else out[2:14] + [f"  ... {len(out) - 38} lines ..."] + out[-24:]))


def main():
    kind, out = sys.argv[1], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    tapes, changes = tapes_in(sys.argv[2], out), json.loads(Path(sys.argv[4]).read_text("utf-8"))
    times, lanes, hours = (sys.argv[5:] + ["2", "10", "4"][len(sys.argv[5:]):])[:3]
    copies = {c["name"]: copy_with(c, out / "copies") for c in changes}
    bad = 0
    if kind == "dry":
        bad += start(ROOT, out / "control.jsonl", tapes, "dry").wait() != 0
        control = rows(out / "control.jsonl")
        for r in control:
            if r["fork"] is not None or r["ok"] != r["was"]:
                print("   does not repeat:", r["run"], f"question {r['fork']} of {r['asks']}: {r['fork_why']}" if r["fork"] is not None else f"result {r['ok']} instead of {r['was']}")
        for name, d in copies.items():
            print("==", name, flush=True)
            bad += start(d, out / f"dry-{name}.jsonl", tapes, "dry").wait() != 0
            R = rows(out / f"dry-{name}.jsonl")
            F = {r["run"]: r["fork"] for r in R if r["fork"] is not None}
            (out / f"forks-{name}.json").write_text(json.dumps(F))
            print(f"   meets {len(F)} of {len(R)} runs, {len({r['task'] for r in R if r['run'] in F})} jobs | words already known {sum(r['saved_words'] for r in R if r['run'] in F)} of {sum(r['was_written'] for r in R if r['run'] in F)}", flush=True)
        files = {f.parent.relative_to(tapes).as_posix(): f for f in Path(tapes).rglob("tape.jsonl") if "copies" not in f.parts and "control-logs" not in f.parts}
        failed = [r["run"] for r in control if not r["was"]]
        won = {}
        for r in control:  # the shortest run that did the same job: what did it do differently?
            if r["was"] and r["was_written"] < won.get(r["task"], (1e9,))[0]:
                won[r["task"]] = (r["was_written"], r["run"])
        jobs = {r["run"]: r["task"] for r in control}
        told = [story(files[n]) + ("\n\nANOTHER RUN DID THE SAME JOB:\n" + story(files[won[jobs[n]][1]]).replace("### ", "") if jobs[n] in won else "") for n in failed]
        (out / "failed.md").write_text("\n\n".join(told), "utf-8")
        print(f"{len(failed)} failed runs told in failed.md")
    else:
        import gate
        half, n = int(lanes) // 2, int(lanes)
        for name, d in copies.items():
            f = out / f"forks-{name}.json"
            two = [start(ROOT, out / f"old-{name}.jsonl", tapes, "live", f, times, f"0:{half}", hours), start(d, out / f"new-{name}.jsonl", tapes, "live", f, times, f"{half}:{n}", hours)]
            bad += sum(p.wait() != 0 for p in two)
            print("==", name, flush=True)
            v = gate.judge(rows(out / "control.jsonl"), rows(out / f"dry-{name}.jsonl"), rows(out / f"old-{name}.jsonl"), rows(out / f"new-{name}.jsonl"))
            (out / f"verdict-{name}.json").write_text(json.dumps(v))
    print("NOT COMPLETE" if bad else "ALL DONE")


if __name__ == "__main__":
    main()
