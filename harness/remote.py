"""Remote control: the user texts Muse from a phone, through a Telegram bot of their own.

This computer asks Telegram for new messages, so nothing on it is open to the network. Only one paired person is obeyed, and only in the private chat.
The bot's key is kept encrypted for this Windows user, in a file that Muse's tools refuse to open by name."""
import base64, ctypes, http.client, json, queue, re, secrets, threading, time, urllib.error, urllib.request
from pathlib import Path

import safety

API = "https://api.telegram.org"
PART = 3900      # Telegram takes 4,096 characters per message
LATE = 15 * 60   # seconds; an older message is not carried out, the laptop was off when it was written
KEY = re.compile(r"\d{5,20}:[\w-]{30,100}")
HELP = """Write what Muse should do. While it works you can add something or answer its questions.

/new  start a new conversation in the same folder
/folder  start one in another folder
/list  go on with an earlier conversation
/status  what Muse is doing
/stop  stop it
/file name  send me a file from the work folder
/sleep  free the laptop's memory

A file that you send here goes to Muse with your next words. It can't see pictures."""


class Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.POINTER(ctypes.c_char))]


def locked(data, undo=False):
    """Encrypt for this Windows user only, or decrypt again."""
    room = ctypes.create_string_buffer(data, len(data))
    a, b = Blob(len(data), ctypes.cast(room, ctypes.POINTER(ctypes.c_char))), Blob()
    lib = ctypes.WinDLL("crypt32")
    if not (lib.CryptUnprotectData if undo else lib.CryptProtectData)(ctypes.byref(a), None, None, None, None, 1, ctypes.byref(b)):
        raise OSError("Windows could not encrypt or decrypt the bot's key")
    try:
        return ctypes.string_at(b.data, b.size)
    finally:
        ctypes.WinDLL("kernel32").LocalFree(ctypes.cast(b.data, ctypes.c_void_p))


def power():
    """(plugged in, percent of the battery), or (None, None) if unknown."""
    try:
        s = (ctypes.c_ubyte * 12)()
        ok = ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))
        return (s[0] == 1, s[2] if s[2] <= 100 else None) if ok else (None, None)
    except (AttributeError, OSError):
        return None, None


class Refused(Exception):
    """Telegram said no (code), or could not be reached (code 0). The text never contains the key."""
    def __init__(self, code, text, wait=0):
        super().__init__(text)
        self.code, self.wait = code, wait


def call(key, method, seconds=20, document=None, **d):
    if document:
        mark, (name, raw) = secrets.token_hex(16), document
        name = re.sub(r'[\r\n"\\]', "_", name)
        body = b"".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in d.items())
        body += f'--{mark}\r\nContent-Disposition: form-data; name="document"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + raw + f"\r\n--{mark}--\r\n".encode()
        kind = f"multipart/form-data; boundary={mark}"
    else:
        body, kind = json.dumps(d).encode(), "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{API}/bot{key}/{method}", body, {"Content-Type": kind}), timeout=seconds) as r:
            return json.loads(r.read())["result"]
    except urllib.error.HTTPError as e:
        try:
            a = json.loads(e.read())
        except (OSError, ValueError, http.client.HTTPException):
            a = {}
        raise Refused(e.code, str(a.get("description") or "error")[:200], int((a.get("parameters") or {}).get("retry_after") or 0)) from None
    except (OSError, ValueError, KeyError, http.client.HTTPException) as e:
        raise Refused(0, f"Telegram can't be reached ({type(e).__name__})") from None


def pieces(text):
    """Cut at line ends where possible. Telegram may count some characters twice, so every piece is cut by that count."""
    size = lambda s: len(s.encode("utf-16-le")) // 2
    out = []
    while size(text) > PART:
        n = PART
        while size(text[:n]) > PART:
            n -= max(1, (size(text[:n]) - PART) // 2)
        at = text.rfind("\n", n // 2, n)
        n = at + 1 if at > 0 else n
        out.append(text[:n].rstrip())
        text = text[n:]
    return [x for x in out + [text.strip()] if x.strip()]


class Remote:
    def __init__(self, app, home):
        self.app, self.file, self.lock = app, Path(home) / "remote.key", threading.RLock()
        try:
            self.d = json.loads(self.file.read_text("utf-8"))
        except (OSError, ValueError):
            self.d = {}
        self.q, self.end = queue.Queue(), None
        self.code, self.note = None, ""
        self.shown, self.progress, self.watch, self.files, self.folders = {}, {}, set(), [], []
        self.late = []   # what could not be sent yet

    def resume(self):
        """Called when the app has opened, not before: another copy that only brings back the window must not listen."""
        if self.d.get("on"):
            self.start()

    # ---- what the window sees and does ----
    def active(self):
        return bool(self.end and not self.end.is_set())

    def now(self):
        c = self.code
        return {"on": self.active(), "bot": self.d.get("bot", ""), "name": self.d.get("name", "") if self.d.get("owner") else "", "code": c["code"] if c and c["until"] > time.time() and self.active() else "", "note": self.note}

    def tell(self, note=None):
        self.note = self.note if note is None else note
        self.app.push({"op": "remote", "remote": self.now()})

    def save(self):
        with self.lock:
            if not self.d.get("key"):  # the phone was removed in the meantime
                return
            new = self.file.with_name("remote.new.key")
            new.write_text(json.dumps(self.d), "utf-8")
            new.replace(self.file)

    def key(self):
        return locked(base64.b64decode(self.d["key"]), undo=True).decode()

    def connect(self, key):
        """The user pasted the key that BotFather gave them."""
        key = key.strip()
        if not KEY.fullmatch(key):
            raise ValueError("This doesn't look like a bot key. BotFather sends it as numbers, a colon and a long row of letters.")
        try:
            bot = call(key, "getMe")
            call(key, "deleteWebhook")
        except Refused as e:
            raise ValueError("Telegram doesn't know this key. Copy it again from BotFather." if e.code in (401, 404) else str(e)) from None
        self.stop()
        self.d = {"key": base64.b64encode(locked(key.encode())).decode(), "bot": bot["username"], "on": True}
        self.save()
        self.start()

    def pair(self):
        """A new code; whoever sends it to the bot in time is the one person Muse obeys."""
        self.code = {"code": f"{secrets.randbelow(10**8):08d}", "until": time.time() + 600, "left": 5}

    def start(self):
        if not self.d.get("key"):
            raise ValueError("Paste your bot's key first.")
        self.stop()
        self.note, self.end = "", threading.Event()
        if not self.d.get("owner"):
            self.pair()
        self.d["on"] = True
        self.save()
        for f in (self.listen, self.report):
            threading.Thread(target=f, args=(self.end,), daemon=True).start()
        self.tell()

    def stop(self, forget=False):
        if self.end:
            self.end.set()
        self.code = None
        self.shown, self.progress, self.watch, self.late = {}, {}, set(), []
        if forget:
            with self.lock:
                self.d = {}
                for f in (self.file, self.file.with_name("remote.new.key")):
                    f.unlink(missing_ok=True)

    def off(self, forget=False):
        self.stop(forget)
        if not forget and self.d:
            self.d["on"] = False
            self.save()
        self.tell("")

    # ---- Telegram to Muse ----
    def listen(self, end):
        offset, wait, down = None, 3, False
        try:
            key = self.key()
        except (OSError, ValueError, KeyError):
            end.set()
            return self.tell("The bot's key can't be read any more. Remove the phone and connect it again.")
        while not end.is_set():
            if power()[0]:  # plugged in: Windows shouldn't fall asleep while the phone may write
                ctypes.windll.kernel32.SetThreadExecutionState(1)
            try:
                many = call(key, "getUpdates", 70, timeout=50, allowed_updates=["message", "callback_query"], **({"offset": offset} if offset else {}))
            except Refused as e:
                if e.code in (401, 404):
                    end.set()
                    return self.tell("Telegram doesn't accept the bot's key any more. Remove the phone and connect it again.")
                if not end.is_set():
                    down = True
                    self.tell("Another program is using the same bot." if e.code == 409 else str(e))
                end.wait(max(e.wait, wait))
                wait = min(wait * 2, 60)
                continue
            wait, offset = 3, None  # after a quiet week Telegram starts with new numbers, so an old one must not stay
            if down and not end.is_set():
                down = False
                self.tell("")
            for u in many:
                offset = u["update_id"] + 1
                try:
                    with self.lock:
                        if end.is_set():
                            return
                        done = self.d.setdefault("done", [])
                        if u["update_id"] in done:
                            continue
                        self.d["done"] = [*done, u["update_id"]][-200:]  # noted before it is carried out: after a crash nothing happens twice
                        self.save()
                    try:
                        self.take(u)
                    except ValueError as e:
                        self.say(str(e))
                except Exception as e:  # nothing may end this thread: the phone would be deaf without anyone noticing
                    print("remote:", type(e).__name__, e)

    def take(self, u):
        press = u.get("callback_query")
        m = (press or {}).get("message") or u.get("message") or {}
        who, chat = ((press or m).get("from") or {}), m.get("chat") or {}
        if chat.get("type") != "private" or not who.get("id") or chat.get("id") != who["id"] or who.get("is_bot"):
            return
        owner = self.d.get("owner")
        if not owner:
            return None if press else self.greet(who, str(m.get("text") or ""))
        if who["id"] != owner:
            return  # strangers get no answer at all
        if press:
            try:
                note = self.pressed(str(press.get("data") or ""))
            except ValueError as e:
                note = str(e)
            return call(self.key(), "answerCallbackQuery", callback_query_id=press["id"], text=(note or "")[:190])
        self.message(m)

    def greet(self, who, text):
        c, said = self.code, re.sub(r"\D", "", text)
        if not c or c["until"] < time.time() or not said:
            return
        if not secrets.compare_digest(said, c["code"]):
            c["left"] -= 1
            if c["left"] <= 0:
                self.code = None
                self.tell("Too many wrong codes. Make a new one.")
            return call(self.key(), "sendMessage", chat_id=who["id"], text="This is not the code that the Muse app shows.")
        self.code = None
        self.d |= {"owner": who["id"], "name": str(who.get("first_name") or "")[:60]}
        self.save()
        self.tell("")
        self.say("Connected. From now on Muse obeys only you here.\n\n" + HELP)

    def session(self, need=True):
        """The conversation the phone is in."""
        try:
            return self.app.get(self.d.get("sid") or "")
        except ValueError:
            return self.fresh() if need else None

    def fresh(self, folder=None):
        old = self.session(need=False)
        folder = folder or (old.info["folder"] if old else self.app.settings["folder"])
        if not folder:
            raise ValueError("Open a folder in the Muse app on the laptop first.")
        s = self.app.new(folder)
        self.go(s)
        return s

    def go(self, s):
        """Move the phone into this conversation, with the files that were sent and not used yet."""
        self.d["sid"], self.files = s.id, [s.keep(Path(f).name, Path(f).read_bytes())["path"] for f in self.files]
        self.save()

    def give(self, s, text):
        files, self.files = self.files, []
        self.app.say(s.id, text, files, via="phone")

    def message(self, m):
        text = str(m.get("text") or m.get("caption") or "").strip()
        if time.time() - m.get("date", 0) > LATE:
            return self.say(f"The laptop was not reachable when you wrote “{text[:200]}”, so I did not do it. Send it again if you still want it.")
        if m.get("forward_origin"):
            return self.say("I don't carry out forwarded messages. Copy the text if you want Muse to read it.")
        if m.get("document"):
            self.fetch(m["document"])
            if not text:
                return self.say("Got the file. What should Muse do with it?")
        elif not text:
            return self.say("Muse can only read text and files.")
        word, _, rest = text.partition(" ")
        own = getattr(self, "do_" + word[1:].partition("@")[0].lower(), None) if re.fullmatch(r"/\w+(@\w+)?", word) else None
        if own:
            return own(rest.strip())
        s = self.session()
        asked = next((e for e in reversed(s.events) if e["k"] == "question" and e["state"] == "running" and e["id"] in s.asks), None)
        if asked and not self.files:
            return s.asks[asked["id"]].put(text[:4000])
        self.give(s, text)

    def fetch(self, d):
        if d.get("file_size", 0) > 20_000_000:
            raise ValueError("Telegram lets me fetch only files up to 20 MB.")
        key = self.key()
        path = call(key, "getFile", file_id=d["file_id"])["file_path"]
        try:
            with urllib.request.urlopen(f"{API}/file/bot{key}/{urllib.request.quote(path)}", timeout=120) as r:
                raw = r.read(20_000_001)
        except (OSError, http.client.HTTPException) as e:
            raise ValueError(f"The file did not arrive ({type(e).__name__}). Send it again.") from None
        s = self.session()
        self.files.append(s.keep(str(d.get("file_name") or "file"), raw)["path"])

    # ---- commands ----
    def do_help(self, _):
        self.say(HELP)
    do_start = do_help

    def do_new(self, text):
        s = self.fresh()
        self.give(s, text) if text else self.say(f"New conversation in {Path(s.info['folder']).name}. What should Muse do?")

    def do_folder(self, _):
        self.folders = self.app.folders()
        self.say("Start a new conversation in which folder?" if self.folders else "Open a folder in the Muse app on the laptop first.", [[(" / ".join(Path(f).parts[-2:])[-60:], f"f:{i}")] for i, f in enumerate(self.folders)])

    def do_list(self, _):
        some = self.app.list()[:8]
        self.say("Go on with which conversation?" if some else "There is none yet.", [[(("● " if x["state"] != "idle" else "") + x["title"][:60], f"s:{x['id']}")] for x in some])

    def do_status(self, _):
        s, e, (plugged, left) = self.session(need=False), self.app.engine_state, power()
        out = [{"ready": "Muse is loaded.", "starting": "Muse is loading.", "off": "Muse is not loaded; your next message loads it (half a minute)."}[e]]
        if s:
            out += [f"Conversation: {s.info.get('title') or 'new'}", f"Folder: {Path(s.info['folder']).name}", self.doing(s) if s.state != "idle" else "Nothing is running here."]
        if left is not None:
            out.append(f"Battery: {left}%{', plugged in' if plugged else ', not plugged in'}")
        self.say("\n".join(out))

    def do_stop(self, _):
        s = self.session(need=False)
        if not s or s.state == "idle":
            return self.say("Nothing is running here.")
        s.agent.stop.set()

    def do_sleep(self, _):
        self.app.rest()
        self.say("Muse is unloaded. Your next message loads it again.")

    def do_file(self, name):
        s = self.session(need=False)
        root = Path(s.info["folder"]) if s else None
        p = (root / name).resolve() if s and name else None
        if not p or not safety.inside(p, root) or safety.secret(str(p)) or not p.is_file():
            raise ValueError("I can only send files from the work folder, for example: /file src/main.py")
        if p.stat().st_size > 45_000_000:
            raise ValueError("Telegram takes only files up to 50 MB.")
        call(self.key(), "sendDocument", 300, document=(p.name, p.read_bytes()), chat_id=self.d["owner"])

    def pressed(self, data):
        kind, _, rest = data.partition(":")
        if kind == "f":
            if not rest.isdigit() or int(rest) >= len(self.folders):
                return "Send /folder again."
            s = self.fresh(self.folders[int(rest)])
            self.say(f"New conversation in {Path(s.info['folder']).name}. What should Muse do?")
        elif kind == "s":
            s = self.app.get(rest)
            self.go(s)
            self.say(f"You are in “{s.info.get('title')}”.")
            if s.state == "idle":
                self.say(self.result(s) or "No answer in it yet.")
            else:
                self.watch.add(s.id)
                self.say(self.doing(s))
                for e in [e for e in s.events if e["k"] in ("ask", "question") and e["state"] == "running"]:
                    self.ask(s, e)
        elif kind in ("a", "q"):
            sid, ask, value = rest.split(":")
            s = self.app.get(sid)
            e = next((e for e in s.events if e.get("id") == ask and e["k"] == {"a": "ask", "q": "question"}[kind] and e["state"] == "running"), None)
            box = s.asks.get(ask)
            if not e or not box:
                return "This was answered already."
            box.put({"y": "yes"}.get(value, "no") if kind == "a" else e["options"][int(value)])
        return None

    # ---- Muse to Telegram ----
    def push(self, m):
        """Called for everything that happens in the app; only what may concern the phone is looked at, on another thread."""
        if self.active() and self.d.get("owner") and (m.get("op") == "status" or m.get("op") in ("add", "set") and m["e"]["k"] in ("ask", "question", "done")):
            self.q.put(m)

    def run(self, s, last=None):
        """The events since the end of the run before; `last` is the place of the event that ended an older run."""
        with s.lock:
            events = s.events if last is None else s.events[:last + 1]
            stop = len(events) - 1 if events and events[-1]["k"] == "done" else len(events)
            at = next((i for i in range(stop - 1, -1, -1) if events[i]["k"] == "done"), -1)
            return events[at + 1:]

    def result(self, s, last=None):
        """Muse's answer: what it wrote after its last tool, and what went wrong."""
        out, said = [], False
        for e in reversed(self.run(s, last)):
            if e["k"] in ("tool", "user") or e["k"] == "note" and said:  # an answer before the last check is not repeated
                break
            if e["k"] in ("text", "error") and e["text"].strip():
                out.insert(0, e["text"].strip())
                said = said or e["k"] == "text"
            elif e["k"] == "done" and e.get("note"):
                out.insert(0, e["note"])
        return "\n\n".join(out)

    def doing(self, s):
        p = s.now()["plan"]
        step = f"\nStep {p['done'] + 1} of {len(p['steps'])}: {p['steps'][p['done']]}" if p["done"] < len(p["steps"]) else ""
        return f"Muse: {s.activity or 'working'}{step}"[:1000]

    def report(self, end):
        while not end.is_set():
            m = None
            if self.late and self.late[0][0] < time.time():
                m = self.late.pop(0)[1]
            else:
                try:
                    m = self.q.get(timeout=1)
                except queue.Empty:
                    pass
            try:
                s = self.app.sessions.get(m["sid"]) if m else None
                if s and (s.id in self.watch or any(e.get("via") == "phone" for e in self.run(s, m.get("i"))) or m["op"] == "set" and m["e"].get("id") in self.shown):
                    try:
                        self.happened(s, m)
                    except Refused as e:
                        if m["op"] == "add" and (not e.code or e.code == 429 or e.code >= 500):  # an answer or a question must not get lost with the connection
                            self.late.append((time.time() + max(20, e.wait), m))
                        raise
                for sid, p in list(self.progress.items()):
                    if p["want"] != p["text"] and time.time() - p["at"] > 4:
                        self.step(sid, p)
            except Refused as e:
                print("remote:", e)
            except Exception as e:
                print("remote:", type(e).__name__, e)

    def happened(self, s, m):
        e = m.get("e") or {}
        if m["op"] == "status":
            if s.state != "idle" and not s.asks:
                self.progress.setdefault(s.id, {"id": None, "text": "", "at": 0})["want"] = self.doing(s)
        elif e["k"] == "done":
            p = self.progress.pop(s.id, None)
            if p and p["id"]:
                try:
                    call(self.key(), "deleteMessage", chat_id=self.d["owner"], message_id=p["id"])
                except Refused:
                    pass
            other = f"[{s.info.get('title')}]\n" if s.id != self.d.get("sid") else ""
            said = self.result(s, m["i"])
            self.say(other + (said or ("Stopped." if e["how"] == "stopped" else "Finished, without words.")), whole="answer.md")
            self.watch.discard(s.id)
        elif e["state"] == "running" and m["op"] == "add":
            self.ask(s, e)
        elif e["state"] != "running" and e["id"] in self.shown:
            mid, text = self.shown.pop(e["id"])
            answer = {"yes": "allowed", "always": "always allowed", "no": "not allowed"}.get(e["state"], e.get("answer") or "not answered")
            call(self.key(), "editMessageText", chat_id=self.d["owner"], message_id=mid, text=f"{text}\n\n→ {answer}"[:PART])

    def ask(self, s, e):
        if e["k"] == "question":
            text, rows = e["text"][:3000] + "\n\n(Press a button, or write your own answer.)" * bool(e["options"]), [[(str(o)[:60], f"q:{s.id}:{e['id']}:{i}")] for i, o in enumerate(e["options"] or [])]
        else:
            text, rows = f"Muse wants to do something that {e['reason']}:\n\n{e['detail'][:2500]}", [[("Allow once", f"a:{s.id}:{e['id']}:y"), ("Don't allow", f"a:{s.id}:{e['id']}:n")]]
            if len(e["detail"]) >= 20000:  # nobody should allow what they can't see, and the app keeps no more than this
                text, rows = text + "\n\n… This is too long to show all of it here. You can only allow it at the laptop.", [rows[0][1:]]
            elif len(e["detail"]) > 2500:
                call(self.key(), "sendDocument", 60, document=("everything.txt", e["detail"].encode()), chat_id=self.d["owner"])
                text += "\n\n… This is only the beginning. All of it is in the file above."
        self.shown[e["id"]] = self.say(text, rows), text

    def step(self, sid, p):
        p["text"], p["at"] = p["want"], time.time()
        try:
            if p["id"]:
                call(self.key(), "editMessageText", chat_id=self.d["owner"], message_id=p["id"], text=p["text"])
            else:
                p["id"] = call(self.key(), "sendMessage", chat_id=self.d["owner"], text=p["text"], disable_notification=True)["message_id"]
        except Refused as e:
            p["at"] += e.wait

    def say(self, text, rows=None, whole=None):
        """Send plain text, with buttons below it. Tries again when the connection is down. Gives the number of the last message."""
        end, parts = self.end, pieces(text)
        if whole and len(parts) > 3:
            call(self.key(), "sendDocument", 60, document=(whole, text.encode()), chat_id=self.d["owner"])
            parts = [*parts[:1], "… The whole answer is in the file above."]
        for i, part in enumerate(parts):
            d = {"chat_id": self.d["owner"], "text": part, "link_preview_options": {"is_disabled": True}}  # a preview would make Telegram open addresses that Muse wrote
            if rows and i == len(parts) - 1:
                d["reply_markup"] = {"inline_keyboard": [[{"text": t, "callback_data": c} for t, c in row] for row in rows]}
            for wait in (2, 5, 15, None):
                try:
                    last = call(self.key(), "sendMessage", **d)["message_id"]
                    break
                except Refused as e:
                    if wait is None or e.code and e.code != 429 and e.code < 500 or end.wait(max(wait, e.wait)):
                        raise
            if i < len(parts) - 1:
                end.wait(1.1)  # Telegram allows about one message per second
        return last
