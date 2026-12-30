"""Muse as an app: its own window, several conversations, helpers. Start it with `python app.py`, or with the shortcut that install.py makes.

A small server on this computer only (127.0.0.1) runs the agent; the window is a browser window without address bar that talks to it.
The page can make Muse run programs, so every request needs a secret cookie, the right host name and the right origin."""
import argparse, difflib, http.server, json, mimetypes, os, queue, re, secrets, shutil, subprocess, sys, threading, time, traceback, urllib.error, urllib.parse, urllib.request, webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import desk, safety
import engine as eng
eng.LANES = int(os.environ.get("MUSE_LANES") or 4)  # the app writes several files and runs helpers at the same time
from agent import FINE, Agent
from extra import Extra
from job import program
from lessons import Lessons
from remote import Remote
from book import Book
from shift import LATER, LETTERS, WORTH, Card, Shift
from tools import ALIAS, Tools, decode, files

UI = Path(__file__).parent / "ui"
HOME = eng.HOME
SESSIONS = HOME / "sessions"
THINK = ("low", "medium", "high", "xhigh")
KEEP_CHATS = 4  # processed conversations kept on disk, 0.2 GB or more each


def read_json(p, other=None):
    try:
        return json.loads(Path(p).read_text("utf-8"))
    except (OSError, ValueError):
        return other


def write_json(p, d):
    new = Path(str(p) + ".new")
    new.write_text(json.dumps(d, ensure_ascii=False), "utf-8")
    new.replace(p)


class Session:
    """One conversation: its agent, and everything the window shows of it."""

    def __init__(self, app, sid, info):
        self.app, self.id, self.info = app, sid, info
        self.dir = SESSIONS / sid
        self.dir.mkdir(parents=True, exist_ok=True)
        self.events, self.rev, self.lock = [], 0, threading.RLock()
        self.asks, self.always = {}, set()
        self.agent, self.state, self.activity = None, "idle", ""
        self.speed = {"now": 0, "used": 0}
        self.last = None  # the newest answer, for the second shift
        self.jobs_seen = {}
        try:
            for l in (self.dir / "events.jsonl").read_text("utf-8").splitlines():
                self.events.append(json.loads(l))
        except (OSError, ValueError):
            pass
        for e in self.events:  # nothing can still be running, and older changes can't be taken back any more
            e.pop("undo", None)
            e.pop("open", None)
            if e.get("state") == "running":
                e["state"] = "stopped"

    # ---- what the window shows ----
    def tell(self, op, **d):
        self.rev += 1
        self.app.push({"sid": self.id, "rev": self.rev, "op": op, **d})

    def add(self, k, **d):
        with self.lock:
            e = {"k": k, "t": round(time.time()), **d}
            self.events.append(e)
            self.tell("add", i=len(self.events) - 1, e=e)
            return e

    def change(self, e, **d):
        with self.lock:
            e.update(d)
            i = next(n for n in range(len(self.events) - 1, -1, -1) if self.events[n] is e)
            self.tell("set", i=i, e=e)

    def status(self, state=None, activity=None):
        with self.lock:
            self.state = state or self.state
            self.activity = self.activity if activity is None else activity
            self.tell("status", status=self.now())

    def now(self):
        t = self.agent.tools if self.agent else None
        return {"state": self.state, "activity": self.activity, "speed": self.speed, "context": eng.CTX, "think": self.info["think"], "mode": self.info["mode"],
                "plan": {"steps": t.steps, "done": t.finished} if t else self.info.get("plan") or {"steps": [], "done": 0},
                "changed": self.changed(), "jobs": self.jobs()}

    def changed(self):
        t = self.agent.tools if self.agent else None
        return [t.show(p) for p in t.before] if t else []

    def jobs(self):
        t = self.agent.tools if self.agent else None
        return [{"n": n, "command": self.jobs_seen.get(n, "program"), "active": bool(j.active())} for n, j in list(t.jobs.items()) if n in self.jobs_seen] if t else []

    def on(self, kind, d):
        with self.lock:
            last = self.events[-1] if self.events else None
            if kind in ("think", "text"):
                if last and last["k"] == kind and last.get("open"):
                    last["text"] += d
                    self.tell("more", i=len(self.events) - 1, text=d)
                else:
                    self.close_text()
                    self.add(kind, text=d, open=True)
                    self.status(activity="thinking" if kind == "think" else "writing")
            elif kind == "peek":  # what Muse would answer now, see peek.py
                if last and last["k"] == "think" and last.get("open"):
                    self.change(last, looks=last.get("looks", []) + [d])
            elif kind == "call" and self.activity != f"preparing {d}":
                self.status(activity=f"preparing {d}")
            elif kind == "begin":
                self.close_text()
                self.add("tool", id=d["id"], name=d["function"]["name"], args=d["parsed"] or {}, state="running")
                self.status(activity=f"using {d['function']['name']}")
            elif kind == "end":
                e = next((e for e in reversed(self.events) if e["k"] == "tool" and e["id"] == d["id"]), None)
                if e:
                    m = re.match(r"Job (\d+) is running", d["text"])
                    if m:
                        self.jobs_seen[int(m[1])] = str(e["args"].get("command", ""))[:200]
                    self.change(e, state="ok" if d["ok"] else "failed", out=d["text"][:20000], seconds=round(d["seconds"], 1))
            elif kind == "note":
                self.close_text()
                self.add("note", text="One more check before the end" if d.startswith("checking before the end") else d)
            elif kind == "step":
                self.close_text()
                if d.get("predicted_per_second"):
                    self.speed["now"] = round(d["predicted_per_second"], 1)
                self.speed["used"] = self.agent.used
                self.status()

    def close_text(self):
        with self.lock:
            last = self.events[-1] if self.events else None
            if last and last.pop("open", None):
                self.tell("set", i=len(self.events) - 1, e=last)

    def notify(self, what, value):
        if what == "show":
            self.tell("show", path=value)
        else:
            self.status()

    # ---- questions to the user ----
    def wait(self, e):
        """Until the window answers, or the user stops Muse."""
        box = self.asks[e["id"]] = queue.Queue()
        before = self.activity
        self.status(activity="waiting for you")
        try:
            while not (self.agent and self.agent.stop.is_set()):
                try:
                    return box.get(timeout=0.2)
                except queue.Empty:
                    pass
            return None
        finally:
            self.asks.pop(e["id"], None)
            self.status(activity=before)

    def allow(self, reason, detail):
        if reason in self.always:
            return True
        detail = re.sub(r"[^\x20-\x7e\n\t\u00a0-\uffff]|[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]", lambda m: f"<U+{ord(m[0]):04X}>", str(detail))  # nothing may hide on the screen
        if len(detail) > 20000:
            detail = f"[Too long: only the first 20000 of {len(detail)} characters are shown.]\n{detail[:20000]}"
        e = self.add("ask", id=secrets.token_hex(6), reason=reason, detail=detail, state="running")
        a = self.wait(e)
        if a == "always":
            self.always.add(reason)
        self.change(e, state={"yes": "yes", "always": "always"}.get(a, "no"))
        return a in ("yes", "always")

    def question(self, text, options):
        e = self.add("question", id=secrets.token_hex(6), text=text, options=options, state="running")
        a = self.wait(e)
        self.change(e, state="answered" if a else "stopped", answer=a or "")
        return a

    # ---- several at once ----
    def crew(self, tool, labels, job):
        """Run job(n, lane, say) for every label, each in a lane of its own, and show them below the tool's line. Returns what they returned."""
        with self.lock:
            card = next((e for e in reversed(self.events) if e["k"] == "tool" and e["name"] == tool), None)
        subs, out = [{"task": t[:300], "last": "waiting", "state": "running"} for t in labels], [None] * len(labels)
        lanes, port, drawn = queue.Queue(), self.agent.engine.port, [0.0]
        for i in range(1, eng.LANES) if eng.LANES > 1 else [0]:
            lanes.put(i)

        def draw(now=False):
            if card and (now or time.time() - drawn[0] > 0.4):
                drawn[0] = time.time()
                self.change(card, subs=subs)

        def go(n):
            lane = lanes.get()

            def say(text, state=None):
                subs[n] |= {"last": text[:160], "state": state or subs[n]["state"]}
                draw(bool(state))
            try:
                out[n] = job(n, lane, say)
            except Exception as ex:
                out[n] = ex
                say(f"{type(ex).__name__}: {ex}", "failed")
            finally:
                if lane:
                    eng.Engine(port, lane).slot("erase")  # gives back the memory it shares with the main conversation
                lanes.put(lane)
        pool = [threading.Thread(target=go, args=(n,), daemon=True) for n in range(len(labels))]
        [t.start() for t in pool]
        [t.join() for t in pool]
        return out

    def team(self, tasks):
        """Helpers: small agents of their own that only look."""
        e0 = self.agent.engine
        alone = eng.LANES == 1 and e0.slot("save", "chat-team.bin")  # one lane: put the main conversation aside

        def job(n, lane, say):
            tools = desk.HelperTools(self.info["folder"], self.dir / "helpers" / f"{time.strftime('%H%M%S')}-{n}-{secrets.token_hex(2)}", self.allow, self.agent.tools)
            a = Agent(eng.Engine(e0.port, lane), tools, tools.state, "low", lambda kind, d: say(d) if kind == "run" else None, minutes=8, max_steps=25, context=8000 if lane else 16000, checks=False, prompt=desk.HELPER_PROMPT)
            over = threading.Event()

            def follow():  # stopping the main agent stops its helpers
                while not over.wait(0.2):
                    if self.agent.stop.is_set():
                        a.stop.set()
            threading.Thread(target=follow, daemon=True).start()
            try:
                a.prime()
                r = a.ask(tasks[n])
                say(f"{r['steps']} steps, {r['seconds']:.0f} s", "ok" if r["answer"] else "failed")
                return r["answer"] or f"[no report: {r['how']}]"
            finally:
                over.set()
                tools.close()
        out = self.crew("helpers", tasks, job)
        if alone:
            e0.slot("restore", "chat-team.bin")
            (HOME / "saved/chat-team.bin").unlink(missing_ok=True)
        return "\n\n".join(f"[helper {n + 1}: {tasks[n][:80]}]\n" + (f"[failed: {type(o).__name__}: {str(o)[:200]}]" if isinstance(o, Exception) else o[:4000]) for n, o in enumerate(out))

    def writers(self, jobs, shared):
        """Every writer goes on from the main conversation as it is now, in a lane of its own; the engine shares what was already read."""
        a = self.agent
        base = list(a.messages)
        calls = base[-1].get("tool_calls") or []

        def job(n, lane, say):
            path, about = jobs[n]
            order = (f"[The writing is split between {len(jobs)} writers who all work at this moment. You are the writer of `{path}`: {about}\n" + (f"All files agree on: {shared}\n" if shared else "")
                     + f"The others write {', '.join(f'`{p}`' for i, (p, _) in enumerate(jobs) if i != n)}. Call write now, once, with the complete content of `{path}` and nothing else. Don't look at anything first.]")
            messages = base + [{"role": "tool", "tool_call_id": c["id"], "name": c["function"]["name"], "content": order if c["function"]["name"] == "write_files" else "[runs later]"} for c in calls]
            count = [0]

            def on(kind, _):
                count[0] += 1
                say(f"{'thinking' if kind == 'think' else 'writing'}, {count[0]} tokens")
            r = eng.Engine(a.engine.port, lane).chat(messages, a.specs, a.effort, max_tokens=7000, think_max={"high": 800, "xhigh": 1200}.get(a.effort, 300), on=on, stop=a.stop)
            text = written(r["message"], path) if r["finish"] not in ("length", "stopped") else None
            say(f"{text.count(chr(10)) + 1} lines" if text is not None else "nothing usable", "ok" if text is not None else "failed")
            with self.lock:
                a.stats["written"] += r["timings"].get("predicted_n", 0)
            return text, {"length": "it was too long for one go.", "stopped": "stopped by the user."}.get(r["finish"], "the writer returned no file.")
        return [(None, f"{type(o).__name__}: {o}") if isinstance(o, Exception) else o for o in self.crew("write_files", [p for p, _ in jobs], job)]

    # ---- work ----
    def build(self):
        if self.agent:
            return self.agent
        i = self.info
        tools = desk.Desk(i["folder"], self.dir, self.allow, self.app.extra, HOME, self.question, self.team, self.notify, i["mode"], self.writers if eng.LANES > 1 else None)
        self.agent = Agent(eng.Engine(self.app.engine.port), tools, self.dir, i["think"], self.on, context=eng.CTX, lessons=Lessons(i["folder"], HOME), prompt=desk.DESK_PROMPT)
        self.agent.load()
        return self.agent

    def send(self, text, attached=(), via=None):
        text = text.strip()
        names = [str(a) for a in attached]
        full = text + (f"\n\n[Files the user attached: {', '.join(names)}]" if names else "")
        with self.lock:
            if not self.info.get("title"):
                self.info["title"] = " ".join(text.split())[:70] or "Attached files"
            busy = self.state != "idle"
            a = self.build()
            self.add("user", text=text, files=[Path(n).name for n in names], undo=len(a.tools.backups), **({"via": via} if via else {}))
            self.save_info()
            if busy:
                a.inbox.append(full)
                return
            self.state = "waiting"
        threading.Thread(target=self.work, args=(full,), daemon=True).start()

    def work(self, text):
        a, app, r = self.agent, self.app, None
        a.stop.clear()
        got, self.last, before = False, None, dict(a.stats)
        app.shift.end()
        try:
            self.status("waiting", "waiting for the other conversation" if app.busy.locked() else "starting Muse")
            while not (got := app.busy.acquire(timeout=0.2)):
                if a.stop.is_set():
                    return
            app.start_engine()
            a.context = eng.CTX  # the engine chose it when it started
            app.take_lane(self)
            if a.stop.is_set():
                return
            self.status("working", "reading")
            a.effort, a.tools.mode, a.reader = self.info["think"], self.info["mode"], eng.LANES - 1 if eng.V26 else 0
            new = len(a.messages) == 1
            known = desk.memories(HOME, a.tools.root) if new else self.new_day()
            if new:
                known = "\n\n".join(x for x in (known, self.open_book()) if x)
            self.info["day"] = time.strftime("%Y-%m-%d")
            notes = Card(HOME, a.tools.root).text(text, LETTERS if new else LATER, "" if new else "\n".join(str(m.get("content")) for m in a.messages))
            text = "\n\n".join(x for x in (known, notes, text) if x)
            r = a.ask(text)
            while a.inbox and r["how"] != "stopped":  # written in the very last moment
                r = a.ask(a.inbox.pop(0))
        except eng.EngineError as e:
            self.add("error", text=str(e))
        except Exception as e:
            traceback.print_exc()
            self.add("error", text=f"{type(e).__name__}: {e}")
        finally:
            self.close_text()
            if got:
                app.busy.release()
                app.keep_later()
            s, last = a.stats, next((e for e in reversed(self.events) if e["k"] == "text"), None)
            if r and r["how"] == "done" and last and FINE.match(last["text"]) and len(last["text"]) < 400 and r["answer"] != last["text"].strip():
                self.change(last, text=r["answer"])  # the window and the phone show the whole answer, without Muse writing it again
            self.add("done", how=r["how"] if r else "stopped", seconds=round(r["seconds"]) if r else 0, note=r["answer"] if r and r["how"] in ("empty", "time") else "",
                     speed=round(s["written"] / s["model_s"], 1) if s["model_s"] else 0, basis=self.basis())
            if r and r["how"] == "done" and s["shortened"] == before["shortened"] and s["written"] - before["written"] >= WORTH:  # after shortening, the start of the job is no longer there without its solution
                self.last = {"answer": r["answer"]}
            try:
                a.save()
                self.save_events()
            except OSError as e:
                print("not saved:", e)
            with self.lock:
                late, a.inbox[:] = "\n\n".join(a.inbox), []
                if late and r and r["how"] != "stopped" and not a.stop.is_set():  # written while this turn was ending
                    self.state = "waiting"
                    threading.Thread(target=self.work, args=(late,), daemon=True).start()
                else:
                    self.status("idle", "")
            if self.state == "idle" and r and r["how"] == "done":
                app.shift.start(self, ["check", "prepare"])

    def new_day(self):
        """The date stands only in the first message of a conversation."""
        today = time.strftime("%Y-%m-%d")
        return f"[Today is {today}.]" if self.info.get("day", today) != today else ""

    def open_book(self):
        """Start this conversation with the folder that Muse has read in advance. Returns what has changed in it since."""
        a, app = self.agent, self.app
        if app.settings.get("shift") != "on":
            return ""
        b = Book(HOME, a.tools.root)
        if not b.ready(app.engine.start_key(a.messages, a.specs, a.effort)):
            return ""
        news, size = b.news(), int(len(b.d["text"]) / 3.4)
        if news is None or size > .6 * eng.CTX or not app.engine.slot("restore", b.state):
            return ""
        a.messages, a.used = b.start(a.messages[0]), size
        self.add("note", text=f"Muse has read this folder in advance ({len(b.d['files'])} files)" + (", plus what has changed since" if news else ""))
        return news

    def basis(self):
        """What the newest answer rests on, counted from the tools that worked, not from what Muse says."""
        n = {"read": set(), "ran": 0, "web": 0}
        for e in reversed(self.events):
            if e["k"] == "user":
                break
            if e["k"] == "tool" and e.get("state") == "ok":
                name, a = ALIAS.get(e["name"], e["name"]), e["args"]
                if name in ("read", "search") or name == "bash" and desk.only_looks(str(a.get("command", ""))):
                    n["read"].add(json.dumps(a, sort_keys=True))
                elif name in ("bash", "compare"):
                    n["ran"] += 1
                elif name in ("web", "helpers"):
                    n["web"] += name == "web"
                    n["read"] |= {e["id"]} if name == "helpers" else set()
        return n | {"read": len(n["read"])}

    def keep(self, name, raw):
        """Store a file that the user attached."""
        d = self.dir / "files"
        d.mkdir(exist_ok=True)
        name = re.sub(r"[^\w .()-]", "_", Path(name or "file").name).strip(". ")[-100:] or "file"
        p = d / name
        for n in range(2, 1000):
            if not p.exists():
                break
            p = d / f"{Path(name).stem} ({n}){Path(name).suffix}"
        p.write_bytes(raw)
        return {"path": p.as_posix(), "name": p.name}

    def save_events(self):
        with self.lock:
            new = self.dir / "events.new"
            new.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in self.events), "utf-8")
            new.replace(self.dir / "events.jsonl")
            self.save_info()

    def save_info(self):
        self.info["updated"] = round(time.time())
        self.info["plan"] = self.now()["plan"]
        write_json(self.dir / "app.json", self.info)
        self.app.push({"op": "sessions"})

    def diffs(self):
        t = self.agent.tools if self.agent else None
        out = []
        for p, old in list(t.before.items()) if t else []:
            try:
                new = decode(p.read_bytes())[0] if p.exists() else None
            except OSError:
                continue
            a, b = ([] if x is None else x.replace("\r\n", "\n").split("\n") for x in (old, new))
            rows = list(difflib.unified_diff(a, b, lineterm="", n=3))[2:]
            if rows:
                out.append({"path": t.show(p), "state": "new" if old is None else "deleted" if new is None else "changed", "rows": rows[:3000],
                            "plus": sum(r[0] == "+" for r in rows), "minus": sum(r[0] == "-" for r in rows)})
        return out

    def close(self):
        if self.agent:
            self.agent.stop.set()
            self.agent.tools.close()


class App:
    def __init__(self, port=None):
        self.engine = eng.Engine(port or eng.PORT)
        self.clients, self.sessions, self.busy, self.lock = [], {}, threading.Lock(), threading.RLock()
        self.engine_state, self.engine_note, self.loading = "off", "", threading.Lock()  # loading takes half a minute; conversations can be opened meanwhile
        self.lane, self.previews, self.remote, self.leave = None, {}, None, False
        self.extra = Extra(eng.LM / "mcp.json", HOME / "extra-tools.json")
        self.settings = {"think": "xhigh", "mode": "work", "folder": "", **read_json(HOME / "app.json", {})}
        SESSIONS.mkdir(parents=True, exist_ok=True)
        self.shift = Shift(self)
        self.remote = Remote(self, HOME)

    def push(self, m):
        for q in list(self.clients):
            q.put(m)
        if self.remote:
            self.remote.push(m)

    # ---- the engine ----
    def engine_is(self, state, note=""):
        self.engine_state, self.engine_note = state, note
        self.push({"op": "engine", "engine": self.engine_now()})

    def engine_now(self):
        return {"state": self.engine_state, "note": self.engine_note, "context": eng.CTX, "lanes": eng.LANES, "model": eng.MODEL.stem, "shift": self.shift.on(), "doing": self.shift.doing}

    def start_engine(self):
        with self.loading:
            if self.engine.healthy() and not (self.engine.asleep() and self.engine.down()):  # after a sleep it starts anew, because other programs may use more memory now
                self.engine.running_lanes()
                if self.engine_state != "ready":
                    self.engine_is("ready")
                return
            self.lane = None
            (HOME / "wanted").touch()  # tests on this laptop step aside when they see it
            self.engine_is("starting")
            try:
                self.engine.up()
                self.engine_is("ready")
            except Exception as e:
                self.engine_is("off", str(e))
                raise

    def warm(self):
        """Get Muse ready before the first message."""
        try:
            with self.busy:
                self.start_engine()
                state = HOME / "sessions" / ".warm"
                tools = desk.Desk(state, state, None, self.extra, HOME, None, None, lambda *_: None, writers=eng.LANES > 1)
                Agent(self.engine, tools, state, self.settings["think"], prompt=desk.DESK_PROMPT, context=eng.CTX).prime()
        except Exception as e:
            print("warm:", e)

    def rest(self):
        """Give Muse's memory back."""
        self.shift.end()
        if self.busy.locked():
            raise ValueError("Muse is working. Stop it first.")
        self.keep_lane()
        self.lane = None
        self.engine.down()
        self.engine_is("off")

    def keep_lane(self):
        """Save the processed conversation to disk. A sleeping engine has nothing to save, and asking would wake it."""
        s = self.lane
        if s and s.agent and s.agent.used > 2500 and self.engine.healthy() and not self.engine.asleep():
            self.engine.slot("save", f"chat-{s.id}.bin")

    def keep_later(self):
        """Save it shortly before the engine falls asleep, or a long conversation would have to be read again, for many minutes."""
        self.worked = mine = time.time()

        def keep():
            if self.worked == mine and not self.leave and self.busy.acquire(blocking=False):
                try:
                    self.keep_lane()
                finally:
                    self.busy.release()
        t = threading.Timer(eng.SLEEP_AFTER - 300, keep)
        t.daemon = True
        t.start()

    def take_lane(self, s):
        """Bring this conversation into the engine. A processed conversation comes back from disk in under a second instead of being read again."""
        if self.lane is s:
            return
        self.keep_lane()
        self.lane = s
        mine = HOME / "saved" / f"chat-{s.id}.bin"
        if not (mine.exists() and self.engine.slot("restore", mine.name)):
            s.status(activity="reading the conversation" if len(s.agent.messages) > 1 else "getting ready")
            s.agent.prime()
        chats = sorted((HOME / "saved").glob("chat-*.bin"), key=lambda p: p.stat().st_mtime, reverse=True)
        for p in chats[KEEP_CHATS:]:
            p.unlink(missing_ok=True)
        for p in sorted((HOME / "saved").glob("start-*.bin"), key=lambda p: p.stat().st_mtime, reverse=True)[8:]:
            p.unlink(missing_ok=True)

    # ---- conversations ----
    def list(self):
        out = []
        for d in SESSIONS.iterdir():
            i = read_json(d / "app.json")
            if i and i.get("title"):
                s = self.sessions.get(d.name)
                out.append({"id": d.name, "title": i["title"], "folder": i["folder"], "updated": i.get("updated", 0), "state": s.state if s else "idle", "waiting": bool(s and s.asks)})
        return sorted(out, key=lambda x: -x["updated"])

    def folders(self):
        """Folders used before, the latest first."""
        return [f for f in dict.fromkeys([self.settings["folder"], *(s["folder"] for s in self.list())]) if f][:12]

    def say(self, sid, text, files, via=None):
        """A message of the user, or a saved instruction (/name)."""
        s = self.get(sid)
        m = re.match(r"/([\w-]+)\s*(.*)", text, re.S)
        saved = commands().get(m[1].lower()) if m else None
        if saved:
            text = saved["text"].replace("$ARGUMENTS", m[2]) if "$ARGUMENTS" in saved["text"] else f"{saved['text']}\n\n{m[2]}".strip()
        here = [str(p) for p in map(Path, files) if safety.inside(p.resolve(), s.dir / "files")]
        if text.strip() or here:
            s.send(text, here, via)

    def new(self, folder, think=None, mode=None):
        p = Path(folder).expanduser()
        if not p.is_dir() or not p.is_absolute():
            raise ValueError(f"This folder does not exist: {folder}")
        self.set(folder=str(p.resolve()))
        sid = time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)
        s = self.sessions[sid] = Session(self, sid, {"title": "", "folder": str(p.resolve()), "created": round(time.time()), "think": think or self.settings["think"], "mode": mode or self.settings["mode"]})
        return s

    def get(self, sid):
        with self.lock:
            s = self.sessions.get(sid)
            if not s:
                if not re.fullmatch(r"[\w-]+", sid or "") or not (SESSIONS / sid / "app.json").exists():
                    raise ValueError("There is no such conversation.")
                s = self.sessions[sid] = Session(self, sid, read_json(SESSIONS / sid / "app.json"))
            return s

    def delete(self, sid):
        s = self.get(sid)
        if s.state != "idle":
            raise ValueError("Stop Muse first.")
        self.shift.end()
        s.close()
        self.sessions.pop(sid, None)
        if self.lane is s:
            self.lane = None
        shutil.rmtree(SESSIONS / sid)
        (HOME / "saved" / f"chat-{sid}.bin").unlink(missing_ok=True)
        self.push({"op": "sessions"})

    def set(self, **d):
        self.settings |= {k: v for k, v in d.items() if v}
        write_json(HOME / "app.json", self.settings)

    def preview(self, s):
        """A secret address below which the page may load files of this conversation's folder."""
        key = next((k for k, v in self.previews.items() if v is s), None)
        if not key:
            key = secrets.token_urlsafe(24)
            self.previews[key] = s
        return key

    def close(self):
        self.remote.stop()
        self.shift.end()
        for s in list(self.sessions.values()):
            s.close()
        end = time.time() + 8
        while any(s.state != "idle" for s in self.sessions.values()) and time.time() < end:
            time.sleep(0.1)
        self.keep_lane()
        self.extra.close()
        self.engine.down()


def written(message, path):
    """The file inside a writer's answer: its write call, or else the longest code block."""
    for c in message.get("tool_calls") or []:
        try:
            text = json.loads(c["function"]["arguments"]).get("content")
        except (ValueError, AttributeError):
            continue
        if isinstance(text, str) and text.strip():
            return text
    blocks = re.findall(r"^(`{3,})[^\n]*\n(.*?)^\1\s*$", message.get("content") or "", re.S | re.M)
    return max((b for _, b in blocks), key=len, default=None)


def pick_folder(start):
    """Windows' own folder window."""
    code = "import sys,tkinter as t\nfrom tkinter import filedialog as f\nr=t.Tk();r.withdraw();r.attributes('-topmost',True)\nsys.stdout.reconfigure(encoding='utf-8')\nprint(f.askdirectory(initialdir=sys.argv[1] or None,title='Folder for Muse to work in',parent=r))"
    exe = Path(sys.executable).with_name("python.exe")
    r = subprocess.run([str(exe if exe.exists() else sys.executable), "-I", "-c", code, start or ""], capture_output=True, text=True, encoding="utf-8", creationflags=subprocess.CREATE_NO_WINDOW)
    return r.stdout.strip()


def commands():
    """Saved instructions: every .md file in the commands folder can be used as /name."""
    out = {}
    for d in (UI.parent / "commands", HOME / "commands"):
        for f in sorted(d.glob("*.md")) if d.is_dir() else []:
            text = f.read_text("utf-8", "replace").strip()
            first, _, rest = text.partition("\n")
            out[f.stem.lower()] = {"name": f.stem.lower(), "about": first.lstrip("# ").strip()[:120], "text": rest.strip() or first}
    return out


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    app = token = first = None

    def log_message(self, *_):
        pass

    # ---- who may talk to us ----
    def mine(self, post=False):
        me = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != me or post and self.headers.get("Origin") != f"http://{me}":
            return False
        jar = dict(p.strip().partition("=")[::2] for p in (self.headers.get("Cookie") or "").split(";"))
        return secrets.compare_digest(jar.get(f"muse{self.server.server_port}", ""), self.token)

    def out(self, code, body=b"", kind="application/json", **headers):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8", "replace")
        self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", **{k.replace("_", "-"): v for k, v in headers.items()}}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        try:
            if u.path.startswith("/preview/"):
                return self.preview(u.path)
            if u.path == "/" and "k" in q and self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}" and secrets.compare_digest(q["k"], self.first):
                return self.out(303, Location="/", Set_Cookie=f"muse{self.server.server_port}={self.token}; HttpOnly; SameSite=Strict; Path=/")
            if not self.mine():
                return self.out(403, b"Open Muse with its shortcut.", "text/plain; charset=utf-8")
            if u.path == "/" or u.path.startswith("/ui/"):
                f = (UI / ("index.html" if u.path == "/" else u.path[4:])).resolve()
                if not safety.inside(f, UI) or not f.is_file():
                    return self.out(404, {"error": "not found"})
                return self.out(200, f.read_bytes(), (mimetypes.guess_type(f.name)[0] or "text/plain") + "; charset=utf-8",
                                Content_Security_Policy="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            if u.path == "/api/live":
                return self.live()
            fn = getattr(self, "get_" + u.path.removeprefix("/api/"), None) if u.path.startswith("/api/") else None
            return self.out(200, fn(q)) if fn else self.out(404, {"error": "not found"})
        except (ConnectionError, TimeoutError):
            pass
        except Exception as e:
            self.fail(e)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not self.mine(post=True) or n > 100_000_000:
                self.close_connection = True
                return self.out(403, {"error": "not allowed"})
            raw = self.rfile.read(n)
            if u.path == "/api/upload":
                return self.out(200, self.upload({k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}, raw))
            fn = getattr(self, "post_" + u.path.removeprefix("/api/"), None) if u.path.startswith("/api/") else None
            return self.out(200, fn(json.loads(raw or b"{}")) or {}) if fn else self.out(404, {"error": "not found"})
        except (ConnectionError, TimeoutError):
            pass
        except Exception as e:
            self.fail(e)

    def fail(self, e):
        if not isinstance(e, (ValueError, KeyError, eng.EngineError)):
            traceback.print_exc()
        self.out(400, {"error": str(e) if isinstance(e, (ValueError, eng.EngineError)) else f"{type(e).__name__}: {e}"})

    def live(self):
        q = queue.Queue()
        self.app.clients.append(q)
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.close_connection = True
            self.wfile.write(b"data: {\"op\":\"hello\"}\n\n")
            while True:
                try:
                    many = [q.get(timeout=5)]
                    while not q.empty():
                        many.append(q.get())
                    self.wfile.write("".join(f"data: {json.dumps(m, ensure_ascii=False)}\n\n" for m in many).encode("utf-8", "replace"))
                except queue.Empty:
                    self.wfile.write(b": still here\n\n")
                self.wfile.flush()
        except OSError:
            pass
        finally:
            self.app.clients.remove(q)

    def preview(self, path):
        _, _, key, *rest = urllib.parse.unquote(path).split("/")
        s = next((v for k, v in self.app.previews.items() if secrets.compare_digest(k.encode(), key.encode())), None)
        if not s or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            return self.out(404, b"", "text/plain")
        p = (Path(s.info["folder"]) / "/".join(rest)).resolve()
        if not safety.inside(p, s.info["folder"]) or safety.secret(str(p)) or not p.is_file():
            return self.out(404, b"not found", "text/plain")
        kind = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        # "sandbox" gives the page an origin of its own, so its scripts can't use Muse's window
        self.out(200, p.read_bytes(), kind + ("; charset=utf-8" if kind.startswith("text/") or "javascript" in kind else ""), Content_Security_Policy="sandbox allow-scripts allow-forms allow-modals", Access_Control_Allow_Origin="null")

    # ---- reading ----
    def get_state(self, q):
        a = self.app
        return {"engine": a.engine_now(), "remote": a.remote.now(), "sessions": a.list(), "folders": a.folders(), "settings": a.settings, "modes": desk.MODES, "commands": [{k: c[k] for k in ("name", "about")} for c in commands().values()]}

    def get_session(self, q):
        s = self.app.get(q["id"])
        s.build()
        with s.lock:
            return {"id": s.id, "title": s.info.get("title"), "folder": s.info["folder"], "rev": s.rev, "events": s.events, "status": s.now(), "preview": self.app.preview(s)}

    def get_files(self, q):
        root, want = Path(self.app.get(q["id"]).info["folder"]), q.get("q", "").lower()
        rows = []
        for f in files(root, None, 20000):
            name = f.relative_to(root).as_posix()
            at = name.lower().find(want)
            if at >= 0:
                rows.append((not f.name.lower().startswith(want), want not in f.name.lower(), len(name), name))
        return [r[-1] for r in sorted(rows)[:12]]

    def get_diffs(self, q):
        return self.app.get(q["id"]).diffs()

    def get_view(self, q):
        s = self.app.get(q["id"])
        p = (Path(s.info["folder"]) / q["path"]).resolve()
        if not safety.inside(p, s.info["folder"]) or safety.secret(str(p)) or not p.is_file():
            raise ValueError("This file can't be shown.")
        if p.stat().st_size > 2_000_000:
            raise ValueError("This file is too large to show.")
        text = decode(p.read_bytes())[0]
        return {"path": q["path"], "text": "[binary file]" if "\0" in text[:4000] else text}

    def get_job(self, q):
        s = self.app.get(q["id"])
        log = s.dir / "out" / f"job{int(q['n'])}.log"
        return {"text": log.read_bytes()[-20000:].decode("utf-8", "replace") if log.exists() else ""}

    def get_find(self, q):
        words, out = q.get("q", "").lower().split(), []
        for i in self.app.list():
            text = i["title"]
            for e in read_lines(SESSIONS / i["id"] / "events.jsonl"):
                if e["k"] in ("user", "text"):
                    text += "\n" + e["text"]
            low = text.lower()
            if words and all(w in low for w in words):
                at = max(0, low.find(words[0]) - 40)
                out.append({**i, "part": " ".join(text[at:at + 140].split())})
        return out[:30]

    # ---- doing ----
    def post_new(self, d):
        return {"id": self.app.new(d.get("folder") or self.app.settings["folder"], d.get("think"), d.get("mode")).id}

    def post_send(self, d):
        self.app.say(d["id"], str(d.get("text", "")), d.get("files") or [])

    def post_quit(self, d):
        self.app.leave = True

    def post_remote(self, d):
        r = self.app.remote
        if d.get("key"):
            r.connect(str(d["key"]))
        elif d.get("do") == "on":
            r.start()
        elif d.get("do") in ("off", "forget"):
            r.off(d["do"] == "forget")
        return r.now()

    def post_stop(self, d):
        s = self.app.get(d["id"])
        if s.agent:
            s.agent.stop.set()

    def post_enough(self, d):
        a = self.app.get(d["id"]).agent
        if a:
            a.hurry = True
        return {"ended": bool(a and a.engine.end_thought())}

    def post_answer(self, d):
        box = self.app.get(d["id"]).asks.get(d["ask"])
        if box:
            box.put(str(d["value"])[:4000])

    def post_set(self, d):
        s = self.app.get(d["id"])
        if d.get("think") in THINK:
            s.info["think"] = d["think"]
            self.app.set(think=d["think"])
        if d.get("mode") in desk.MODES:
            s.info["mode"] = d["mode"]
            self.app.set(mode=d["mode"])
            if s.agent:
                s.agent.tools.mode = d["mode"]
        if s.info.get("title"):
            s.save_info()
        s.status()

    def post_rename(self, d):
        s = self.app.get(d["id"])
        s.info["title"] = " ".join(str(d["title"]).split())[:70] or s.info["title"]
        s.save_info()

    def post_delete(self, d):
        self.app.delete(d["id"])

    def post_undo(self, d):
        s = self.app.get(d["id"])
        if s.state != "idle":
            raise ValueError("Stop Muse first.")
        self.app.shift.end()
        t = s.build().tools
        done = t.put_back(int(d["to"])) if d.get("to") is not None else [x for x in [t.undo()] if x]
        if done:
            s.agent.add({"role": "user", "content": "[The user took back your latest file changes: " + "; ".join(done)[:600] + "]"})
            s.agent.save()
        s.add("note", text="Taken back: " + "; ".join(done) if done else "Nothing to take back since the app was opened.")
        s.save_events()
        s.status()

    def post_pick(self, d):
        return {"folder": pick_folder(self.app.settings["folder"])}

    def post_engine(self, d):
        if d.get("do") == "stop":
            self.app.rest()
        else:
            threading.Thread(target=self.app.warm, daemon=True).start()

    def post_shift(self, d):
        """The second shift: on, off, stop it now, check the newest answer, or look at the folder again."""
        app, do = self.app, d.get("do")
        if do in ("on", "off"):
            app.set(shift=do)
        if do in ("off", "stop"):
            app.shift.end()
        if do in ("check", "look"):
            s = app.get(d["id"])
            if app.lane is not s or not app.engine.healthy():
                raise ValueError("Muse has no fresh answer of this conversation in memory. Send a message first.")
            if eng.LANES < 2:
                raise ValueError("There is not enough memory for a second Muse now. Close other programs, then unload Muse and load it again.")
            if do == "check" and not s.last:
                raise ValueError("The newest answer was already checked, or is too short to check.")
            if s.state != "idle" or not app.shift.start(s, ["check" if do == "check" else "look"], by_hand=True):
                raise ValueError("Muse is busy.")
        app.push({"op": "engine", "engine": app.engine_now()})

    def post_job_stop(self, d):
        t = self.app.get(d["id"]).build().tools
        j = t.jobs.pop(int(d["n"]), None)
        if j:
            j.kill()
        self.app.get(d["id"]).status()

    def post_open(self, d):
        """Show the work folder in Windows Explorer."""
        os.startfile(self.app.get(d["id"]).info["folder"])

    def post_forget(self, d):
        s = self.app.get(d["id"])
        for root in (None, Path(s.info["folder"])):
            desk.memory_file(HOME, root).unlink(missing_ok=True)
        Lessons(s.info["folder"], HOME).forget()
        Card(HOME, s.info["folder"]).forget()
        Book(HOME, s.info["folder"]).forget()

    def get_memory(self, q):
        root = Path(self.app.get(q["id"]).info["folder"])
        return {"text": "\n\n".join(x for x in (Book(HOME, root).about(), desk.memories(HOME, root), Card(HOME, root).text(room=20000), Lessons(root, HOME).text()) if x)}

    def upload(self, q, raw):
        return self.app.get(q["id"]).keep(q.get("name"), raw)


def read_lines(p):
    try:
        return [json.loads(l) for l in p.read_text("utf-8").splitlines()]
    except (OSError, ValueError):
        return []


def serve(app, port=0):
    h = type("H", (Handler,), {"app": app, "token": secrets.token_urlsafe(32), "first": secrets.token_urlsafe(32)})
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_port}/?k={h.first}"


def answers(url):
    try:
        with urllib.request.urlopen(url.split("?")[0] + "ui/muse.svg", timeout=2):
            return True
    except urllib.error.HTTPError as e:
        return e.code == 403 and b"Muse" in e.read()
    except (OSError, ValueError):
        return False


def window(url):
    """Open the app's window, or a normal browser tab if neither Edge nor Chrome is there."""
    for exe in (program("msedge"), r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe", program("chrome"), r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if exe and Path(exe).exists():
            subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={HOME / 'window'}", "--window-size=1320,880", "--no-first-run", "--no-default-browser-check", "--disable-background-mode"])
            return
    webbrowser.open(url)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder", nargs="?", help="folder to work in")
    p.add_argument("--no-window", action="store_true", help="only print the address")
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--cold", action="store_true", help="load Muse only with the first message")
    a = p.parse_args()
    HOME.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None:  # started without a console
        sys.stdout = sys.stderr = open(HOME / "app.log", "w", encoding="utf-8", buffering=1)
    app = App()
    if a.folder:
        app.set(folder=str(Path(a.folder).resolve()))
    other = (HOME / "app.url").read_text() if (HOME / "app.url").exists() else ""
    if other and answers(other):  # already open: show another window of the same app
        if a.folder:
            print("Muse is already open; choose the folder there.")
        window(other)
        return
    server, url = serve(app, a.port)
    (HOME / "app.url").write_text(url)
    app.remote.resume()
    try:
        if not a.cold:
            threading.Thread(target=app.warm, daemon=True).start()
        if a.no_window:
            print(url, flush=True)
            while not app.leave:
                time.sleep(0.5)
            return
        window(url)
        t = seen = time.time()
        while not app.leave and (app.remote.active() or time.time() - seen < (4 if seen > t else 40)):  # until the last window is closed (a reload takes a moment); a phone needs no window
            time.sleep(0.5)
            if app.clients:
                seen = time.time()
    except KeyboardInterrupt:
        pass
    finally:
        (HOME / "app.url").unlink(missing_ok=True)
        app.close()
        server.shutdown()


if __name__ == "__main__":
    main()
