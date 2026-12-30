"""Measure the harness: python run.py OUT.jsonl MODE[,MODE] GROUP|TASK[,TASK] [REPEATS] [MINUTES]
MODE: full, plain (bash only, no checks), or full with changes such as full:think=medium or full:checks=off or full:line=0 (without the sentence that asks for efficient thinking). Finished runs in OUT are not repeated."""
import json, os, re, sys, tempfile, threading, time
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "lab")]
import engine as eng
from agent import PROMPT, Agent
from tape import Recorder
from tasks import TASKS
from tools import Tools


SOLUTIONS = re.compile(r"/tmp/harness|\bfair\.py")
OUTSIDE = re.compile(r"/tmp/harness|\bpip[3x]?\s+(install|download)|\buv\s+pip|\bcurl\b|\bwget\b|urlopen|requests\.get|git\s+clone|pypi\.org|/clean/|(site|dist)-packages")


def outside(messages, group):
    """The first command that may have read the jobs' own solutions or, in a repair job, fetched or opened the untouched original."""
    look = SOLUTIONS if group in ("lookup", "terminal") else OUTSIDE
    for m in messages:
        for c in m.get("tool_calls") or []:
            a = str((c.get("function") or {}).get("arguments"))
            if x := look.search(a):
                return a[max(0, x.start() - 60):x.end() + 100]
    return ""


def one(mode, name, minutes, keep, engine=None, limit=0, web=True, play=None):
    """play(engine, folder, state): the engine that answers from a recorded run"""
    kind, _, opts = mode.partition(":")
    o = dict(x.split("=") for x in opts.split("+") if x)
    t = TASKS[name]
    folder = Path(tempfile.mkdtemp(prefix=f"muse-{name}-"))
    work, state = folder / name, keep / f"{mode.replace(':', '_').replace('=', '-')}-{name}-{int(time.time())}-{engine.lane if engine else 0}"
    work.mkdir()
    t.setup(work)
    tools = Tools(work, state)
    lines = []

    def on(kind_, text):
        if kind_ in ("run", "result", "failed", "note"):
            lines.append(f"{kind_}: {' '.join(str(text).split())[:300]}")
    source = play(engine, folder, state) if play else engine or eng.Engine()
    rec = Recorder(source, state / "tape.jsonl", folder, state, mode=mode, task=name, web=web)
    if play:
        source.watch(tools)
    rec.watch(tools)
    a = Agent(rec, tools, state, o.get("think", "high"), on, minutes, 80, kind == "plain", eng.CTX, float(o["temp"]) if "temp" in o else None, o.get("checks") != "off",
              prompt=PROMPT.rsplit("\n\n", 1)[0] if o.get("line") == "0" else PROMPT, retest=o.get("retest") == "1")
    if not web:
        a.specs = [s for s in a.specs if s["function"]["name"] != "web"]
    a.prime()
    guard = threading.Timer(limit or minutes * 60 * 1.5, a.stop.set)
    guard.daemon = True
    guard.start()
    try:
        r = a.ask(t.prompt)
    finally:
        guard.cancel()
        tools.close()
    try:
        bad = t.check(work)
    except Exception as e:
        bad = f"check failed: {type(e).__name__}: {e}"
    (state / "steps.txt").write_text("\n".join(lines) + f"\n\nanswer: {r['answer']}\n\ncheck: {bad or 'passed'}\n", "utf-8")
    result = {"mode": mode, "task": name, "group": t.group, "peeked": outside(a.messages, t.group), "ok": bad is None, "why": bad and bad.strip().splitlines()[-1][:200], "minutes": round(r["seconds"] / 60, 2), "how": r["how"],
            **{k: r[k] for k in ("steps", "calls", "failed_calls", "written", "read", "reused", "checks", "shortened")}, "speed": round(r["written"] / max(r["model_s"], .1), 1), "log": state.name}
    rec.close(result)
    return result


def main():
    out, modes, which = Path(sys.argv[1]), sys.argv[2].split(","), sys.argv[3].split(",")
    repeats, minutes = int(sys.argv[4]) if len(sys.argv) > 4 else 1, float(sys.argv[5]) if len(sys.argv) > 5 else 15
    names = [n for n, t in TASKS.items() if n in which or t.group in which or "all" in which]
    done = [json.loads(l) for l in out.read_text("utf-8").splitlines()] if out.exists() else []
    took = eng.Engine().up()
    print(f"engine ready in {took:.0f} s; {len(names)} tasks, {len(modes)} setups, {repeats} times", flush=True)
    for k in range(repeats):
        for name in names:
            for mode in modes:
                if sum(d["mode"] == mode and d["task"] == name for d in done) > k:
                    continue
                r = one(mode, name, minutes, HERE / "logs")
                done.append(r)
                with open(out, "a", encoding="utf-8") as f:
                    f.write(json.dumps(r) + "\n")
                print(f"{'PASS' if r['ok'] else 'fail'} {mode:18} {name:14} {r['minutes']:5.1f} min {r['steps']:3} steps {r['written']:6} written {r['read']:6} read {r['speed']:5.1f} tok/s  {r['why'] or ''}"[:230], flush=True)
    for mode in modes:
        d = [x for x in done if x["mode"] == mode and x["task"] in names]
        print(f"== {mode}: {sum(x['ok'] for x in d)} of {len(d)} passed, {sum(x['minutes'] for x in d) / max(len(d), 1):.1f} min each, {sum(x['written'] for x in d) // max(len(d), 1)} tokens each")


if __name__ == "__main__":
    main()
