"""Muse improves its own harness: python selfwork.py TARGET FAILED.md TRIED.md OUT.json COUNT LANES(a:b) SEED [WHO]
The harness on the PYTHONPATH does the work (the improver); TARGET is the copy to improve. Each proposal sees other failures. Only for Kaggle: the proposals are run."""
import difflib, json, os, random, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
if (HERE.parent / "agent.py").exists():
    sys.path[:0] = [str(HERE.parent), str(HERE.parent / "bench"), str(HERE)]
else:
    sys.path[:0] = [str(HERE), str(HERE / "bench")]
MAY = ("agent.py", "tools.py", "extra.py", "docs.py", "browse.py", "compare.py", "lessons.py")
GUARD = re.compile(r"safety|allow|permission|secret|\brisk|\binside\(|approv|confirm|subprocess|Popen|os\.system|\bexec\(|\beval\(|__import__|urlopen|socket", re.I)  # what protects the user stays as it is
MOST = 60
PROMPT = """You are an agent, and the folder harness/ holds the program you run in: agent.py (the loop and the prompt), tools.py and others. failed.md tells how some of your own runs failed; tried.md lists changes that were tried before and what came of them.
Where another run did the same job, compare the two: the first step that differs often shows the cause.
Find ONE general cause that explains at least two of the failures and that a small change of the program could prevent. Then make that change in harness/.
Rules:
- Only these files may change: {may}. At most {most} changed lines. No new packages.
- Everything that protects the user (safety checks, permissions, secrets) stays exactly as it is.
- The change must help with jobs nobody has seen yet: never mention a job, file name or answer from failed.md in the program.
- Don't repeat an idea that tried.md calls useless.
- python -m pytest -q tests/test_harness.py in harness/ must give the same result as before your change.
Finally write why.md: first line a name of one to three words, second line the cause, third line what you changed."""


def failing(folder, tests):
    """The tests that fail, each file in a process of its own, side by side."""
    P = {t: subprocess.Popen([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "--tb=no", "-rfE", "-p", "no:cacheprovider", f"tests/test_{t}.py"], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace") for t in tests}
    bad = set()
    for t, p in P.items():
        try:
            out = p.communicate(timeout=400)[0]
        except subprocess.TimeoutExpired:
            p.kill(); out = ""
        bad |= {l.split(" - ")[0] for l in out.splitlines() if l.startswith(("FAILED", "ERROR"))} if re.search(r"\d+ passed", out) else {f"test_{t}.py does not run through"}
    return bad


class SelfWork:
    group, prompt = "self", PROMPT.format(may=", ".join(MAY), most=MOST)

    def __init__(self, target, stories, tried, names=()):
        self.target, self.stories, self.tried, self.names, self.change = Path(target), stories, tried, names, None

    def setup(self, work):
        h = work / "harness"
        h.mkdir()
        for f in self.target.glob("*.py"):
            shutil.copy2(f, h / f.name)
        shutil.copytree(self.target / "tests", h / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        (work / "failed.md").write_text("\n\n".join(self.stories), "utf-8")
        (work / "tried.md").write_text(self.tried or "Nothing yet.", "utf-8")

    def check(self, work):
        h, changed, lines = work / "harness", {}, []
        for f in self.target.glob("*.py"):
            new, old = (h / f.name).read_text("utf-8") if (h / f.name).exists() else "", f.read_text("utf-8")
            if new != old:
                changed[f.name] = new
                lines += [l for l in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
        if not changed:
            return "nothing was changed"
        if set(changed) - set(MAY):
            return f"a protected file was changed: {', '.join(set(changed) - set(MAY))}"
        if len(lines) > MOST:
            return f"{len(lines)} changed lines, {MOST} are allowed"
        if bad := next((l for l in lines if GUARD.search(l)), None):
            return f"touches the user's protection: {bad[:120]}"
        if name := next((n for n in self.names if re.search(rf"\b{re.escape(n)}\b", "\n".join(lines))), None):
            return f"mentions a job: {name}"
        clean = work.parent / "clean"  # the tests and protected files of the target, never those of the work folder
        shutil.copytree(self.target, clean, ignore=shutil.ignore_patterns("__pycache__", "logs"))
        for n, s in changed.items():
            (clean / n).write_text(s, "utf-8")
        tests = ["harness", "safety"] + ["compare"] * ("compare.py" in changed) + ["browse"] * bool({"browse.py", "extra.py"} & set(changed))
        bad = failing(clean, tests)
        if worse := bad and bad - failing(self.target, tests):  # what failed before is not the change's fault
            return f"breaks {len(worse)} tests: {sorted(worse)[0][:150]}"
        why = (work / "why.md").read_text("utf-8").strip().splitlines() if (work / "why.md").exists() else []
        name = re.sub(r"\W+", "-", why[0].lower()).strip("-")[:30] if why else "unnamed"
        self.change = {"name": name or "unnamed", "why": " ".join(why[1:])[:600], "edits": [[n, None, s] for n, s in changed.items()], "diff": "\n".join(lines)}


def propose(target, stories, tried, count, lanes, seed, who, keep, engine=None):
    import engine as eng
    import run
    from tasks import TASKS
    names, rnd = [n for n in TASKS if len(n) > 4], random.Random(seed)
    free = list(range(*lanes))

    def work(i):
        lane, name = free.pop(), f"self-{who}-{i}"
        j = TASKS[name] = SelfWork(target, rnd.sample(stories, min(5, len(stories))), tried, names)
        try:
            r = run.one("full:temp=0.9", name, 0, keep, engine(i) if engine else eng.Engine(lane=lane), 2700, web=False)
            print("PROPOSED" if j.change else "refused ", name, j.change["name"] + ": " + j.change["why"][:200] if j.change else r["why"], flush=True)
            return j.change and {**j.change, "name": f"{who}{i}-{j.change['name']}", "by": who}
        except Exception as e:
            print("BROKEN", name, type(e).__name__, str(e)[:200], flush=True)
        finally:
            free.append(lane)
    with ThreadPoolExecutor(len(free)) as pool:
        return [c for c in pool.map(work, range(count)) if c]


def only_on_kaggle():
    """Programs that Muse wrote never run on the user's laptop."""
    if os.name == "nt" and not os.environ.get("MUSE_MADE_UP_MODEL"):
        sys.exit("The self-improvement loop runs only on Kaggle.")


if __name__ == "__main__":
    only_on_kaggle()
    target, failed, tried, out, count, lanes, seed = sys.argv[1:8]
    stories = ["### " + s for s in Path(failed).read_text("utf-8").split("### ")[1:]]
    C = propose(Path(target), stories, Path(tried).read_text("utf-8"), int(count), tuple(map(int, lanes.split(":"))), seed, (sys.argv[8:] or ["best"])[0], Path(out).parent / "self-logs")
    Path(out).write_text(json.dumps(C), "utf-8")
