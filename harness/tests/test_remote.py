"""Remote control, against a stand-in for Telegram that runs in this process."""
import http.server, json, re, threading, time
from pathlib import Path

import pytest

import remote as R
from test_app import A, Fake, call, w  # noqa: F401  (w is the fixture)

KEY = "123456789:" + "A" * 35


class Telegram:
    def __init__(self):
        self.out, self.sent, self.files, self.n, self.asked, self.down, self.lock = [], [], {}, 100, 0, None, threading.Condition()
        t = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def give(self, code, d):
                b = d if isinstance(d, bytes) else json.dumps(d).encode()
                self.send_response(code); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

            def do_GET(self):
                self.give(200, t.files[self.path.rsplit("/", 1)[1]])

            def do_POST(self):
                raw, (_, key, method) = self.rfile.read(int(self.headers["Content-Length"])), self.path.split("/")
                if t.down and method != "getUpdates":
                    return self.give(t.down.pop(0) if len(t.down) > 1 else (t.down.pop(), setattr(t, "down", None))[0], {"ok": False, "description": "busy", "parameters": {"retry_after": 0}})
                if key != "bot" + KEY:
                    return self.give(401, {"ok": False, "error_code": 401, "description": "Unauthorized"})
                if method == "getUpdates":
                    d = json.loads(raw); end = time.time() + 0.3
                    with t.lock:
                        t.out = [u for u in t.out if u["update_id"] >= d.get("offset", 0)]
                        while not t.out and time.time() < end:
                            t.lock.wait(0.05)
                        return self.give(200, {"ok": True, "result": t.out})
                d = {"raw": raw} if "multipart" in self.headers["Content-Type"] else json.loads(raw)
                with t.lock:
                    t.n += 1; t.sent.append((method, d))
                self.give(200, {"ok": True, "result": {"getMe": {"username": "my_bot"}, "getFile": {"file_path": "docs/x.txt"}, "sendMessage": {"message_id": t.n}}.get(method, True)})

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def put(self, **u):
        with self.lock:
            self.asked += 1; self.out.append({"update_id": self.asked, **u}); self.lock.notify_all()

    def write(self, text, who=7, **m):
        self.put(message={"message_id": 1, "date": int(time.time()), "from": {"id": who, "first_name": "Ann"}, "chat": {"id": who, "type": "private"}, "text": text, **m})

    def press(self, label, who=7):
        d = next(b["callback_data"] for _, m in reversed(self.sent) for row in m.get("reply_markup", {}).get("inline_keyboard", []) for b in row if label in b["text"])
        assert len(d.encode()) <= 64
        self.put(callback_query={"id": "c", "from": {"id": who}, "message": {"chat": {"id": who, "type": "private"}}, "data": d})

    def texts(self, method="sendMessage"):
        return [d.get("text", "") for m, d in list(self.sent) if m == method]

    def wait(self, part, method="sendMessage", seconds=10):
        end = time.time() + seconds
        while time.time() < end:
            for x in self.texts(method):
                if part in x:
                    return x
            time.sleep(0.02)
        raise AssertionError(f"{part!r} never came: {self.sent[-6:]}")


@pytest.fixture
def t(w, monkeypatch):
    t = Telegram()
    monkeypatch.setattr(R, "API", f"http://127.0.0.1:{t.server.server_port}")
    yield t
    w.a.remote.stop(); t.server.shutdown()


@pytest.fixture
def on(w, t):
    """Connected and paired with person 7, with a folder known."""
    w.post("new", folder=str(w.work))
    t.write(w.post("remote", key=KEY)["code"]); t.wait("Connected"); t.sent.clear()
    return t


def test_the_key_is_checked_and_kept_encrypted(w, t):
    assert w.get("state")["remote"] == {"on": False, "bot": "", "name": "", "code": "", "note": ""}
    assert w.post("remote", key="hello")[0] == 400 and "doesn't know" in w.post("remote", key="999999:" + "B" * 35)[1]["error"] and not w.a.remote.file.exists()
    r = w.post("remote", key=f" {KEY}\n")
    assert r["on"] and r["bot"] == "my_bot" and re.fullmatch(r"\d{8}", r["code"])
    text = w.a.remote.file.read_text()
    assert KEY not in text and "A" * 20 not in text and w.a.remote.key() == KEY and KEY not in json.dumps(w.get("state"))
    assert R.safety.secret(str(w.a.remote.file)) and R.safety.secret(str(w.a.remote.file.with_name("remote.new.key")))  # Muse's own tools refuse it
    assert w.raw("POST", "/api/remote", '{"do":"off"}', Cookie="")[0] == 403


def test_only_the_person_with_the_code_is_obeyed(w, t):
    w.post("new", folder=str(w.work)); code = w.post("remote", key=KEY)["code"]
    t.write("delete everything", who=9); t.write("00000000" if code != "00000000" else "1", who=9); t.wait("not the code")
    t.write(code, chat={"id": -5, "type": "group"}); time.sleep(0.3); assert "owner" not in w.a.remote.d
    t.write("/start " + code); t.wait("Connected"); assert w.get("state")["remote"]["name"] == "Ann" and not w.get("state")["remote"]["code"]
    t.sent.clear(); t.write("hello", who=9); t.write(code, who=9); t.write("/status"); t.wait("not loaded")
    assert all(d["chat_id"] == 7 for _, d in t.sent) and not Fake.seen


def test_the_code_dies_after_five_wrong_tries(w, t):
    code = w.post("remote", key=KEY)["code"]
    for n in range(5):
        t.write(str(int(code) ^ 1 + n).zfill(8) + "9", who=9)
    end = time.time() + 5
    while not w.a.remote.note and time.time() < end:
        time.sleep(0.02)
    t.write(code); time.sleep(0.4); assert "owner" not in w.a.remote.d and "Too many" in w.get("state")["remote"]["note"]
    t.write(w.post("remote", do="on")["code"]); t.wait("Connected")


def test_a_task_from_the_phone(w, on):
    Fake.script = [{"content": "Let me look.", "calls": [("read", {"path": "a.txt"})]}, "It says one and two."]
    on.write("what is in a.txt?"); assert on.wait("one and two") == "It says one and two."
    s = w.get("session?id=" + w.a.remote.d["sid"]); assert s["events"][0]["via"] == "phone" and s["folder"] == str(w.work)
    assert all(d["link_preview_options"] == {"is_disabled": True} for m, d in on.sent if m == "sendMessage" and "one and two" in d["text"])
    Fake.script = ["Second."]; on.write("more"); on.wait("Second."); assert len(Fake.seen[-1]) == 6


def test_work_at_the_laptop_stays_quiet(w, on):
    Fake.script = ["For the laptop."]
    sid = w.post("new", folder=str(w.work))["id"]; w.post("send", id=sid, text="go"); w.finished(sid); time.sleep(1.3)
    assert not on.sent


def test_permission_and_question_on_the_phone(w, on):
    (w.work.parent / "x").mkdir()
    Fake.script = [call("bash", command="rm -r ../x"), call("bash", command="rm -r ../x"), "Done.", "ok"]
    on.write("clean up"); assert "rm -r ../x" in on.wait("Muse wants to")
    on.press("Allow once", who=9); time.sleep(0.4); assert (w.work.parent / "x").exists()
    on.press("Don't allow"); on.wait("→ not allowed", "editMessageText"); assert (w.work.parent / "x").exists()
    end = time.time() + 5
    while sum("Muse wants to" in x for x in on.texts()) < 2 and time.time() < end:
        time.sleep(0.02)
    on.press("Don't allow")  # Muse tried again, which is a new question
    on.wait("Done."); assert (w.work.parent / "x").exists()
    Fake.script = [call("ask_user", question="Red or blue?", options=["red", "blue"]), "Good."]; on.write("paint"); on.wait("Red or blue?"); on.press("blue"); on.wait("Good.")
    assert "blue" in Fake.seen[-1][-1]["content"]
    Fake.script = [call("ask_user", question="Which name?"), "Fine."]; on.write("name it"); on.wait("Which name?"); on.write("Bob"); on.wait("Fine."); assert "Bob" in Fake.seen[-1][-1]["content"]
    on.press("blue"); on.wait("answered already", "answerCallbackQuery")


def test_long_permission_comes_as_a_file(w, on):
    Fake.script = [call("write", path="n.txt", content="line\n" * 2000 + "LAST"), "ok", "ok"]
    w.a.set(mode="ask"); w.a.get(w.a.remote.session().id).info["mode"] = "ask"
    on.write("go"); on.wait("only the beginning"); assert any(m == "sendDocument" and b"LAST" in d["raw"] for m, d in on.sent)
    on.press("Allow once"); on.wait("ok"); assert (w.work / "n.txt").exists()


def test_old_and_forwarded_messages_are_not_carried_out(w, on):
    on.write("delete all", date=int(time.time()) - 4000); on.wait("not reachable")
    on.write("do this", forward_origin={"type": "user"}); on.wait("forwarded"); on.write("", voice={}); on.wait("only read text"); assert not Fake.seen


def test_files_both_ways(w, on):
    on.files["x.txt"] = b"hello from the phone"
    on.write("", document={"file_id": "f", "file_name": "../../no te.txt", "file_size": 20}); on.wait("Got the file")
    Fake.script = ["Read."]; on.write("read it"); on.wait("Read."); p = re.search(r"attached: (.+?)\]", Fake.seen[-1][-1]["content"])[1]
    assert Path(p).as_posix().endswith("/files/no te.txt") and open(p).read() == "hello from the phone"
    on.write("/file a.txt"); end = time.time() + 5
    while not any(m == "sendDocument" for m, _ in on.sent) and time.time() < end:
        time.sleep(0.02)
    assert b"one\ntwo" in next(d["raw"] for m, d in on.sent if m == "sendDocument").replace(b"\r\n", b"\n")
    for bad in (".env", "../outside.html", "nothing", ""):
        n = len(on.texts()); on.write(f"/file {bad}"); end = time.time() + 5
        while len(on.texts()) == n and time.time() < end:
            time.sleep(0.02)
        assert "only send files from the work folder" in on.texts()[-1], bad


def test_moving_between_conversations(w, on):
    Fake.script = ["First.", "Second.", "Third."]
    on.write("one"); on.wait("First."); a = w.a.remote.d["sid"]
    on.write("/new two"); on.wait("Second."); assert w.a.remote.d["sid"] != a
    on.write("/list"); on.wait("which conversation"); on.press("one"); on.wait("You are in “one”"); assert w.a.remote.d["sid"] == a and on.texts()[-1] in ("First.", "You are in “one”.")
    on.write("three"); on.wait("Third."); assert [e["text"] for e in w.get(f"session?id={a}")["events"] if e["k"] == "user"] == ["one", "three"]
    other = w.work.parent / "other"; other.mkdir(); w.post("new", folder=str(other)); on.write("/folder"); on.wait("which folder"); on.press("other"); on.wait("New conversation in other")


def test_stop_and_adding_words(w, on):
    go = threading.Event()
    Fake.script = [lambda m: (go.wait(5), call("bash", command="echo hi"))[1], "End.", "End."]
    on.write("long job"); on.wait("Muse:", seconds=12); on.write("and be quick"); time.sleep(0.4); go.set(); on.wait("End.")
    assert "and be quick" in json.dumps(Fake.seen[-1]) and any(m == "deleteMessage" for m, _ in on.sent)  # the line that shows the progress is gone
    hold = threading.Event(); Fake.script = [lambda m: (hold.wait(5), "x")[1]]
    on.write("again"); time.sleep(0.5); on.write("/stop"); time.sleep(0.4); hold.set(); w.finished(w.a.remote.d["sid"])
    on.write("/stop"); on.wait("Nothing is running")


def test_an_answer_survives_a_bad_connection(w, on, monkeypatch):
    Fake.script = ["It arrived."]; on.down = [500, 429]; on.write("go"); on.wait("It arrived.", seconds=20)


def test_nothing_happens_twice(w, on):
    Fake.script = ["Once."]; on.write("go"); on.wait("Once."); u = on.asked
    w.a.remote.stop(); on.out.append({"update_id": u, "message": {"date": int(time.time()), "from": {"id": 7}, "chat": {"id": 7, "type": "private"}, "text": "go"}})
    r = R.Remote(w.a, w.home); assert not r.active(); r.resume(); time.sleep(0.6); r.stop(); assert len(Fake.seen) == 1 and r.d["owner"] == 7


def test_off_and_forgotten(w, on):
    assert not w.post("remote", do="off")["on"]; time.sleep(0.5); on.write("hello"); time.sleep(0.5); r = R.Remote(w.a, w.home); r.resume(); assert not Fake.seen and not r.active()
    assert w.post("remote", do="on")["name"] == "Ann" and w.post("remote", do="forget") == {"on": False, "bot": "", "name": "", "code": "", "note": ""} and not w.a.remote.file.exists()


def test_a_broken_reply_does_not_make_it_deaf(w, on, monkeypatch):
    say = w.a.remote.say
    def fail(*a, **k):
        monkeypatch.setattr(w.a.remote, "say", say); raise R.Refused(0, "gone")
    monkeypatch.setattr(w.a.remote, "say", fail); on.write("/file nothing"); time.sleep(0.4)
    on.write("/status"); on.wait("Muse is")


def test_an_answer_waits_for_the_connection_and_is_not_mixed_up(w, on, monkeypatch):
    r, say, tries = w.a.remote, w.a.remote.say, []
    def late(text, *a, **k):
        tries.append(text)
        if len(tries) == 1:
            Fake.script = ["For the laptop."]; w.post("send", id=r.d["sid"], text="meanwhile"); w.finished(r.d["sid"]); raise R.Refused(0, "gone")
        return say(text, *a, **k)
    monkeypatch.setattr(r, "say", late); Fake.script = ["For the phone."]; on.write("go"); end = time.time() + 5
    while not r.late and time.time() < end:
        time.sleep(0.02)
    r.late[0] = (0, r.late[0][1]); on.wait("For the phone."); time.sleep(1.3); assert "For the laptop." not in on.texts()


def test_what_is_too_long_can_only_be_allowed_at_the_laptop(w, on):
    Fake.script = [call("write", path="n.txt", content="line\n" * 6000), "ok", "ok"]
    w.a.get(w.a.remote.session().id).info["mode"] = "ask"; on.write("go"); on.wait("only allow it at the laptop")
    assert [b["text"] for b in on.sent[-1][1]["reply_markup"]["inline_keyboard"][0]] == ["Don't allow"]; on.press("Don't allow"); on.wait("ok"); assert not (w.work / "n.txt").exists()


def test_a_file_goes_along_into_a_new_conversation(w, on):
    on.files["x.txt"] = b"hello"; on.write("", caption="/new sum it up", document={"file_id": "f", "file_name": "a.txt", "file_size": 5}); Fake.script = ["Sum."]; on.wait("Sum.")
    p = re.search(r"attached: (.+?)\]", Fake.seen[-1][-1]["content"])[1]; assert w.a.remote.d["sid"] in p and open(p).read() == "hello"


def test_removing_the_phone_leaves_nothing_behind(w, on):
    r = w.a.remote; w.post("remote", do="forget"); r.d["done"] = [1]; r.save(); assert not list(w.home.glob("remote*"))


def test_long_texts_are_cut_well():
    x = "\n".join(f"line {i} 😀" for i in range(3000)); p = R.pieces(x)
    assert all(len(y.encode("utf-16-le")) // 2 <= R.PART for y in p) and "\n".join(p) == x and R.pieces("  ") == [] and len(R.pieces("😀" * 5000)) == 3
