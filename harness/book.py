"""The open book: Muse reads the whole work folder beforehand, while the user reads, and the finished reading state is kept in a file. A new chat in that folder starts from it.
Measured (bench/book_bench.py, 24 questions about 12 files): 17 instead of 105 seconds of work per question, 23 instead of 21.5 right. The folder, 59,000 tokens, was read once in 430 s; its state (728 MB) is back in 1 s.
It is cheap for Muse because 39 of its 52 layers see only the last 2,048 tokens anyway."""
import hashlib, json, time, zlib
from pathlib import Path
import engine as eng
from shift import Card

HEAD = "Here is the whole work folder, read in advance, every file complete:\n\n"
TAIL = "\n\nQuestions about it come next. You know these files now; look something up only if you are not sure. Answer this message with OK."
LETTERS = 3.3        # per token, a little less than measured (3.48), so that the text is never longer than thought
STEP = 10_000        # letters per step: about 20 seconds, and nothing is lost when the user writes in between
LATEST = 30_000      # letters of changed files that a new chat still gets; with more the folder is read again first
KEEP = 2             # states on the disk


class Book:
    def __init__(self, home, root):
        self.card, self.saved = Card(home, root), Path(home) / "saved"
        self.id = hashlib.sha256(str(self.card.root).lower().encode()).hexdigest()[:16]
        self.file, self.state = Path(home) / "books" / f"{self.id}.json", f"book-{self.id}.bin"
        try:
            self.d = json.loads(self.file.read_text("utf-8"))
            assert isinstance(self.d["text"], str) and isinstance(self.d["done"], int) and isinstance(self.d["files"], dict)
        except (OSError, ValueError, KeyError, TypeError, AssertionError):
            self.d = None

    def now(self):
        """{name: text} of every text file in the folder as it is now. Never secrets, big files or anything outside."""
        return {n: t for n in self.card.names() for t in [self.card.open(n)] if t and t.strip() and "\0" not in t[:4000]}

    def ready(self, key):
        """Read to the end, by this engine and with these tools?"""
        return bool(self.d) and self.d["key"] == key and self.d["done"] == len(self.d["text"]) and (self.saved / self.state).exists()

    def news(self, files=None):
        """What has changed since the reading, as text for Muse; "" if nothing, None if it is too much."""
        files, old = self.now() if files is None else files, self.d["files"]
        new = {n: t for n, t in files.items() if old.get(n) != zlib.crc32(t.encode())}
        gone = [n for n in old if n not in files]
        if sum(map(len, new.values())) > LATEST:
            return None
        parts = [f"=== {n} (as it is now) ===\n{t}" for n, t in new.items()] + ([f"No longer there: {', '.join(gone)}"] if gone else [])
        return "[Changed since you read the folder; only this is valid now:\n\n" + "\n\n".join(parts) + "\n]" if parts else ""

    def start(self, system):
        return [system, {"role": "user", "content": self.d["text"]}, {"role": "assistant", "content": "OK"}]

    def write(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.d, ensure_ascii=False), "utf-8")

    def forget(self):
        self.d = None
        self.file.unlink(missing_ok=True)
        (self.saved / self.state).unlink(missing_ok=True)

    def read(self, engine, a, room, stop, say=lambda text: None, again=False):
        """Read the folder on this lane, step by step. a: the agent whose start prompt, tools and thinking level the later chats will have. Returns what happened."""
        files = self.now()
        text = HEAD + "\n\n".join(f"=== {n} ===\n{t}" for n, t in files.items()) + TAIL
        if len(files) < 2 or len(text) < 3 * STEP:
            return "small"      # opening the files is just as fast
        if len(text) / LETTERS > room:
            return "too big"
        key = engine.start_key(a.messages, a.specs, a.effort)
        if not again and self.ready(key) and self.news(files) is not None:
            return "ready"
        if again or not self.d or self.d["key"] != key or self.d["text"] != text or not (self.saved / self.state).exists():
            self.forget()
            self.d = {"key": key, "text": text, "done": 0, "files": {n: zlib.crc32(t.encode()) for n, t in files.items()}, "at": time.time()}
        elif not engine.slot("restore", self.state):
            self.d["done"] = 0
        kept = self.d["done"]
        while self.d["done"] < len(text) and not stop.is_set():
            say(f"reading {self.card.root.name} in advance: {100 * self.d['done'] // len(text)}%")
            to = min(len(text), self.d["done"] + STEP)
            r = engine.chat([a.messages[0], {"role": "user", "content": text[:to]}], a.specs, a.effort, max_tokens=1, think_max=0, stop=stop)
            if r["finish"] == "stopped":
                break
            self.d["done"] = to
            if to - kept >= 5 * STEP:
                kept = self.keep(engine)
        if self.d["done"] > kept:
            self.keep(engine)
        for p in sorted(self.saved.glob("book-*.bin"), key=lambda p: p.stat().st_mtime, reverse=True)[KEEP:]:
            p.unlink(missing_ok=True)
        return "ready" if self.ready(key) else "stopped"

    def keep(self, engine):
        if engine.slot("save", self.state, 120):
            self.write()
        return self.d["done"]

    def about(self):
        """One line for the memory page."""
        if not self.d:
            return ""
        done, news = 100 * self.d["done"] // max(1, len(self.d["text"])), self.news()
        return f"Read in advance: {len(self.d['files'])} files, {done}%, {time.strftime('%d.%m. %H:%M', time.localtime(self.d['at']))}" + ("" if news == "" else ", some files have changed since" if news else ", much has changed since: it will be read again")
