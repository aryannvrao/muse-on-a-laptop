"""Old against new: runs a changed Python function and its older version on the same inputs and shows where they differ.
The inputs come from calls in the file and its tests, type hints and defaults, varied by vary.py. Each version runs in its own process: job.py ends it and limits its memory,
this file limits time and output, and a watcher inside keeps Python code from writing files, starting programs and using the network. That prevents accidents; it is not a sandbox."""
import ast, copy, json, os, pickle, random, re, shutil, sys, tempfile, time
from pathlib import Path

from job import Job, program
from safety import SECRET
from vary import vary

INPUTS = 300    # 120 found 17 of 20 planted slips, 300 found 19, 600 also 19
MEMORY = 512 << 20
START, EACH, TOTAL = 15, 2, 20      # seconds: to load the file, for one call, for all calls of one version
ASK = 'Call compare again with example calls, e.g. calls="{}(...)".'

CHILD = r'''
import __future__, ast, copy, enum, hashlib, io, itertools, json, os, pickle, re, sys, time, types
with open(sys.argv[1], "rb") as f:
    job = pickle.load(f)
out = os.fdopen(os.dup(1), "w", encoding="utf-8")
os.dup2(os.open(os.devnull, os.O_WRONLY), 1); os.dup2(1, 2)
FILE, secret, touched, opaque, above, big, room, calling = "<compared>", re.compile(job["secret"], re.I), set(), set(), set(), set(), [float("inf")], False
OWN = tuple({os.path.normcase(p) for p in (sys.prefix, sys.base_prefix, *sys.path) if p})
KINDS = {"socket.": "the network", "urllib.": "the network", "http.": "the network", "ftplib.": "the network", "smtplib.": "the network", "webbrowser.": "the network", "subprocess.": "other programs", "os.system": "other programs",
         "os.startfile": "other programs", "os.exec": "other programs", "os.spawn": "other programs", "os.kill": "other programs", "_winapi.CreateProcess": "other programs", "winreg.CreateKey": "Windows settings", "winreg.SetValue": "Windows settings",
         "winreg.Delete": "Windows settings", "os.remove": "files", "os.rename": "files", "os.mkdir": "files", "os.rmdir": "files", "os.link": "files", "os.symlink": "files", "os.truncate": "files", "os.chmod": "files", "os.utime": "files",
         "shutil.": "files", "sqlite3.connect": "files", "tempfile.": "files", "builtins.input": "the keyboard"}

def watch(event, args):
    what = next((w for k, w in KINDS.items() if event.startswith(k)), None)
    if event == "open" and not isinstance(args[0], int):
        name, mode, flags = os.path.normcase(os.fsdecode(args[0])), args[1], args[2] or 0
        writes = any(c in mode for c in "wax+") if isinstance(mode, str) else flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        if name != os.devnull and (writes or secret.search(name) or calling and not name.startswith(OWN) and not importing()):
            what = "files"
    elif event in ("os.listdir", "os.scandir") and calling and not importing():
        what = "files"
    elif event.startswith("ctypes.") and (calling or not packaged()):
        what = "other programs"
    elif event == "import" and args[0] in ("_tkinter", "pygame"):
        what = "a window"
    if what:
        touched.add(what)
        raise PermissionError(f"{what} can't be used while comparing")

def importing():
    return sys._getframe(2).f_code.co_filename.startswith("<frozen ")

def packaged():
    """Is it an installed package that loads itself, and not the file or one of its neighbours?"""
    f = sys._getframe(2)
    while f:
        name = f.f_code.co_filename
        if name.startswith("<frozen importlib"):
            return True
        if not name.startswith("<frozen ") and not os.path.normcase(name).startswith(OWN):
            return False
        f = f.f_back
    return False

class Box(io.StringIO):
    def __init__(self):
        super().__init__()
        self.n, self.sum = 0, hashlib.sha1()
    def write(self, s):
        self.sum.update(s.encode("utf-8", "replace"))
        if self.n < 2000:
            super().write(s[:2000])
        self.n += len(s)
        return len(s)
    def end(self):
        return self.getvalue() if self.n <= 2000 else f"{self.getvalue()[:300]}... <{self.n} characters, {self.sum.hexdigest()[:8]}>"

def text(v, depth=0):
    """Python-like text that is the same exactly when the values are the same. The last digits of floats are left out."""
    t = type(v)
    room[0] -= 1
    if room[0] < 0:
        raise OverflowError("too big")
    if t is int and v.bit_length() > 3000:
        return f"<int of {v.bit_length()} bits, {hashlib.sha1(hex(v).encode()).hexdigest()[:8]}>"
    if t is float:
        return repr(float(f"{v:.12g}") + 0.0)
    if v is None or t in (bool, int, str, bytes):
        return repr(v)
    if depth > 30 or id(v) in above:  # too deep, or it contains itself
        return "..."
    above.add(id(v))
    try:
        return parts(v, t, depth)
    finally:
        above.discard(id(v))

def parts(v, t, depth):
    inner = lambda xs: ", ".join(text(x, depth + 1) for x in xs)
    if t is list:
        return f"[{inner(v)}]"
    if t is tuple:
        return f"({inner(v)}{',' if len(v) == 1 else ''})"
    name = t.__name__
    if isinstance(v, (set, frozenset)):
        s = "{" + ", ".join(sorted(text(x, depth + 1) for x in v)) + "}"
        return s if t is set and v else f"{name}({s if v else ''})"
    if isinstance(v, dict):
        s = "{" + ", ".join(f"{text(k, depth + 1)}: {text(x, depth + 1)}" for k, x in v.items()) + "}"
        return s if t is dict else f"{name}({s})"
    if isinstance(v, (list, tuple)):
        return f"{name}({inner(v)})"
    if hasattr(v, "__next__"):
        return f"{name} of [{inner(itertools.islice(v, 1000))}]"
    own = lambda: f"{name}({', '.join(f'{k}={text(x, depth + 1)}' for k, x in vars(v).items())})"
    if t.__module__ == job["module"] and hasattr(v, "__dict__") and not isinstance(v, (type, enum.Enum)):
        return own()  # before to_dict and repr: they could hide a field
    for way in ("tolist", "to_dict"):  # numpy and pandas shorten their own text
        if not isinstance(v, type) and callable(getattr(v, way, None)):
            return f"{name}({text(getattr(v, way)(), depth + 1)})"
    r = repr(v)
    if not callable(v) and not isinstance(v, enum.Enum) and hasattr(v, "__dict__") and " at 0x" in r:
        return own()
    if " at 0x" in r:
        opaque.add(name)
        return f"<{name}>"
    return r

def tables():
    """Text of the module's own lists, dicts and sets, up to 3000 values together."""
    got, room[0] = {}, 3000
    for k, v in list(space.items()):
        if isinstance(v, (list, dict, set)) and k not in big and not k.startswith("__"):
            try:
                got[k] = text(v)
            except Exception:
                big.add(k)
                if room[0] < 0:
                    break
    room[0] = float("inf")
    return got

def before(v):
    """Text of a copy, because text() uses up iterators. None: can't be copied."""
    try:
        return text(copy.deepcopy(v))
    except Exception:
        return None

def cut(s):
    return s if len(s) <= 6000 else f"{s[:4000]}... <{len(s)} characters, {hashlib.sha1(s.encode('utf-8', 'replace')).hexdigest()[:8]}>"

def meant(e):
    """Was the error raised on purpose by the program itself?"""
    tb = e.__traceback__
    while tb and tb.tb_next:
        tb = tb.tb_next
    return isinstance(e, SystemExit) or bool(tb) and tb.tb_frame.f_code.co_filename == FILE and tb.tb_lineno in raises

def say(*row):
    print(json.dumps(row), file=out, flush=True)

sys.path[:0] = job["folders"]
module = sys.modules[job["module"]] = types.ModuleType(job["module"])
space = module.__dict__
space.update(__file__=job["file"], __package__=job["package"])
tree, flags, trouble = ast.parse(job["code"]), 0, []
raises = {l for n in ast.walk(tree) if isinstance(n, (ast.Raise, ast.Assert)) for l in range(n.lineno, n.end_lineno + 1)}
mine = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))} | {"print", "input", "exit", "quit"}
sys.addaudithook(watch)
sys.stdout = sys.stderr = Box()
for s in tree.body:
    if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and isinstance(s.value.func, ast.Name) and s.value.func.id in mine:
        continue  # main() at the end of a script
    if isinstance(s, ast.ImportFrom) and s.module == "__future__":
        for a in s.names:
            flags |= getattr(__future__, a.name).compiler_flag
    try:
        exec(compile(ast.Module([s], []), FILE, "exec", flags, True), space)
    except BaseException as e:
        trouble.append(f"{type(e).__name__}: {e}"[:200])
early, kept, n = sorted(touched), {}, -1
while len(big) > n:  # until the ones that are too big are known
    n, kept = len(big), tables()
owner, _, last = job["name"].rpartition(".")
try:
    f = getattr(space[owner], last) if owner else space[last]
except (KeyError, AttributeError):
    say("missing", trouble, early, [])
    sys.exit()
say("ready", trouble, early, sorted(kept))
for data in job["calls"]:
    first, args, kw = pickle.loads(data)
    touched.clear(); opaque.clear()
    me, box, t, was = None, Box(), time.perf_counter(), None
    sys.stdout = sys.stderr = box
    calling = True
    try:
        if first is not None:
            me = space[owner](*first[0], **first[1])
            f = (lambda: getattr(me, last)) if type(vars(space[owner]).get(last)).__name__ in ("property", "cached_property") else getattr(me, last)
        was = before([args, kw, me])
        state, value = "value", text(f(*args, **kw))
    except BaseException as e:
        state, value = "raise" if meant(e) else "crash", f"{type(e).__name__}: {e}"[:300]
    calling = False
    try:
        after = text([args, kw, me])
    except Exception as e:
        after = type(e).__name__
    row = state, cut(value), cut(after), box.end(), sorted(touched), sorted(opaque), round(time.perf_counter() - t, 3)
    now = tables()
    say(*row, {k: cut(s) for k, s in now.items() if kept.get(k, s) != s}, was != after)
    kept.update(now)
'''


# ---- which functions there are and what they take ----
def functions(code):
    """Name (Class.method for methods) -> its place in the syntax tree."""
    found = {}
    for n in ast.parse(code).body:
        for name, x in [(n.name, n)] if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) else [(f"{n.name}.{m.name}", m) for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))] if isinstance(n, ast.ClassDef) else []:
            found[name] = x
    return found


def flat(tree):
    """The code without places and comments. ast.dump gives up on very long expressions."""
    mark = lambda v: "" if isinstance(v, ast.AST) else [mark(x) for x in v] if isinstance(v, list) else repr(v)
    return [(type(n), [mark(v) for _, v in ast.iter_fields(n)]) for n in ast.walk(tree)]


def changed(old, new):
    """Functions that both texts have, with different code."""
    try:
        a, b = functions(old), functions(new)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return []
    return [n for n in a if n in b and flat(a[n]) != flat(b[n])]


def acts(code):
    """Is there code outside of functions that does more than define things?"""
    tree = ast.parse(code)
    skipped = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))} | {"print", "input", "exit", "quit"}  # as in CHILD
    for s in tree.body:
        if isinstance(s, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign, ast.AugAssign)) or isinstance(s, ast.If) and "__name__" in ast.unparse(s.test):
            continue
        if any(isinstance(n, ast.Call) for n in ast.walk(s)) and not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and getattr(s.value.func, "id", None) in skipped):
            return True
    return False


class Slot:
    """One parameter. `part` is 0 for the class that has to be created first and 1 for the function itself."""
    def __init__(self, part, name, how, hint, default):
        self.part, self.name, self.how, self.hint, self.default, self.key = part, name, how, hint, default, f"{part}{name}"


def slots(node, part=1, method=False):
    a = node.args
    names = a.posonlyargs + a.args
    defaults = [None] * (len(names) - len(a.defaults)) + a.defaults
    out = [Slot(part, x.arg, "only" if x in a.posonlyargs else "both", x.annotation, d) for x, d in zip(names, defaults)][1 if method else 0:]
    return out + [Slot(part, x.arg, "name", x.annotation, d) for x, d in zip(a.kwonlyargs, a.kw_defaults)]


def takes(code, name):
    """(all slots, is an object needed first?)"""
    owner = name.rpartition(".")[0]
    here = functions(code)
    marks = [ast.unparse(d) for d in here[name].decorator_list]
    needs = bool(owner) and "staticmethod" not in marks
    if not owner or not needs or "classmethod" in marks:
        return slots(here[name], method=needs), False
    if f"{owner}.__init__" in here:
        return slots(here[f"{owner}.__init__"], 0, True) + slots(here[name], method=True), True
    c = next(n for n in ast.parse(code).body if isinstance(n, ast.ClassDef) and n.name == owner)
    data = any("dataclass" in ast.unparse(d) for d in c.decorator_list)
    return [Slot(0, n.target.id, "both", n.annotation, n.value) for n in c.body if data and isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)] + slots(here[name], method=True), True


# ---- inputs ----
class Put(ast.NodeTransformer):
    def __init__(self, known):
        self.known = known

    def visit_Name(self, n):
        return self.known.get(n.id, n)


def value(node, known):
    return ast.literal_eval(Put(known).visit(copy.deepcopy(node)))


def assigned(body):
    return {n.targets[0].id: n.value for n in body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}


def rows(f):
    """Names and values of each row of pytest.mark.parametrize."""
    for d in f.decorator_list:
        if isinstance(d, ast.Call) and ast.unparse(d.func).endswith("parametrize") and len(d.args) > 1 and isinstance(d.args[1], (ast.List, ast.Tuple)):
            try:
                names = ast.literal_eval(d.args[0])
            except ValueError:
                continue
            names = [x.strip() for x in names.split(",")] if isinstance(names, str) else list(names)
            for r in d.args[1].elts:
                yield dict(zip(names, [r] if len(names) == 1 else getattr(r, "elts", [])))


def calls_in(code, name, S, needs):
    """Calls of the function with plain values, each as {slot: value}."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError):
        return []
    examples = [ast.parse(l) for l in re.findall(r"^\s*>>> (.+)$", code, re.M) if parses(l)]
    top = assigned(tree.body)
    scopes = [(tree, top)] + [(x, {}) for x in examples]
    for f in ast.walk(tree):
        if isinstance(f, ast.FunctionDef):
            own = {**top, **assigned(ast.walk(f))}
            scopes += [(f, {**own, **r}) for r in list(rows(f)) or [{}]]
    owner, _, last = name.rpartition(".")
    out = []
    for scope, known in scopes:
        for n in ast.walk(scope):
            if not isinstance(n, ast.Call) or (n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", None)) != last:
                continue
            made = None
            if needs:
                made = n.func.value if isinstance(n.func, ast.Attribute) else None
                made = known.get(made.id) if isinstance(made, ast.Name) else made
                if not isinstance(made, ast.Call) or ast.unparse(made.func).split(".")[-1] != owner:
                    continue
            try:
                kw = {**(fill(made, 0, S, known) if made else {}), **fill(n, 1, S, known)}
            except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
                continue
            if kw not in out and all(s.key in kw or s.default is not None for s in S):
                out.append(kw)
    return out[:40]


def parses(l):
    try:
        return bool(ast.parse(l))
    except (SyntaxError, ValueError):
        return False


def fill(call, part, S, known):
    mine = [s for s in S if s.part == part]
    places = [s for s in mine if s.how != "name"]
    if len(call.args) > len(places) or any(isinstance(a, ast.Starred) for a in call.args):
        raise ValueError
    kw = {s.key: value(a, known) for s, a in zip(places, call.args)}
    for k in call.keywords:
        if k.arg not in {s.name for s in mine if s.how != "only"}:
            raise ValueError
        kw[f"{part}{k.arg}"] = value(k.value, known)
    return kw


PLAIN = {"int": [3, 0, 1, 7, 10, 2, 25, -1], "float": [2.5, 0.0, 1.0, 10.0, 0.1, 99.99, 3.0, -1.5], "bool": [False, True] * 4, "str": ["abc", "", "a", "Hello World", "a b", "abcabc", "12", "x-y_z"], "bytes": [b"abc", b"", b"a", b"\x00\xff"] * 2, "None": [None] * 8}
SIZES = [3, 0, 1, 5, 2, 8, 4, 3]
KINDS = {**dict.fromkeys(("list", "List", "Sequence", "MutableSequence", "Iterable", "Collection"), list), "set": set, "Set": set, "frozenset": frozenset, "FrozenSet": frozenset, "tuple": tuple, "Tuple": tuple, "dict": dict, "Dict": dict, "Mapping": dict, "MutableMapping": dict}


def samples(hint, r):
    """Eight values that fit a type hint, or None."""
    if isinstance(hint, ast.Constant) and isinstance(hint.value, str) and parses(hint.value):
        hint = ast.parse(hint.value, mode="eval").body
    if hint is None:
        return None
    parts, word = [], ast.unparse(hint).split(".")[-1]
    if isinstance(hint, ast.Subscript):
        parts, word = hint.slice.elts if isinstance(hint.slice, ast.Tuple) else [hint.slice], ast.unparse(hint.value).split(".")[-1]
    if isinstance(hint, ast.BinOp):
        parts, word = [hint.left, hint.right], "Union"
    if word in PLAIN:
        return PLAIN[word]
    if word == "Literal":
        return [ast.literal_eval(parts[i % len(parts)]) for i in range(8)]
    if word in ("Union", "Optional"):
        L = [x for x in [samples(p, r) for p in parts] + [PLAIN["None"]] * (word == "Optional") if x]
        return [L[i % len(L)][i] for i in range(8)] if any(x is not PLAIN["None"] for x in L) else None
    kind = KINDS.get(word)
    if not kind or kind is dict and len(parts) != 2:
        return None
    if kind is tuple and parts and not (len(parts) == 2 and ast.unparse(parts[1]) == "..."):
        L = [samples(p, r) for p in parts]
        return None if None in L else [tuple(r.choice(x) for x in L) for _ in range(8)]
    L = [samples(p, r) for p in parts[:2 if kind is dict else 1]] or [PLAIN["int"]]
    if None in L:
        return None
    try:
        return [kind(tuple(r.choice(x) for x in L) if kind is dict else r.choice(L[0]) for _ in range(n)) for n in SIZES]
    except TypeError:
        return None


def shape(V):
    """How to turn values into plain lists for vary.py and back."""
    V = [v for v in V if v is not None]
    kinds = {type(v) for v in V}
    kind = kinds.pop() if len(kinds) == 1 else None
    if kind in (list, tuple, set, frozenset):
        return kind, shape([x for v in V for x in v])
    if kind is dict:
        keys = list(V[0])
        if keys and all(isinstance(k, str) for k in keys) and all(list(v) == keys for v in V) and (len(V) > 1 or len({type(x) for x in V[0].values()}) > 1):
            return "record", keys, [shape([v[k] for v in V]) for k in keys]
        return dict, shape([k for v in V for k in v]), shape([x for v in V for x in v.values()])
    return "leaf", {type(v) for v in V}


def fold(v, s):
    if v is None:
        return None
    if s[0] == "record":
        return [fold(v[k], x) for k, x in zip(s[1], s[2])]
    if s[0] is dict:
        return [[fold(k, s[1]), fold(x, s[2])] for k, x in v.items()]
    if s[0] != "leaf":
        return [fold(x, s[1]) for x in (sorted(v, key=repr) if s[0] in (set, frozenset) else v)]
    return v.decode("latin-1") if isinstance(v, bytes) else v


def unfold(v, s):
    if v is None:
        return None
    if s[0] == "record":
        if len(v) != len(s[1]):
            raise ValueError
        return {k: unfold(x, y) for k, x, y in zip(s[1], v, s[2])}
    if s[0] is dict:
        return {unfold(k, s[1]): unfold(x, s[2]) for k, x in v}
    if s[0] != "leaf":
        return s[0](unfold(x, s[1]) for x in v)
    if s[1] == {bytes}:
        return v.encode("latin-1")
    if type(v) not in s[1]:
        raise ValueError
    return copy.deepcopy(v)


def inputs(old, new, name, places, given=""):
    """(calls as {slot: value}, slots, is an object needed first?, where the calls came from, what is missing). places = [(file name, text)]."""
    S, needs = takes(old, name)
    r = random.Random(1)
    said = given
    if given and parses(given) and not any(isinstance(n, ast.Call) for n in ast.walk(ast.parse(given))):  # a list of texts
        said = "\n".join(n.value for n in ast.walk(ast.parse(given)) if isinstance(n, ast.Constant) and isinstance(n.value, str))
    found, source = calls_in(said, name, S, needs) if said else [], "the given calls"
    if not found:
        at = {}
        for f, code in places:
            for kw in calls_in(code, name, S, needs):
                if kw not in found:
                    found.append(kw)
                    at[f] = 1
        source = f"{len(found)} call{'s' * (len(found) != 1)} in {', '.join(list(at)[:3])}"
    known = {}
    for s in S:
        known[s.key] = samples(s.hint, r)
        if not known[s.key] and s.default is not None:
            try:
                known[s.key] = samples(ast.Name(type(ast.literal_eval(s.default)).__name__), r)
            except ValueError:
                pass
    must = [s for s in S if s.default is None]
    seeds, unusable = list(found), "" if not given or source == "the given calls" else "the given calls could not be used; "
    if len(found) < 3 and must and all(known[s.key] for s in must) or not must and not found:
        seeds += [{s.key: known[s.key][i] for s in must} for i in range(8 if must else 1)]
        source = "type hints" if must and not found else f"{source} and type hints" if must else "its defaults"
    if not seeds:
        return [], S, needs, "", [s.name for s in must if not known[s.key]]
    more = {s.key: known[s.key] for s in S if s.default is not None and known[s.key] and not any(s.key in kw for kw in found)}
    if more:
        seeds += [{**seeds[i % len(seeds)], **{k: L[i] for k, L in more.items()}} for i in range(8)]
    here = functions(old)[name], functions(new)[name]
    for n in (n for f in here for n in ast.walk(f) if isinstance(n, ast.Compare)):  # if mode == "fast"
        for s in S:
            if s.part and any(isinstance(x, ast.Name) and x.id == s.name for x in [n.left, *n.comparators]):
                for c in (c for x in [n.left, *n.comparators] for c in ast.walk(x) if isinstance(c, ast.Constant) and c.value is not None):
                    if all(type(c.value) is type(kw[s.key]) for kw in seeds if kw.get(s.key) is not None) and len(seeds) < 60:
                        seeds.append({**seeds[0], s.key: c.value})
    seeds = [kw for i, kw in enumerate(seeds) if kw not in seeds[:i]]
    out = seeds + varied(seeds, "\n".join(ast.unparse(f) for f in here))
    some, optional = seeds[:4] + out[len(seeds)::25], [{s.key} for s in S if s.default is not None]
    for keys in optional + [set().union(*optional)]:  # a changed default shows only where the argument is left out
        for kw in some:
            less = {k: v for k, v in kw.items() if k not in keys}
            if less not in out:
                out.append(less)
    return out, S, needs, unusable + source, []


def varied(seeds, program):
    forms = {k: shape([kw[k] for kw in seeds if k in kw]) for k in {k for kw in seeds for k in kw}}
    groups = {}
    for kw in seeds:
        groups.setdefault(tuple(sorted(kw)), []).append(kw)
    out = []
    for keys, G in groups.items():
        want = INPUTS // len(groups)
        try:
            tries = vary([{k: fold(kw[k], forms[k]) for k in keys} for kw in G], 2 * want, 1, program) if keys else []
        except Exception:  # odd mixtures of values: then only the calls themselves
            tries = []
        good = []
        for t in tries:
            try:
                kw = {k: unfold(t[k], forms[k]) for k in keys}
            except (ValueError, TypeError):
                continue
            if kw not in good:
                good.append(kw)
        out += good[:want]
    return out


def arguments(kw, part, S):
    """The same as (positional values, named values); after a gap by name."""
    args, named, gap = [], {}, False
    for s in S:
        if s.part == part:
            if s.key not in kw:
                gap = True
            elif s.how == "name" or gap:
                named[s.name] = kw[s.key]
            else:
                args.append(kw[s.key])
    return args, named


def written(kw, name, S, needs):
    def one(part):
        args, named = arguments(kw, part, S)
        return "(" + ", ".join([repr(a) for a in args] + [f"{k}={v!r}" for k, v in named.items()]) + ")"
    owner, _, last = name.rpartition(".")
    return f"{owner}{one(0)}.{last}{one(1)}" if needs else name + one(1)


# ---- running ----
LATE, BLOCKED, NONE = f"loading it took more than {START} seconds", "can't be used while comparing", ["", [], [], []]


def run(code, name, file, folders, module, calls, stop, seed=0):
    """(what happened for each call, or a text that says why nothing ran; what happened while loading). A call: [state, value, arguments afterwards, printed text, what it wanted to use,
    types that can't be compared, seconds, changed lists and dicts of the module, were the arguments changed?]. Loading: [state, errors, what it wanted to use, lists and dicts of the module]."""
    out, left, slow, end, load = [["not run"]] * len(calls), list(range(len(calls))), 0, time.time() + TOTAL, None
    here = Path(tempfile.mkdtemp(prefix="muse-compare-"))
    try:
        empty = here / "empty"
        empty.mkdir()
        env = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "PATH", "APPDATA")}
        env.update(TEMP=str(empty), TMP=str(empty), USERPROFILE=str(empty), PYTHONHASHSEED=str(seed), OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
        while left and slow < 3 and time.time() < end and not stop.is_set():
            (here / "job").write_bytes(pickle.dumps({"code": code, "name": name, "file": str(file), "folders": folders, "module": module, "package": module.rpartition(".")[0], "secret": SECRET.pattern, "calls": [calls[i] for i in left]}))
            got, ready, data, last = 0, None, b"", time.time()
            with open(here / "out", "wb") as f:
                j = Job([program("python") or sys.executable, "-B", "-X", "utf8", "-c", CHILD, str(here / "job")], f, empty, env, memory=MEMORY)
            try:
                with open(here / "out", "rb") as f:
                    while True:
                        over = j.p.poll() is not None
                        data += f.read()
                        *lines, data = data.split(b"\n")
                        for l in lines:
                            row, last = json.loads(l), time.time()
                            if ready is None:
                                ready = row
                            else:
                                out[left[got]] = row
                                got += 1
                        if over or got == len(left) or stop.is_set() or time.time() > end or time.time() - last > (START if ready is None else EACH):
                            break
                        time.sleep(0.02)
            finally:
                j.kill()
            if ready is None:
                if load or stop.is_set():  # a new start for the rest: the time is over
                    break
                return "it ended while loading" if over else LATE, NONE
            load = load or ready
            if ready[0] == "missing":
                return "; ".join(ready[1][:2]) or "the function is not there after loading", load
            if got == len(left) or stop.is_set() or time.time() > end:
                break
            out[left[got]] = ["died"] if over else ["slow"]
            left, slow = left[got + 1:], slow + 1
        return out, load or NONE
    finally:
        shutil.rmtree(here, ignore_errors=True)


def home(file, root):
    """(module name, folders to import from), so that the file finds its neighbours as usual."""
    file, parts = Path(file), [Path(file).stem]
    top = file.parent
    while (top / "__init__.py").exists() and top != top.parent:
        parts.insert(0, top.name)
        top = top.parent
    return ".".join(parts), list(dict.fromkeys([str(top), str(root)]))


# ---- the answer ----
SIGNS = [(r"\b(now|today|utcnow|time|monotonic|perf_counter|localtime|random|randint|randrange|choice|shuffle|sample|uuid\d|urandom|getpid)\(", "It uses the clock or random numbers; another day or draw can differ."),
         (r"\b(exists|is_file|is_dir|isfile|isdir|getsize|getmtime|stat)\(", "It looks for files; it ran in an empty folder."), (r"\b(environ|getenv)\b", "It reads environment variables; they were empty."), (r"\bglobal\b", "It changes global values; every input ran after the others.")]


def result(r):
    return r[1] if r[0] == "value" else r[1].split(":")[0]  # of errors only the kind counts, not the text


def what(a, b):
    """How two rows differ: a word, or None."""
    if b[0] in ("slow", "died"):
        return "end"
    if (a[0] == "value") != (b[0] == "value") or result(a) != result(b):
        return "result"
    return "arguments" if a[2] != b[2] else "printed" if a[3] != b[3] else None


def side(r, kind):
    return {"arguments": lambda: r[2], "printed": lambda: repr(r[3]), "module": lambda: ", ".join(f"{k} = {v}" for k, v in r[7].items()) or "not changed"}.get(kind, lambda: "")()


def shown(r, kind, other=""):
    if r[0] in ("slow", "died"):
        return f"no answer within {EACH} seconds" if r[0] == "slow" else "the process ended without an answer (memory, or the program was ended)"
    s = side(r, kind) or (r[1] if r[0] == "value" else f"error {r[1]}")
    same = len(os.path.commonprefix([s, other])) if other else 0
    start = same - 60 if same > 120 else 0
    return ("..." if start else "") + s[start:start + 200] + ("..." if len(s) > start + 200 else "")


def pair(call, a, b, kind):
    note = {"arguments": "same result, but its arguments (or its object) are different afterwards", "printed": "same result, but it prints something else",
            "module": "same result, but lists or dicts of the module are different afterwards"}.get(kind)
    other = lambda r: "" if r[0] in ("slow", "died") else side(r, kind) or r[1]
    return f"  {call if len(call) <= 400 else call[:300] + ' ... ' + call[-80:]}\n  old: {shown(a, kind, other(b))}\n  new: {shown(b, kind, other(a))}" + (f"\n  ({note})" if note else "")


def compare(old, new, name, file, root, places, stop, given="", others=()):
    """The text for Muse."""
    if any(isinstance(functions(x)[name], ast.AsyncFunctionDef) for x in (old, new)):
        return "Not compared: async functions can't be run alone here. Write a short test instead."
    kws, S, needs, source, missing = inputs(old, new, name, places, given)
    if not kws:
        return f"Not compared: no usable inputs. There is no call of {name} with plain values" + (f", and no type hint that helps for {', '.join(missing)}" if missing else "") + "." + " The given calls could not be used: write plain values." * bool(given) + " " + ASK.format(name)
    if not needs and name.rpartition(".")[0]:
        source += ", without an object"
    calls = [pickle.dumps((arguments(kw, 0, S) if needs else None, *arguments(kw, 1, S))) for kw in kws]
    texts = [written(kw, name, S, needs) for kw in kws]
    module, folders = home(file, root)
    go = lambda code, only=None, seed=0: run(code, name, file, folders, module, calls if only is None else [calls[only]], stop, seed)
    stopped = "Not compared: stopped by the user."
    A, la = go(old)
    if stop.is_set():
        return stopped
    if la[1] and all(r[0] in ("crash", "not run") for r in A):
        A = la[1][0]
    if isinstance(A, str):
        return f"Not compared: the old version can't be run alone ({A})."
    B, lb = go(new)
    if stop.is_set():
        return stopped
    plain = lambda x: re.sub(r"muse-compare-\w+|line \d+|0x[0-9A-Fa-f]+", "", x)
    has = lambda load, x: plain(x) in map(plain, load[1])
    fails = B if isinstance(B, str) else next((x for x in lb[1] if not has(la, x) and not x.endswith(BLOCKED)), None)
    if fails == LATE:
        return f"Not compared: for the new version, {LATE}; the old one was faster."
    if fails and set(lb[2]) - set(la[2]):
        return f"Not compared: while loading, the new version uses {' and '.join(lb[2])}, which is blocked here, and then fails ({fails}). Write a short test instead."
    if fails:
        return f"The new version can't be run ({fails}), the old one can. Correct that first."
    A2, _ = go(old, seed=1)
    if stop.is_set():
        return stopped
    if isinstance(A2, str):
        return f"Not compared: the old version can't be run alone ({A2})."
    # the module's own lists and dicts that both versions have and that are not different each time
    names = set(la[3]) & set(lb[3]) - {k for a, c in zip(A, A2) if min(len(a), len(c)) > 7 for k in {**a[7], **c[7]} if a[7].get(k) != c[7].get(k)}
    own_only = lambda rows: [r[:7] + [{k: v for k, v in r[7].items() if k in names}] + r[8:] if len(r) > 7 else r for r in rows]
    A, B = own_only(A), own_only(B)
    used, unsteady, late, crash, mended, bad, total, lost, apart, results, moved = {}, 0, 0, [], [], [], 0, 0, False, set(), False
    for i, (a, b, c) in enumerate(zip(A, B, A2)):
        first = not apart and (min(len(a), len(b)) < 8 or a[7] != b[7])  # later differences in them only follow from this one
        apart = apart or first
        if a[0] == "not run" or b[0] == "not run" or c[0] == "not run":
            lost += 1
            continue
        for x in {*(a[4] if len(a) > 4 else ()), *(b[4] if len(b) > 4 else ())}:
            used[x] = used.get(x, 0) + 1
        if len(a) > 4 and a[4] or len(b) > 4 and b[4]:
            continue
        if a[0] in ("slow", "died"):
            late += 1
        elif c[0] in ("slow", "died") or what(a, c):
            unsteady += 1
        elif a[0] == "crash":
            crash.append(i)
            if what(a, b) in ("result", "end"):
                mended.append(i)
        else:
            total += 1
            results.add((a[0], result(a), a[3]))
            moved = moved or a[8] or bool(a[7])
            if what(a, b) or first:
                bad.append(i)
    size = lambda i: len(texts[i])
    notes = []
    if lost:
        notes.append(f"{lost} of {len(kws)} inputs never ran (time limit).")
    early = sorted({*la[2], *lb[2]})
    if early:
        notes.append(f"While loading, the file uses {' and '.join(early)}; that was blocked, so what depends on it fails here.")
    x = next((x for x in la[1] if not x.endswith(BLOCKED)), None)
    if x:
        notes.append(f"{'Both versions fail' if has(lb, x) else 'The old version fails'} while loading ({x}); the rest was run.")
    if acts(old) or acts(new):
        notes.append("Its top-level code ran too.")
    if used:
        notes.append(f"It uses {' and '.join(sorted(used))} on {max(used.values())} inputs; that was blocked and not judged.")
    if unsteady:
        notes.append(f"On {unsteady} inputs the old version gives a different result each time (random, clock or set order); not judged.")
    if late:
        notes.append(f"The old version gave no answer within {EACH} seconds on {late} inputs.")
    opaque = sorted({x for r in A + B if len(r) > 5 for x in r[5]})
    if opaque:
        notes.append(f"Of {', '.join(opaque[:3])} only the type was compared.")
    own = "\n".join(ast.unparse(functions(x)[name]) for x in (old, new))
    notes += [say for rx, say in SIGNS if re.search(rx, own) and not (unsteady and "clock" in say)]
    if needs:
        notes.append(f"Each input used a fresh {name.rpartition('.')[0]}; objects with earlier calls were not tried.")
    if others:
        notes.append(f"{', '.join(others[:3])} changed too; both versions used the new one.")
    if "type hint" in source:
        source += ", so some may never occur"
    fixed = [s.name for s in S if not any(s.key in kw for kw in kws)]
    if fixed:
        notes.append(f"Never varied: {', '.join(fixed)}.")
    a, b = (ast.unparse(functions(x)[name].args) for x in (old, new))
    if a != b:
        notes.append(f"Parameters changed: ({a}) -> ({b}).")
    if mended:
        i = min(mended, key=size)
        notes.append(f"On {len(mended)} more inputs the old version failed and the new one does something else, e.g.\n{pair(texts[i], A[i], B[i], 'result')}")
    tail = "".join(f"\n{n}" for n in notes)
    if not total or unsteady > total:
        i = min(crash, key=size) if crash and not unsteady else None
        why = f"the old version fails on all of them, e.g. {texts[i][:200]}: {A[i][1]}. {ASK.format(name)}" if i is not None else "too few of them can be judged."
        return f"Not compared: {len(kws)} inputs tried ({source}), but {why}{tail}"
    weak = " Few inputs, so this says little." if total < 10 else f" All results are the same ({shown(next(r for r in A if len(r) > 7), 'result')[:60]}), so this says little." if len(results) == 1 and not moved else ""
    if not bad:
        return f"{'Same behaviour' if lost * 4 <= len(kws) else 'Not settled: no difference'} on {total} inputs ({source}).{weak} Speed was not compared.{tail}"
    i = min(bad, key=size)
    a, b = go(old, i)[0], go(new, i)[0]
    if isinstance(a, str) or isinstance(b, str) or stop.is_set():
        a, b = A[i:i + 1], B[i:i + 1]
    a, b = own_only(a), own_only(b)
    if what(b[0], B[i]) and what(b[0], a[0]) and b[0][0] not in ("slow", "died"):
        notes.append("The new version gives a different result each time or depends on earlier calls.")
    elif not what(a[0], b[0]) and a[0][7:8] == b[0][7:8]:
        notes.append("Run alone, this input gives the same in both: the difference depends on earlier calls (hidden state).")
    out = f"DIFFERENT on {len(bad)} of {total} inputs ({source}). Shortest:\n{pair(texts[i], A[i], B[i], what(A[i], B[i]) or 'module')}"
    worse = [k for k in bad if B[k][0] in ("crash", "slow", "died")]
    if worse and B[i][0] not in ("crash", "slow", "died"):
        k = min(worse, key=size)
        out += f"\nOn {len(worse)} of them the new version fails, e.g.\n{pair(texts[k], A[k], B[k], what(A[k], B[k]))}"
    return out + "\nA difference is not automatically a mistake: was it asked for? If not, correct the new version." + "".join(f"\n{n}" for n in notes)
