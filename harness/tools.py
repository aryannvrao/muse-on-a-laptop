"""Muse's tools. Muse reads about 100 tokens a second, so every result is short and the full text is kept in a file."""
import ast, difflib, fnmatch, hashlib, itertools, json, os, re, shutil, subprocess, threading, time, tomllib
from pathlib import Path

import browse, compare, docs, safety
from job import Job, program

LIMIT = 5000        # characters per result, about 1,300 tokens
READ_LINES = 250
SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".pytest_cache", ".mypy_cache", ".next", "target"}


def spec(name, desc, props, need):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": props, "required": need}}}


S, I, B = {"type": "string"}, {"type": "integer"}, {"type": "boolean"}
BASH = spec("bash", "Run a command in Git Bash. The folder and exported variables carry over to the next call. No keyboard input is possible. Use background=true for servers and other programs that keep running.",
            {"command": S, "timeout": {**I, "description": "seconds, default 120"}, "background": B}, ["command"])
SPECS = [
    BASH,
    spec("read", "Read a text, PDF, Word, Excel, PowerPoint or notebook file, or list a folder. Large files come in parts.", {"path": S, "start": {**I, "description": "first line, from 1"}, "lines": I, "find": {**S, "description": "in a book or long file: what you want to know, in its own words; returns only the passages that fit"}}, ["path"]),
    spec("edit", "Replace one piece of text in a file. `old` must match exactly one place; include a line or two around it if needed.", {"path": S, "old": S, "new": S, "all": {**B, "description": "replace every match"}}, ["path", "old", "new"]),
    spec("write", "Create a file or replace all of it.", {"path": S, "content": S}, ["path", "content"]),
    spec("compare", "Checks that a Python function still behaves as before: runs old and new version on hundreds of inputs. Use it instead of own tests.", {"path": S, "function": S, "calls": {**S, "description": "only if asked for: example calls"}}, ["path"]),
    spec("search", "Find a regular expression in file contents below a folder, or files by name.", {"pattern": S, "path": S, "files": {**S, "description": "only these files, e.g. *.py"}, "names": {**B, "description": "match file names instead of contents"}}, ["pattern"]),
    spec("web", "Answer a question from the web: searches, reads the best pages and returns only the passages that fit, with their addresses. Knows security advisories too: name the CVE number, or the package. Or give an address to read that page or PDF.", {"query": {**S, "description": "the question with all important names and words, or an https:// address"}, "find": {**S, "description": "with an address: what you want to know from that page"}}, ["query"]),
]
MORE = [
    spec("find_tools", "Find extra tools (browser, desktop control, reverse engineering, memory). Returns names and parameters.", {"query": S}, ["query"]),
    spec("use_tool", "Call a tool that find_tools returned.", {"name": S, "arguments": {"type": "object"}}, ["name", "arguments"]),
]
ALIAS = {"shell": "bash", "run": "bash", "run_command": "bash", "exec": "bash", "read_file": "read", "cat": "read", "view": "read", "ls": "read", "list_dir": "read", "write_file": "write", "create_file": "write",
         "edit_file": "edit", "str_replace": "edit", "apply_patch": "edit", "grep": "search", "search_files": "search", "glob": "search", "web_search": "web", "web_fetch": "web", "fetch": "web"}
PARAMS = {"cmd": "command", "file": "path", "file_path": "path", "filename": "path", "offset": "start", "limit": "lines", "old_string": "old", "old_str": "old", "new_string": "new", "new_str": "new",
          "replace_all": "all", "text": "content", "contents": "content", "regex": "pattern", "glob": "files", "url": "query", "q": "query"}


class ToolError(Exception):
    pass


def find_bash():
    for p in (os.environ.get("MUSE_BASH"), r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files (x86)\Git\bin\bash.exe"):
        if p and Path(p).exists():
            return p
    found = program("bash")
    if not found:
        raise ToolError("Git Bash is not installed.")
    return found


def as_text(data):
    for enc in ("utf-8", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", "replace")


def decode(data):
    """(text, encoding) such that text.encode(encoding) gives exactly the same bytes."""
    tries = ["utf-8-sig"] if data.startswith(b"\xef\xbb\xbf") else ["utf-16"] if data.startswith(b"\xff\xfe") else []
    for enc in tries + ["utf-8", "cp1252"]:
        try:
            text = data.decode(enc)
            if text.encode(enc) == data:
                return text, enc
        except UnicodeError:
            pass
    return data.decode("latin-1"), "latin-1"


def check_syntax(path, text):
    """A one-line problem with the file, or None."""
    ext = path.suffix.lower()
    try:
        if ext == ".py":
            ast.parse(text)
        elif ext == ".json":
            json.loads(text)
        elif ext == ".toml":
            tomllib.loads(text)
        elif ext in (".js", ".mjs", ".cjs") and program("node"):
            r = subprocess.run([program("node"), "--check", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
            if r.returncode:
                return " ".join(r.stderr.strip().splitlines()[:5])[:300]
    except SyntaxError as e:
        return f"line {e.lineno}: {e.msg}"
    except ValueError as e:
        return str(e)[:200]
    except (OSError, subprocess.TimeoutExpired, RecursionError, MemoryError):  # too long or too deep to check
        pass
    return None


class Tools:
    def __init__(self, root, state, ask=None, extra=None):
        """root = work folder, state = this session's own folder, ask(reason, detail) -> bool, extra = other tool servers."""
        self.root = Path(root).resolve()
        self.cwd = self.root
        self.state = Path(state)
        self.ask = ask or (lambda reason, detail: False)
        self.extra = extra
        self.env = {}
        self.jobs = {}
        self.backups = []   # [path, backup file or None when the file was new, fingerprint of what Muse wrote]
        self.since = 0      # how many backups there were when the current task began
        self.hinted = set() # functions for which `compare` was already suggested
        self.unchecked = [] # files changed since the last command that worked
        self.changed = []   # all files changed in this session
        self.last_exit = None
        self.stop = threading.Event()
        self.ids = itertools.count(1)
        (self.state / "out").mkdir(parents=True, exist_ok=True)

    def specs(self):
        return SPECS + (MORE if self.extra and self.extra.available() else [])

    # ---- shared helpers ----
    def allowed(self, reason, detail):
        return not self.stop.is_set() and bool(self.ask(reason, detail)) and not self.stop.is_set()

    def path(self, p, write=False):
        r = safety.real(p, self.cwd)
        if safety.secret(str(r)):
            raise ToolError("That file holds secrets, so it is off limits. Work without it, or ask the user for the part you need.")
        if write and not safety.inside(r, self.root) and not safety.inside(r, self.state) and not self.allowed("changes a file outside the work folder", str(r)):
            raise ToolError("The user did not allow changing a file outside the work folder.")
        return r

    def show(self, p):
        try:
            return p.relative_to(self.root).as_posix()
        except ValueError:
            return p.as_posix()

    def cut(self, text, limit=LIMIT, line=0):
        """Keep the start and the (more useful) end; save everything."""
        text = re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", text).replace("\r\n", "\n")
        text = "\n".join(l.rsplit("\r", 1)[-1] for l in text.split("\n"))  # progress bars: only their last state
        text = re.sub(r"\n{3,}", "\n\n", text).strip("\n")
        if len(text) <= limit:
            return text
        f = self.state / "out" / f"{next(self.ids)}.txt"
        f.write_text(text, encoding="utf-8")
        if line and text.count("\n") > 5:  # one very long line would push out everything else
            text = "\n".join(l if len(l) <= line else f"{l[:line // 2]} [... {len(l) - line // 2} characters]" for l in text.split("\n"))
            if len(text) <= limit:
                return f"{text}\n[long lines shortened; everything is in {f.as_posix()}]"
        head, tail = text[:limit // 3], text[-(limit - limit // 3):]
        head = head[:head.rfind("\n")] if "\n" in head else head
        tail = tail[tail.find("\n") + 1:] if "\n" in tail else tail
        left = text.count("\n") - head.count("\n") - tail.count("\n") - 1
        return f"{head}\n[... {max(left, 0)} lines left out; everything is in {f.as_posix()} ...]\n{tail}"

    def replace(self, p, data):
        """Write a file and remember the old one for undo."""
        b = None
        if p.exists():
            b = self.state / "backup" / f"{next(self.ids)}-{p.name}"
            b.parent.mkdir(exist_ok=True)
            shutil.copy2(p, b)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        self.backups.append((p, b, hashlib.md5(data).digest()))

    def undo(self):
        if not self.backups:
            return None
        p, b, wrote = self.backups.pop()
        kept = ""
        if p.is_file() and hashlib.md5(p.read_bytes()).digest() != wrote:  # someone else changed it since
            k = self.state / "backup" / f"{next(self.ids)}-changed-{p.name}"
            k.parent.mkdir(exist_ok=True)
            shutil.copy2(p, k)
            kept = f". It had been changed after Muse's edit; that version is kept in {k}"
        if b:
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(b, p)
            return f"restored {self.show(p)}{kept}"
        p.unlink(missing_ok=True)
        return f"removed {self.show(p)}, which was new{kept}"

    def wrote(self, p, text):
        name = self.show(p)
        if safety.inside(p, self.root):
            for l in (self.unchecked, self.changed):
                if name not in l:
                    l.append(name)
        bad = check_syntax(p, text)
        return f"\nWarning: this file now has a syntax error: {bad}" if bad else self.suggest(p, text)

    def suggest(self, p, text):
        """One short line when a Python function that was there before has changed."""
        q, b, _ = self.backups[-1]
        if q != p or not b or p.suffix.lower() != ".py" or not any(s["function"]["name"] == "compare" for s in self.specs()):
            return ""
        try:
            new = [n for n in compare.changed(decode(b.read_bytes())[0].replace("\r\n", "\n"), text.replace("\r\n", "\n")) if (p, n) not in self.hinted][:3]
        except Exception:  # the file is written: a hint must not turn that into an error
            return ""
        self.hinted.update((p, n) for n in new)
        return "".join(f'\n[If {n} must still give the same results as before, call compare(path="{self.show(p)}", function="{n}") now. It runs the old and the new version on hundreds of inputs, so you need no test of your own.]' for n in new[:1]) + (f"\n[Also changed: {', '.join(new[1:])}.]" if new[1:] else "")

    def check(self, command):
        """What every command goes through before it runs."""
        hit = safety.secret(command, self.cwd)
        if hit:
            raise ToolError(f"This command touches {hit}, which holds secrets, so it was not run. Work without it.")
        why = safety.risk(command, self.cwd, self.root)
        if why and not self.allowed(why, command):
            raise ToolError(f"Not run: this {why}, and the user did not allow it. Find another way, or say in your answer that this step is left for the user.")

    # ---- the tools ----
    def bash(self, command, timeout=120, background=False):
        self.check(command)
        exports = "".join(f"export {k}={sh(v)}\n" for k, v in self.env.items())
        n = next(self.ids)
        mark = self.state / "out" / f"{n}.state"
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "PAGER": "cat", "GIT_PAGER": "cat", "GIT_TERMINAL_PROMPT": "0", "TERM": "dumb", "PIP_PROGRESS_BAR": "off", "NO_COLOR": "1", "CI": "1"}
        file = self.state / "out" / f"{n}.sh"
        if background:
            file.write_text(f"{exports}{command}\n", "utf-8", "replace", "\n")
            log = self.state / "out" / f"job{n}.log"
            with open(log, "wb") as f:
                j = self.jobs[n] = Job([find_bash(), file.as_posix()], f, self.cwd, env)
            p = j.p
            time.sleep(1.5)
            now = as_text(log.read_bytes())[-1500:].strip()
            self.last_exit = p.poll() or 0
            state = "is running" if p.poll() is None else f"already ended with code {p.returncode}"
            return f"Job {n} {state}. Its output goes to {log.as_posix()}; it is stopped when the session ends.\n{now}".strip()
        file.write_text(f"{exports}muse_path0=$PATH\ntrap 'c=$?; {{ pwd -W 2>/dev/null || pwd; [ \"$PATH\" = \"$muse_path0\" ] || echo new; echo; export -p; }} > {sh(mark.as_posix())}; exit $c' EXIT\n{command}\n", "utf-8", "replace", "\n")
        t = time.time()
        out = self.state / "out" / f"{n}.raw"
        with open(out, "wb") as f:
            j = self.jobs[n] = Job([find_bash(), file.as_posix()], f, self.cwd, env)
            p = j.p
            limit, ended = max(1, min(int(timeout or 120), 1800)), None
            while p.poll() is None:
                if self.stop.is_set() or time.time() - t > limit:
                    ended = "stopped by the user" if self.stop.is_set() else f"stopped after {limit} s; use background=true or a longer timeout if it needs more"
                    j.kill()
                    break
                time.sleep(0.03)
        text = as_text(out.read_bytes())
        for x in (out, file):
            try:
                x.unlink(missing_ok=True)
            except PermissionError:
                pass
        if not j.active():  # otherwise something started with & still runs; it ends with the session
            self.jobs.pop(n).release()
        self.carry(mark)
        self.last_exit = 1 if ended else p.returncode
        if self.last_exit == 0:
            self.unchecked = [] if tries(command) else [f for f in self.unchecked if Path(f).suffix.lower() in CODE or Path(f).name not in command]
        took = time.time() - t
        note = f"[{ended}]" if ended else (f"[exit code {p.returncode}{hint(p.returncode, text)}]" if p.returncode else "")
        slow = f"[took {took:.0f} s]" if took > 10 and not ended else ""
        body = self.cut(text, line=500)
        return "\n".join(x for x in (body, note, slow) if x) or "[done, no output]"

    def carry(self, mark):
        """Take over the folder and exported variables from the finished command."""
        if not mark.exists():
            return
        lines = as_text(mark.read_bytes()).split("\n")
        mark.unlink(missing_ok=True)
        where = Path(lines[0].strip())
        if where.is_dir():
            self.cwd = where.resolve()
        for m in re.finditer(r'^declare -x (\w+)="((?:[^"\\]|\\.)*)"', "\n".join(lines[1:]), re.M):
            k, v = m[1], re.sub(r'\\(["$`\\])', r"\1", m[2])
            if k == "PATH" and lines[1].strip() == "new" or k not in ("PWD", "OLDPWD", "SHLVL", "_", "PATH") and k.upper() not in OWN and os.environ.get(k) != v:
                self.env[k] = v

    def book(self, p):
        """Text of a document, kept so that a long book is unpacked only once."""
        s = p.stat()
        kept = self.state / "out" / f"doc-{hashlib.sha256(f'{p}|{s.st_mtime_ns}|{s.st_size}'.encode()).hexdigest()[:16]}.txt"
        if kept.exists():
            return kept.read_text("utf-8")
        text = docs.text(p)
        if s.st_size > 300_000:
            kept.write_text(text, "utf-8", errors="replace", newline="\n")
        return text

    def read(self, path, start=1, lines=READ_LINES, find=None):
        p = self.path(path)
        if p.is_dir():
            items = sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
            rows = [f"{x.name}/" if x.is_dir() else f"{x.name}  {size(x)}" for x in items if x.name not in SKIP]
            return self.cut("\n".join(rows)) or "[empty folder]"
        if not p.exists():
            near = difflib.get_close_matches(p.name, [x.name for x in files(self.root, None, 3000)], 3, 0.6)
            raise ToolError(f"{self.show(p)} does not exist." + (f" Similar names: {', '.join(near)}" if near else ""))
        if p.suffix.lower() in docs.KINDS:
            try:
                text = self.book(p)
            except Exception as e:  # damaged or locked files fail in many ways
                raise ToolError(f"{self.show(p)} could not be read: {type(e).__name__}: {str(e)[:200]}") from None
        else:
            text, enc = decode(p.read_bytes())
        if "\0" in text[:4000]:
            return f"[binary file, {size(p)}; use bash with a suitable program]"
        if find:
            marked = re.sub(r"^\[((?:page|slide) \d+)(?: of \d+)?\]$", r"#### \1", text.replace("\r\n", "\n"), flags=re.M)
            got = browse.best(find, [("", "", marked)], LIMIT, 8)
            return "\n\n".join(f"[{h}]\n{x}" if h else x for _, h, x, _ in got) or "[no passage fits; try other words, or read the file with start]"
        rows = text.replace("\r\n", "\n").split("\n")
        start, lines = max(1, int(start or 1)), max(1, int(lines or READ_LINES))
        part, used = [], 0
        for r in rows[start - 1:start - 1 + lines]:
            r = r if len(r) <= 600 else r[:600] + f" [... {len(r) - 600} more characters]"
            if used + len(r) > 2 * LIMIT and part:
                break
            part.append(r); used += len(r) + 1
        end = start - 1 + len(part)
        head = "" if start == 1 and end >= len(rows) else f"[lines {start}-{end} of {len(rows)}" + (f"; continue with start={end + 1}" if end < len(rows) else "") + "]\n"
        return head + "\n".join(part) if any(part) else "[empty file]" if len(rows) <= 1 else head + "[nothing there]"

    def edit(self, path, old, new, all=False):
        p = self.path(path, write=True)
        if not p.is_file():
            raise ToolError(f"{self.show(p)} does not exist. Use write to create it.")
        raw, enc = decode(p.read_bytes())
        text, old, new = raw.replace("\r\n", "\n"), old.replace("\r\n", "\n"), new.replace("\r\n", "\n")
        if not old:
            raise ToolError("`old` is empty. Give the text to replace, or use write.")
        if old == new:
            raise ToolError("`old` and `new` are the same, so nothing would change.")
        n = text.count(old)
        if n == 0:
            got = loose(text, old, new)
            if not got:
                raise ToolError("`old` is not in the file. The closest place is:\n" + closest(text, old))
            text2, note = got, " (matched apart from spaces)"
        elif n > 1 and not all:
            at = [text[:m.start()].count("\n") + 1 for m in re.finditer(re.escape(old), text)][:8]
            raise ToolError(f"`old` matches {n} places (lines {', '.join(map(str, at))}). Add a neighbouring line to pick one, or set all=true.")
        else:
            text2, note = text.replace(old, new), f" ({n} places)" if n > 1 else ""
        try:
            data = merge(raw, text, text2).encode(enc)
        except UnicodeEncodeError as e:
            raise ToolError(f"{self.show(p)} is saved as {enc}, which has no {e.object[e.start]!r}. Use other characters, or save the whole file again with write.") from None
        self.replace(p, data)
        return f"Changed {self.show(p)}{note}." + self.wrote(p, text2)

    def write(self, path, content):
        p = self.path(path, write=True)
        if p.is_dir():
            raise ToolError(f"{self.show(p)} is a folder.")
        before = p.stat().st_size if p.exists() else None
        self.replace(p, content.encode("utf-8", "replace"))
        note = f"{'Replaced' if before is not None else 'Created'} {self.show(p)} ({content.count(chr(10)) + 1} lines)."
        if before and before > 400 and len(content.encode()) < before / 2:
            note += f" It was {before} bytes and is now {len(content.encode())}; if that was not intended, the old version is {self.backups[-1][1].as_posix()}"
        return note + self.wrote(p, content)

    def compare(self, path, function="", calls=""):
        p = self.path(path)
        name = self.show(p)
        own = [(i >= self.since, b) for i, (q, b, _) in enumerate(self.backups) if q == p]
        now, first = [b for late, b in own if late][:1], [b for _, b in own if b][:1]  # when this task began (None: no such file); before the first edit of all
        if not (now or first) or None in now or not p.is_file():
            raise ToolError(f"There is no older version of {name}: " + (f"it was new in this {'task' if now else 'conversation'}." if own else "only changes made with edit or write are kept."))
        old, before, new = (decode(f.read_bytes())[0].replace("\r\n", "\n") for f in ((now or first)[0], first[0], p))
        try:
            if now and compare.flat(ast.parse(old)) == compare.flat(ast.parse(new)):  # only comments since then: they must not hide an earlier change
                now, old = [], before
            a, b = compare.functions(old), compare.functions(new)
        except (SyntaxError, ValueError) as e:
            raise ToolError(f"The old or the new version of {name} has a syntax error: {e}") from None
        both, other = [n for n in a if n in b], compare.changed(old, new)
        fits = ([n for n in both if n == function] or [n for n in both if n.endswith("." + function)]) if function else other
        if len(fits) != 1:
            raise ToolError(f"{function or 'function'}: choose one function that both versions have. Changed: {', '.join(other) or 'none'}. New or renamed: {', '.join(n for n in b if n not in a) or 'none'}.")
        # the same way to an OK as for a program that Muse starts, with the whole text it runs; what changed comes first, because a long text is cut
        diff = "\n".join(difflib.unified_diff(old.split("\n"), new.split("\n"), "before", "now", n=1, lineterm=""))
        self.check(f"# {name}, function {fits[0]}: runs both versions. What changed:\ncat <<'MUSE_DIFF'\n{diff}\n\nMUSE_DIFF\n# now\npython - <<'MUSE_NEW'\n{new}\nMUSE_NEW\n# before the change\npython - <<'MUSE_OLD'\n{old}\nMUSE_OLD")
        near = [p] + [f for d in dict.fromkeys((p.parent, p.parent / "tests", p.parent / "test", self.root / "tests", self.root / "test")) if d.is_dir() for f in sorted(d.glob("*.py")) if f != p][:200]
        places = [(f.name, t) for f in near if f.stat().st_size < 300_000 for t in [decode(f.read_bytes())[0]] if fits[0].rsplit(".", 1)[-1] + "(" in t]
        others = list(dict.fromkeys(self.show(q) for q, _, _ in self.backups[self.since if now else 0:] if q != p and q.suffix.lower() == ".py" and not q.name.startswith("test")))
        try:
            out = compare.compare(old, new, fits[0], p, self.root, places, self.stop, calls, others)
        except RecursionError:
            raise ToolError("Not compared: an expression in this function is too long to take apart. Write a short test instead.") from None
        out += f"\nOld = the file {'when this task began' if now else 'before your first edit in this conversation'}."
        if now and fits[0] in compare.changed(before, old):
            out += f" Your earlier changes to {fits[0]} are not in this comparison."
        return self.cut(out)

    def search(self, pattern, path=".", files_=None, names=False):
        base = self.path(path or ".")
        if not base.exists():
            raise ToolError(f"{self.show(base)} does not exist.")
        try:
            rx = re.compile(pattern, 0 if re.search(r"[A-Z]", pattern) else re.I)
        except re.error:
            rx = re.compile(re.escape(pattern), re.I)
        pool = [base] if base.is_file() else files(base, files_, 20000)
        hits, count, t = [], 0, time.time()
        if names:
            wild = re.compile(fnmatch.translate(pattern), re.I) if re.search(r"[*?]", pattern) else rx
            found = [self.show(f) for f in pool if wild.search(f.name)]
            return self.cut("\n".join(found[:80]) + (f"\n[{len(found) - 80} more]" if len(found) > 80 else "")) or "[no such file]"
        for f in pool:
            if time.time() - t > 20:
                hits.append("[stopped after 20 s; search a smaller folder]"); break
            try:
                if f.stat().st_size > 3_000_000 or safety.secret(str(f)):
                    continue
                data = f.read_bytes()
            except OSError:
                continue
            if b"\0" in data[:2000]:
                continue
            for i, l in enumerate(as_text(data).split("\n"), 1):
                if rx.search(l):
                    count += 1
                    if len(hits) < 40:
                        hits.append(f"{self.show(f)}:{i}: {l.strip()[:200]}")
        if count > 40:
            hits.append(f"[{count - 40} more matches; narrow the search]")
        return self.cut("\n".join(hits)) or "[no match]"

    def web(self, query, find=None):
        q = query.strip()
        try:
            return self.cut(browse.page(q, find) if re.match(r"^https?://", q) else browse.research(q), 2 * LIMIT)
        except browse.WebError as e:
            raise ToolError(str(e)) from None

    def find_tools(self, query):
        return self.cut(self.extra.find(query, stop=self.stop), 2 * LIMIT)

    def use_tool(self, name, arguments):
        why = self.extra.needs_ok(name)
        if why and not self.allowed(why, f"{name} {json.dumps(arguments, ensure_ascii=False)}"):
            raise ToolError("The user did not allow this tool.")
        return self.cut(self.extra.call(name, arguments, self.stop), 2 * LIMIT)

    # ---- entry ----
    def run(self, name, args):
        """Returns (result text, worked)."""
        name = ALIAS.get(name, name)
        specs = {s["function"]["name"]: s["function"]["parameters"] for s in self.specs()}
        if name not in specs:
            return f"There is no tool called {name}. Tools: {', '.join(specs)}.", False
        fn, known = getattr(self, name), specs[name]
        args = {(k if k in known["properties"] else PARAMS.get(k, k)): v for k, v in args.items()}
        args = {k: fix(v, known["properties"][k]["type"]) for k, v in args.items() if k in known["properties"]}
        missing = [k for k in known["required"] if k not in args]
        if missing:
            return f"Missing: {', '.join(missing)}. {name} takes {', '.join(known['properties'])}.", False
        if "files" in args:
            args["files_"] = args.pop("files")
        try:
            out = fn(**args)
            return out, not (name == "bash" and self.last_exit)
        except ToolError as e:
            return str(e), False
        except Exception as e:
            return f"{type(e).__name__}: {e}"[:500], False

    def close(self):
        for j in list(self.jobs.values()):
            j.kill()


OWN = {"PYTHONIOENCODING", "PYTHONUTF8", "PAGER", "GIT_PAGER", "GIT_TERMINAL_PROMPT", "TERM", "PIP_PROGRESS_BAR", "NO_COLOR", "CI", "MSYSTEM", "HOME", "TMP", "TEMP", "HOSTNAME", "SHELL", "EXEPATH", "PLINK_PROTOCOL", "MSYS", "LC_CTYPE"}


CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".bat", ".ps1", ".sql", ".c", ".cpp", ".h", ".cs", ".java", ".go", ".rs", ".rb", ".php", ".html", ".css"}
LOOK = {"ls", "cat", "head", "tail", "wc", "grep", "rg", "find", "echo", "printf", "pwd", "cd", "tree", "stat", "file", "less", "more", "sed", "awk", "sort", "uniq", "cut", "diff", "which", "type", "true", "sleep", "date",
        "mkdir", "cp", "mv", "rm", "touch", "export", "set", "source", "git", "tee", "chmod", "od", "xxd", "for", "do", "done", "if", "then", "fi", "else"}


def tries(command):
    """Does this command run something, or does it only look at files?"""
    shell = safety.split(command)[1]
    firsts = (re.sub(r"^(\s*(\w+=\S*|time|env|timeout\s+\S+))+\s+", "", part).split() for part in re.split(r"&&|\|\||[;|\n(){}]", shell))
    return any(w and w[0].strip("\"'").rsplit("/", 1)[-1] not in LOOK and re.match(r"[\w./~\"'$-]", w[0]) for w in firsts)


def merge(raw, text, text2):
    """raw with the change from text to text2 (the same with plain line ends), so that all other bytes stay as they were."""
    a = len(os.path.commonprefix([text, text2]))
    b = min(len(os.path.commonprefix([text[::-1], text2[::-1]])), len(text) - a, len(text2) - a)
    ends = [len(m[0]) - 1 for m in re.finditer(r"\r?\n", raw)]
    at = lambda i: i + sum(ends[:text.count("\n", 0, i)])
    new = text2[a:len(text2) - b]
    return raw[:at(a)] + (new.replace("\n", "\r\n") if sum(ends) * 2 > len(ends) else new) + raw[at(len(text) - b):]


def sh(v):
    return "'" + str(v).replace("'", "'\\''") + "'"


def fix(v, kind):
    """Muse sometimes writes numbers and yes/no values as text."""
    try:
        if kind == "integer" and not isinstance(v, bool):
            return int(float(v))
        if kind == "boolean" and isinstance(v, str):
            return v.strip().lower() in ("true", "1", "yes")
        if kind == "string" and not isinstance(v, str):
            return json.dumps(v, ensure_ascii=False)
        if kind in ("object", "array") and isinstance(v, str):
            return json.loads(v)
    except (ValueError, TypeError):
        pass
    return v


def hint(code, text):
    low = text[-2000:].lower()
    if code == 127 or "command not found" in low:
        return "; that program is not installed"
    if "no module named" in low:
        return "; a Python package is missing, use the standard library or ask before installing"
    return ""


def size(p):
    try:
        n = p.stat().st_size
    except OSError:
        return "?"
    return f"{n} B" if n < 2000 else f"{n / 1000:.0f} kB" if n < 2_000_000 else f"{n / 1e6:.0f} MB"


def files(base, only=None, limit=20000):
    n = 0
    for d, dirs, names in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x not in SKIP)
        for name in sorted(names):
            if only and not any(fnmatch.fnmatch(name, g.strip().split("/")[-1]) for g in only.split(",")):
                continue
            n += 1
            if n > limit:
                return
            yield Path(d) / name


def loose(text, old, new):
    """Replace `old` when it only differs in the indentation or spaces at line ends."""
    rows, want = text.split("\n"), [l.strip() for l in old.strip("\n").split("\n")]
    if not any(want):
        return None
    at = [i for i in range(len(rows) - len(want) + 1) if all(rows[i + k].strip() == w for k, w in enumerate(want))]
    if len(at) != 1:
        return None
    i, indent = at[0], {}
    for have, gave in zip(rows[i:], old.strip("\n").split("\n")):
        if gave.strip():
            indent.setdefault(lead(gave), lead(have))
    out = []
    for l in new.strip("\n").split("\n"):
        known = [k for k in indent if lead(l).startswith(k)]
        if l.strip() and known:
            k = max(known, key=len)
            l = indent[k] + l[len(k):]
        out.append(l)
    return "\n".join(rows[:i] + out + rows[i + len(want):])


def lead(l):
    return l[:len(l) - len(l.lstrip())]


def closest(text, old):
    rows, want = text.split("\n"), old.strip("\n").split("\n")
    best, score = 0, -1.0
    key = max(want, key=lambda l: len(l.strip())).strip()
    off = next(i for i, l in enumerate(want) if l.strip() == key)
    for i, l in enumerate(rows):
        s = difflib.SequenceMatcher(None, l.strip(), key, autojunk=False)
        if s.real_quick_ratio() > score and s.quick_ratio() > score and s.ratio() > score:
            best, score = i, s.ratio()
    a = max(0, best - off - 1)
    return f"[from line {a + 1}]\n" + "\n".join(rows[a:a + min(len(want) + 3, 25)])
