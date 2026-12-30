"""Records every question to the model and its answer, and plays a run again without the model until the harness asks something else.

A changed harness that asks the same questions as before gets the same answers, so its result is known without a graphics card. Only from the
first other question on (the fork) does the model have to work. The work folder is rebuilt by really running the recorded tool calls."""
import copy, json, re, threading, time
from pathlib import Path

from engine import EngineError

NOISE = [(re.compile(p), r) for p, r in ((r"0x[0-9a-fA-F]{6,}", "0x"), (r"\b\d{4}-\d\d-\d\d\b", "DAY"), (r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (?=\w{3} )|\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) +\d{1,2}\b", "DAY"),
    (r"\b\d{1,2}:\d\d(:\d\d(\.\d+)?)?\b", "CLOCK"), (r"\b\d+(\.\d+)? ?(ms|s|sec|secs|seconds)\b", "TIME"), (r"\b(real|user|sys)\s+\d+m[\d.]+s", "TIME"), (r"/tmp/(pytest-of-\w+/pytest-\d+|tmp[\w.]{6,12})", "/tmp/X"), (r"\b(pid|PID|process)[ =:]*\d+", "PID"),
    (r"\b3\.1[2-5]\.\d+\b", "PYTHON"),  # Kaggle's machines with and without a card have different patch versions
    (r"\n?\[took [^\]\n]*\]", ""), (r"(?i)\b(time|took|elapsed)\b[ :=]*\d+\.\d+", "TIME"), (r"muse-gym/tmp\w{6,12}", "muse-gym/X"),
    (r"(?m)^total \d+$", "total"), (r"(?m)^(d[-rwxst]{9}[.+@]? +\d+ \S+ +\S+) +\d+", r"\1 SIZE"), (r"(?m)^([-l][-rwxst]{9}[.+@]? +\d+ \S+ +\S+) +", r"\1 "))]  # ls -l: the shared folder above grows, and with it the columns
WEB = ("web",)      # what these tools say changes from day to day, so their results are recorded, too


class Fork(Exception):
    """Dry play: here the changed harness asks something else."""


def swap(x, pairs):
    """Replace folder names in everything that holds text."""
    if isinstance(x, str):
        for a, b in pairs:
            x = x.replace(a, b)
        return x
    if isinstance(x, list):
        return [swap(v, pairs) for v in x]
    return {k: swap(v, pairs) for k, v in x.items()} if isinstance(x, dict) else x


def ways(old, new):
    """A folder's name as it is, with forward slashes, inside JSON text and its last part alone."""
    old, new = str(old), str(new)
    P = {old: new, json.dumps(old)[1:-1]: json.dumps(new)[1:-1], old.replace("\\", "/"): new.replace("\\", "/"), Path(old).name: Path(new).name}  # the last part alone: Git Bash writes the folders before it differently
    return sorted(P.items(), key=lambda p: -len(p[0]))


def calm(m):
    """A message without what differs between two equal runs. The system prompt and the model's own words stay exact."""
    if m["role"] in ("tool", "user") and isinstance(m.get("content"), str):
        s = m["content"]
        for p, r in NOISE:
            s = p.sub(r, s)
        return {**m, "content": s}
    return m


def apart(a, b, n=60):
    """Where two messages start to differ: ' at 210: ...old... -> ...new...'"""
    x, y = (json.dumps(calm(m), ensure_ascii=False, sort_keys=True) if m else "nothing" for m in (a, b))
    k = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
    return f" at {k}: {x[max(0, k - n):k + n]!r} -> {y[max(0, k - n):k + n]!r}"


class Recorder:
    def __init__(self, engine, file, folder, state, **about):
        self.engine, self.file, self.t0, self.last, self.lock = engine, Path(file), time.time(), [], threading.Lock()
        self.write({"kind": "start", "folder": str(folder), "state": str(state), **about})

    def __getattr__(self, k):
        return getattr(self.engine, k)

    def write(self, row):
        with self.lock, open(self.file, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def chat(self, messages, tools=None, effort="high", max_tokens=6000, think_max=3000, temperature=None, **kw):
        keep = 0
        while keep < min(len(self.last), len(messages)) and self.last[keep] == messages[keep]:
            keep += 1
        row = {"kind": "ask", "at": round(time.time() - self.t0, 1), "keep": keep, "new": copy.deepcopy(messages[keep:]), "effort": effort, "max_tokens": max_tokens, "think_max": think_max, "temperature": temperature}
        if not self.last:
            row["tools"] = tools
        self.last = copy.deepcopy(messages)
        try:
            r = self.engine.chat(messages, tools, effort, max_tokens=max_tokens, think_max=think_max, temperature=temperature, **kw)
        except EngineError as e:
            self.write({**row, "error": str(e)})
            raise
        self.write({**row, "reply": copy.deepcopy(r)})
        return r

    def watch(self, tools):
        """Keep the results of the tools whose answers change from day to day."""
        run = tools.run

        def recorded(name, args):
            text, ok = run(name, args)
            if name in WEB:
                self.write({"kind": "web", "args": args, "text": text, "ok": ok})
            return text, ok
        tools.run = recorded

    def close(self, result):
        self.write({"kind": "end", "seconds": round(time.time() - self.t0, 1), "result": result})


def load(file):
    """-> {start, asks: [{messages, reply or error, ...}], web: {args: [results]}, end}"""
    t, last = {"start": None, "asks": [], "web": {}, "end": None}, []
    for line in open(file, encoding="utf-8"):
        r = json.loads(line)
        if r["kind"] == "ask":
            last = last[:r["keep"]] + r.pop("new")
            t["asks"].append({**r, "messages": last})
        elif r["kind"] == "web":
            t["web"].setdefault(json.dumps(r["args"], sort_keys=True), []).append((r["text"], r["ok"]))
        else:
            t[r["kind"]] = r
    return t


class Player:
    """In place of the engine. at=N: work with the model from question N on, also if the question is the same (the unchanged harness from the same fork)."""
    PAUSE = 1.05  # Python notices an edit of equal length only by the second in which the file was written; Muse is never faster than that

    def __init__(self, engine, tape, folder, state, at=None, dry=False):
        self.engine, self.tape, self.at, self.dry, self.i, self.fork, self.why = engine, tape, at, dry, 0, None, ""
        self.forward = ways(tape["start"]["folder"], folder) + ways(tape["start"]["state"], state)
        self.back = ways(folder, tape["start"]["folder"]) + ways(state, tape["start"]["state"])
        self.tools = tape["asks"][0].get("tools") if tape["asks"] else None

    def __getattr__(self, k):
        if self.engine is None:
            if k in ("lane", "port"):
                return 0
            if k == "slot":
                return lambda *a: True
            if k == "start_key":
                return lambda *a: "none"
            raise AttributeError(k)
        return getattr(self.engine, k)

    def other(self, messages, tools, effort, max_tokens, think_max, temperature):
        """What differs from the recorded question, or nothing."""
        if self.i >= len(self.tape["asks"]):
            return "the recorded run ended here"
        old = self.tape["asks"][self.i]
        if swap(tools, self.back) != self.tools:
            return "tools"
        if (effort, temperature) != (old["effort"], old["temperature"]):
            return "settings"
        now = swap(messages, self.back)
        for k in range(max(len(now), len(old["messages"]))):
            a, b = (x[k] if k < len(x) else None for x in (old["messages"], now))
            if a != b and (a is None or b is None or calm(a) != calm(b)):
                return f"message {k} ({(b or a)['role']}){apart(a, b)}"
        if "reply" in old and (max_tokens, think_max) != (old["max_tokens"], old["think_max"]):  # another limit matters only if this answer meets it
            r = old["reply"]
            n = r["timings"].get("predicted_n", 10**9)
            cut = "I have thought long enough" in (r["message"].get("reasoning_content") or "")
            if think_max < old["think_max"] and n > think_max or think_max > old["think_max"] and cut or max_tokens < old["max_tokens"] and n > max_tokens or max_tokens > old["max_tokens"] and r["finish"] == "length":
                return "limits"
        return ""

    def chat(self, messages, tools=None, effort="high", max_tokens=6000, think_max=3000, temperature=None, **kw):
        if self.fork is None:
            self.why = "asked for" if self.i == self.at else self.other(messages, tools, effort, max_tokens, think_max, temperature)
            if not self.why:
                old = self.tape["asks"][self.i]
                self.i += 1
                if "error" in old:
                    raise EngineError(old["error"])
                time.sleep(self.PAUSE)
                return swap(copy.deepcopy(old["reply"]), self.forward)
            self.fork = self.i
            if self.dry:
                raise Fork(self.why)
        return self.engine.chat(messages, tools, effort, max_tokens=max_tokens, think_max=think_max, temperature=temperature, **kw)

    def watch(self, tools):
        run, left = tools.run, {k: list(v) for k, v in self.tape["web"].items()}

        def played(name, args):
            old = left.get(json.dumps(swap(args, self.back), sort_keys=True)) if name in WEB and self.fork is None else None
            return tuple(old.pop(0)) if old else run(name, args)
        tools.run = played
