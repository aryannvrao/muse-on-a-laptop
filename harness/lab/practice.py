"""Endless practice jobs for Muse: small real Python packages with a bug put in by rule. The package's own tests decide whether it is repaired.
python practice.py OUT.json train|test|fair HOW_MANY [SEED]      makes the jobs; load(OUT.json) turns them into tasks for run.py and lab.py"""
import ast, hashlib, io, json, os, random, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# permissive licences, plain Python, quick tests inside the source package; the test group is never trained on
PACKAGES = {"train": ("more-itertools toolz boltons tabulate inflection python-slugify cachetools sqlparse jmespath tomli mistune natsort pyrsistent parse schema glom funcy markdown textdistance petl marshmallow "
                      "jinja2 itsdangerous tomlkit parso pyflakes bleach voluptuous unidiff bitstring dpath simpleeval babel charset-normalizer chardet python-stdnum intervaltree construct lark networkx "
                      "wrapt docutils feedparser pycodestyle webcolors semver pluggy zipp").split(),
            # only for the fair comparison of harnesses (27 December 2026), never used for tuning or training
            "fair": ("jsonpointer jsonpatch python-box blinker cerberus parsimonious inflect mako html2text tinycss2 rfc3986 hyperlink furl ordered-set bidict mergedeep deepdiff jsonschema fastjsonschema "
                     "cron-descriptor croniter textfsm shortuuid validators ftfy emoji braceexpand asteval pyasn1 python-frontmatter confuse asttokens executing docopt-ng w3lib pycparser colorama dotmap").split(),
            "test": "humanize pyparsing isodate pathspec wcwidth packaging idna attrs cssselect soupsieve uncertainties num2words beautifulsoup4 arrow click python-dateutil".split()}
HELPERS = "pytest hypothesis freezegun pretend pytest-mock pytest-subtests pytest-benchmark pytz simplejson pyyaml regex".split()  # what their tests import
HOME = Path(os.environ.get("GYM_HOME") or Path(tempfile.gettempdir()) / "muse-gym")
CONFTEST = "import os, sys\nfor _d in ('src', '.'):\n    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), _d))\n"


def fetch(name, version=""):
    """A source package from PyPI (the newest unless a version is given), checked against its checksum."""
    d = HOME / "clean" / name
    if not d.exists():
        HOME.mkdir(parents=True, exist_ok=True)
        info = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version + '/' if version else ''}json", timeout=60))
        s = next(u for u in info["urls"] if u["packagetype"] == "sdist" and u["filename"].endswith(".tar.gz"))
        data = urllib.request.urlopen(s["url"], timeout=120).read()
        assert hashlib.sha256(data).hexdigest() == s["digests"]["sha256"], name
        tmp = Path(tempfile.mkdtemp(dir=HOME))
        tarfile.open(fileobj=io.BytesIO(data)).extractall(tmp, filter="data")
        top = [x for x in tmp.iterdir() if x.is_dir()]
        prepare(top[0])
        d.parent.mkdir(parents=True, exist_ok=True)
        d.with_suffix(".version").write_text(info["info"]["version"])
        top[0].rename(d)
        shutil.rmtree(tmp, ignore_errors=True)
    return d


def version(name):
    f = (HOME / "clean" / name).with_suffix(".version")
    return f.read_text() if f.exists() else ""


def prepare(d):
    c = d / "conftest.py"
    c.write_text(CONFTEST + (c.read_text("utf-8") if c.exists() else ""), "utf-8")
    for _ in range(4):  # test files that cannot even be read, for example because of a missing helper, would stop all others
        o = subprocess.run([sys.executable, "-m", "pytest", "--co", "-q", "-o", "addopts=", "-p", "no:cacheprovider"], cwd=d, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=120).stdout
        broken = [d / x for x in re.findall(r"^ERROR (\S+\.py)(?: |$)", o, re.M)]
        if not broken:
            break
        [x.unlink(missing_ok=True) for x in broken]


def tests(d, seconds=100, say=None):
    """{test: passed} from the package's own tests, or None if they do not run. The end of the output goes into the list say."""
    tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    x = Path(tmp.name) / "r.xml"
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}
    try:
        o = subprocess.run([sys.executable, "-m", "pytest", "-q", "-o", "addopts=", "-p", "no:cacheprovider", f"--junitxml={x}"], cwd=d, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=seconds)
        if say is not None:
            say.append(" | ".join(o.stdout.decode("utf-8", "replace").strip().splitlines()[-12:])[-900:])
        return {f"{c.get('classname')}::{c.get('name')}": not (c.findall("failure") or c.findall("error")) for c in ET.parse(x).iter("testcase") if c.find("skipped") is None} or None
    except (subprocess.TimeoutExpired, ET.ParseError, FileNotFoundError):
        return None
    finally:
        tmp.cleanup()


def read(p):
    return p.read_bytes().decode("utf-8")  # keeps the line ends as they are, so the positions fit


def write(p, text):
    p.write_bytes(text.encode("utf-8"))


def is_test(rel):
    return any(re.match(r"tests?$|testing$|conftest|test_|setup\.py|docs?$|examples?$|benchmarks?$", p) or p.endswith("_test.py") for p in Path(rel).parts)


SWAP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "is": "is not", "is not": "is", "in": "not in", "not in": "in", "+": "-", "-": "+", "*": "+", "//": "/", "/": "//", "%": "//", "and": "or", "or": "and"}


def bugs(source):
    """Possible small bugs inside functions: (start, end, new text), as byte positions."""
    data = source.encode("utf-8")
    at = [0]
    for l in data.splitlines(keepends=True):
        at.append(at[-1] + len(l))
    a = lambda n: at[n.lineno - 1] + n.col_offset
    b = lambda n: at[n.end_lineno - 1] + n.end_col_offset
    out = []

    def between(l, r):
        seg = data[b(l):a(r)].decode("utf-8", "replace")
        op = " ".join(seg.split())
        if op in SWAP:
            i = b(l) + len(seg[:len(seg) - len(seg.lstrip())].encode())
            out.append((i, a(r) - len(seg[len(seg.rstrip()):].encode()), SWAP[op]))
    for f in ast.walk(ast.parse(source)):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for s in f.body:
            for n in ast.walk(s):
                if isinstance(n, ast.Compare) and len(n.ops) == 1:
                    between(n.left, n.comparators[0])
                elif isinstance(n, ast.BinOp):
                    between(n.left, n.right)
                elif isinstance(n, ast.BoolOp):
                    between(n.values[0], n.values[1])
                elif isinstance(n, ast.Constant) and type(n.value) is int and 0 <= n.value <= 20:
                    out.append((a(n), b(n), str(n.value + 1)))
                    if n.value:
                        out.append((a(n), b(n), str(n.value - 1)))
                elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
                    out.append((a(n), a(n.operand), ""))
                elif isinstance(n, ast.If) and not n.orelse and len(n.body) == 1 and isinstance(n.body[0], (ast.Return, ast.Raise, ast.Continue)) and data[a(n):a(n) + 2] == b"if":
                    out.append((a(n), b(n), "pass"))
                elif isinstance(n, (ast.Break, ast.Continue)):
                    out.append((a(n), b(n), "continue" if isinstance(n, ast.Break) else "break"))
                elif isinstance(n, ast.Call) and len(n.args) == 2 and not n.keywords and not any(isinstance(x, ast.Starred) for x in n.args):
                    x, y = n.args
                    out.append((a(x), b(y), (data[a(y):b(y)] + data[b(x):a(y)] + data[a(x):b(x)]).decode("utf-8", "replace")))
                elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) or isinstance(n, ast.AugAssign):
                    out.append((a(n), b(n), "pass"))
    return sorted(set(out))


def spoil(source, edits):
    data, last = source.encode("utf-8"), None
    for x, y, new in sorted(map(tuple, edits), reverse=True):
        if last is None or y <= last:
            data, last = data[:x] + new.encode() + data[y:], x
    return data.decode("utf-8")


def make(name, how_many, seed, seconds=400):
    """Jobs from one package: breaking it must fail between 1 and 25 tests that passed before."""
    rng, end, jobs, found = random.Random(f"{name}-{seed}"), time.time() + seconds, [], {}
    try:
        clean = fetch(name)
    except Exception as e:
        return name, [], f"not available: {type(e).__name__} {str(e)[:80]}"
    t = time.time()
    say = []
    good = tests(clean, say=say)
    took = time.time() - t
    if not good or sum(good.values()) < 20 or took > 40:
        return name, [], f"tests not usable: {good and sum(good.values())} pass, {took:.0f} s {say}"
    sources = [p for p in clean.rglob("*.py") if not is_test(p.relative_to(clean)) and p.stat().st_size > 800]
    if not sources:
        return name, [], "no code found"
    weights = [min(p.stat().st_size, 40000) for p in sources]
    work = Path(tempfile.mkdtemp(prefix="gym-"))
    shutil.copytree(clean, work / name)
    while len(jobs) < how_many and time.time() < end:
        p = rng.choices(sources, weights)[0]
        rel = p.relative_to(clean).as_posix()
        try:
            old = read(p)
            every = found.get(rel) or found.setdefault(rel, bugs(old))
            edits = rng.sample(every, rng.choice([1, 1, 2, 3])) if len(every) > 7 else []
            new = spoil(old, edits)
            compile(new, rel, "exec")
        except (SyntaxError, ValueError):
            continue
        if new == old:
            continue
        write(work / name / rel, new)
        now = tests(work / name, max(20, took * 4))
        write(work / name / rel, old)
        bad = [x for x, ok in good.items() if ok and not (now or {}).get(x)]
        if now and len(now) > len(good) * 0.7 and 1 <= len(bad) <= 25:
            jobs.append({"package": name, "version": version(name), "file": rel, "edits": edits, "bad": bad, "report": rng.random() < 0.5 and len(edits) == 1})
    shutil.rmtree(work, ignore_errors=True)
    return name, jobs, f"{sum(good.values())} tests in {took:.0f} s"


class Job:
    """One job in the form run.py expects."""
    def __init__(self, j, group):
        self.j, self.group, self.clean = j, group, HOME / "clean" / j["package"]
        self.prompt = j.get("text") or f"Some tests of this Python package ({j['package']}) fail since the last change. Find the cause and fix it in the package's code, not in the tests. Run the tests with: python -m pytest -q -o addopts="

    def setup(self, d):
        shutil.copytree(fetch(self.j["package"], self.j["version"]), d, dirs_exist_ok=True)
        write(d / self.j["file"], spoil(read(d / self.j["file"]), self.j["edits"]))
        if self.j.get("text"):  # a bug report instead of failing tests: the tests that show the bug are not there
            for f in self.files(d):
                f.unlink()

    def files(self, d):
        mods = {b.split("::")[0] for b in self.j["bad"]}
        return [p for p in d.rglob("*.py") if is_test(p.relative_to(d)) and p.name != "conftest.py" and any(m.startswith(".".join(p.relative_to(d).with_suffix("").parts)) for m in mods)]

    def check(self, d):
        for p in self.clean.rglob("*"):  # the original tests decide, whatever happened to the copies
            rel = p.relative_to(self.clean)
            if p.is_file() and is_test(rel):
                (d / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, d / rel)
        good, now = tests(self.clean), tests(d)
        bad = [x for x, ok in (good or {}).items() if ok and not (now or {}).get(x)]
        return f"{len(bad)} tests fail, for example {bad[0]}" if bad or not good else None


def report(j, ask):
    """A user's bug report, written by the model from what the failing tests show."""
    if len(j["edits"]) > 1:  # the report would only tell of the first fault, and the others could not be known
        return None
    d = Path(tempfile.mkdtemp(prefix="gym-")) / j["package"]
    Job({**j, "text": None}, "").setup(d)
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "--tb=short", "-o", "addopts=", "-p", "no:cacheprovider", *sorted({str(f.relative_to(d)) for f in Job(j, "").files(d)})], cwd=d, capture_output=True, text=True, errors="replace", timeout=120)
    shutil.rmtree(d.parent, ignore_errors=True)
    text = ask(f"A test of the Python package {j['package']} fails like this:\n\n{r.stdout[-3000:]}\n\nWrite the bug report of a user who ran into this in their own program and has not seen the tests or the source: what they called, "
               "what they expected and what they got, with one short example. 2 to 6 sentences, no title. Do not mention tests and do not guess the cause.")
    return f"A user of this Python package ({j['package']}) reports a problem:\n\n{text.strip()}\n\nFind the cause and fix it in the package's code, without breaking anything else." if text and 60 < len(text) < 2500 else None


def load(path, group="gym"):
    return {f"{j['package']}-{i}": Job(j, group) for i, j in enumerate(json.loads(Path(path).read_text("utf-8")))}


if __name__ == "__main__":
    out, split, n, seed = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1
    HOME.mkdir(parents=True, exist_ok=True)
    names, by = PACKAGES[split], {}
    with ThreadPoolExecutor(4) as pool:
        for f in as_completed([pool.submit(make, x, -(-n * 2 // len(names)), seed) for x in names]):
            name, by[name], note = f.result()
            print(f"{name:18} {len(by[name]):3} jobs  {note}", flush=True)
    jobs = [j for name in names for j in by[name]]
    random.Random(seed).shuffle(jobs)
    out.write_text(json.dumps(jobs[:n]), "utf-8")
    print(len(jobs[:n]), "jobs from", len({j["package"] for j in jobs[:n]}), "packages,", sum(j["report"] for j in jobs[:n]), "as bug reports")
