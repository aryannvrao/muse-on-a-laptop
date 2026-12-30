"""What earlier sessions learned in a work folder: commands that did not work there and what worked instead, and the test commands.
Kept in the harness's own folder. Only harmless commands are kept, never their output."""
import difflib, hashlib, json, re
from pathlib import Path

import safety

FORM = re.compile(r"command not found|No module named|unrecognized argument|(?:unknown|invalid|illegal) (?:option|argument|command)|is not recognized|No such file or directory|can't open file|cannot find the (?:file|path)|Missing script", re.I)
MISSING = re.compile(r"(?:^|[\s:])([\w.+-]{2,40}): command not found|'([\w.+-]{2,40})' is not recognized", re.M)
PASSED = re.compile(r"\b[1-9]\d* (?:passed|passing)\b|^OK\b|# pass [1-9]", re.M)
TESTS = re.compile(r"\b(?:pytest|unittest|(?:npm|pnpm|yarn)\s+(?:run\s+)?test|node\s+--test|(?:cargo|go|dotnet)\s+test|make\s+(?:test|check))\b", re.I)
PRIVATE = re.compile(r"passw|token|secret|api.?key|auth|bearer|cookie|://[^/\s]*@", re.I)


class Lessons:
    def __init__(self, folder, home):
        self.folder = Path(folder).resolve()
        self.file = Path(home) / "lessons" / (hashlib.md5(str(self.folder).lower().encode("utf-8", "replace")).hexdigest()[:16] + ".json")
        self.failed = []  # [command, was it the command's own fault], newest last
        try:
            d = json.loads(self.file.read_text("utf-8"))
            self.fixed, self.tests, self.missing = [[str(a), str(b)] for a, b in d["fixed"]], [str(x) for x in d["tests"]], [str(x) for x in d["missing"]]
        except (OSError, ValueError, KeyError, TypeError):
            self.fixed, self.tests, self.missing = [], [], []

    def fit(self, command):
        return len(command) <= 200 and "\n" not in command and not PRIVATE.search(command) and not safety.secret(command) and not safety.risk(command, self.folder, self.folder)

    def saw(self, command, ok, output):
        command = command.strip()
        before = json.dumps([self.fixed, self.tests, self.missing])
        parts = [re.sub(r"\s*\d?>\s*(?:&\d|/dev/null)", "", x).strip() for x in re.split(r"&&|\|\||[;|\n]", command)]  # Muse chains commands, so the exit code says little
        gone = [a or b for a, b in MISSING.findall(output)]
        gone = [x for x in dict.fromkeys(gone) if any(p.split(" ")[0] == x for p in parts) and self.fit(x)]
        works = {p.split(" ")[0] for p in parts} - set(gone) if ok else set()
        self.missing = ([x for x in self.missing if x not in works and x not in gone] + gone)[-8:]
        for p in parts:
            if TESTS.search(p) and PASSED.search(output) and self.fit(p):
                self.tests = ([t for t in self.tests if t != p] + [p])[-2:]
        if ok:
            for bad, own in reversed(self.failed):
                if own and bad != command and difflib.SequenceMatcher(None, bad, command).ratio() > 0.6 and self.fit(bad) and self.fit(command):
                    self.fixed = ([p for p in self.fixed if p[0] != bad] + [[bad, command]])[-6:]
                    break
            self.failed = []
            self.fixed = [p for p in self.fixed if p[0] != command]  # it works after all
        elif not gone:
            self.failed = (self.failed + [[command, bool(FORM.search(output))]])[-4:]
        if before != json.dumps([self.fixed, self.tests, self.missing]):
            self.save()

    def save(self):
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps({"folder": str(self.folder), "fixed": self.fixed, "tests": self.tests, "missing": self.missing}, ensure_ascii=False, indent=1), "utf-8")
        except OSError:
            pass  # only a convenience

    def text(self):
        out = [f"`{bad}` did not work, `{good}` did" for bad, good in self.fixed] + [f"tests ran with `{t}`" for t in self.tests]
        if self.missing:
            out.append("not available: " + ", ".join(self.missing))
        return "[From earlier sessions in this folder: " + "; ".join(out) + ".]" if out else ""

    def forget(self):
        self.fixed, self.tests, self.missing, self.failed = [], [], [], []
        self.file.unlink(missing_ok=True)
