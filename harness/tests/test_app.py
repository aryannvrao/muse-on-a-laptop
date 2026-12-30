"""The app's server, driven like its window drives it. The engine is a stand-in that plays given answers."""
import http.client, json, re, sys, threading, time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import app as A
import desk, docs
import engine as eng


def call(tool, **args):
    return {"content": "", "calls": [(tool, args)]}


class Fake:
    """Plays `script`, one entry per model turn: text, call(...), a list of calls, or a function of the messages."""
    script, seen, slots, lanes = [], [], [], set()

    def __init__(self, port=1, lane=0):
        self.port, self.lane = port, lane

    def healthy(self):
        return True

    def up(self):
        return 0

    def running_lanes(self):
        pass

    def asleep(self):
        return False

    def down(self):
        return True

    def start_key(self, *a):
        return "start-x.bin"

    def end_thought(self):
        Fake.ended = True
        return True

    def slot(self, action, name=None, timeout=60):
        Fake.slots.append((action, name, self.lane))
        return True

    def chat(self, messages, tools=None, effort="high", max_tokens=0, think_max=0, temperature=None, on=lambda *a: None, stop=None):
        Fake.seen.append(json.loads(json.dumps(messages))); Fake.lanes.add(self.lane)
        if self.lane and messages[0]["content"] != desk.HELPER_PROMPT:  # a writer
            name = re.search(r"You are the writer of `([^`]+)`", messages[-1]["content"])[1]
            on("call", "write")
            x = {"content": "```python\nx = 1\n```\n", "calls": []} if name == "b.py" else "sorry" if name == "bad.py" else call("write", path=name, content=f"# {name}\n")
        else:
            x = Fake.script.pop(0) if self.lane == 0 else "helper report"
        if callable(x):
            x = x(messages)
        if isinstance(x, str):
            x = {"content": x, "calls": []}
        calls = [c for y in (x if isinstance(x, list) else [x]) for c in y["calls"]]
        text = "" if isinstance(x, list) else x["content"]
        on("think", "hm")
        if text:
            on("text", text[:3]); on("text", text[3:])
        m = {"role": "assistant", "content": text}
        if calls:
            m["tool_calls"] = [{"id": f"c{len(Fake.seen)}-{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(calls)]
        return {"message": m, "finish": "stopped" if stop and stop.is_set() else "stop", "timings": {"prompt_n": 10, "predicted_n": 5, "predicted_per_second": 12.0, "cache_n": 100}, "seconds": 0.5}


class Window:
    def __init__(self, a, url):
        self.a, self.host = a, url.split("/")[2]
        c = http.client.HTTPConnection(self.host); c.request("GET", "/" + url.split("/", 3)[3]); r = c.getresponse()
        assert r.status == 303 and "HttpOnly" in r.getheader("Set-Cookie") and "SameSite=Strict" in r.getheader("Set-Cookie")
        self.cookie = r.getheader("Set-Cookie").split(";")[0]

    def raw(self, method, path, body=None, **h):
        c = http.client.HTTPConnection(self.host, timeout=20)
        c.request(method, path, body, {k: v for k, v in {"Cookie": self.cookie, "Origin": f"http://{self.host}", **h}.items() if v})
        r = c.getresponse()
        return r.status, r.read(), dict(r.getheaders())

    def get(self, path):
        code, body, _ = self.raw("GET", "/api/" + path)
        return json.loads(body) if code == 200 else (code, json.loads(body))

    def post(self, path, **d):
        code, body, _ = self.raw("POST", "/api/" + path, json.dumps(d))
        return json.loads(body) if code == 200 else (code, json.loads(body))

    def until(self, sid, test, seconds=15):
        end = time.time() + seconds
        while time.time() < end:
            s = self.get(f"session?id={sid}")
            if test(s):
                return s
            time.sleep(0.03)
        raise AssertionError(f"never happened: {json.dumps(s)[-1500:]}")

    def finished(self, sid):
        return self.until(sid, lambda s: s["status"]["state"] == "idle" and s["events"] and s["events"][-1]["k"] == "done")

    def asked(self, sid, k="ask"):
        return self.until(sid, lambda s: any(e["k"] == k and e["state"] == "running" for e in s["events"]))["events"][-1]


@pytest.fixture
def w(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "saved").mkdir(parents=True)
    monkeypatch.setattr(A, "HOME", home); monkeypatch.setattr(A, "SESSIONS", home / "sessions"); monkeypatch.setattr(eng, "HOME", home)
    monkeypatch.setattr(eng, "LM", tmp_path / "nothing"); monkeypatch.setattr(eng, "Engine", Fake); monkeypatch.setattr(eng, "LANES", 3)
    Fake.script, Fake.seen, Fake.slots, Fake.lanes = [], [], [], set()
    work = tmp_path / "work"; work.mkdir()
    (work / "a.txt").write_text("one\ntwo\n"); (work / ".env").write_text("KEY=1"); (tmp_path / "outside.html").write_text("no")
    a = A.App(); server, url = A.serve(a)
    win = Window(a, url); win.work = work; win.home = home
    yield win
    a.close(); server.shutdown()


def test_strangers_are_refused(w):
    assert w.raw("GET", "/api/state", Cookie="")[0] == 403
    assert w.raw("GET", "/api/state", Cookie=w.cookie[:-2] + "xx")[0] == 403
    assert w.raw("GET", "/", Host="evil.example")[0] == 403              # another name that points here
    assert w.raw("POST", "/api/new", "{}", Origin="http://evil.example")[0] == 403
    assert w.raw("POST", "/api/new", "{}", Origin="")[0] == 403
    assert w.raw("POST", "/api/new", "{}", Origin="null")[0] == 403      # a page inside the preview
    c = http.client.HTTPConnection(w.host); c.request("GET", "/?k=wrong"); assert c.getresponse().status == 403
    for p in ("/ui/../app.py", "/ui/%2e%2e/app.py", "/ui/..%5capp.py"):
        assert w.raw("GET", p)[0] == 404
    assert "script-src 'self'" in w.raw("GET", "/")[2]["Content-Security-Policy"]


def test_folder_given_at_the_start_is_offered(w):
    assert json.loads(w.raw("GET", "/api/state")[1])["folders"] == []
    w.a.set(folder=str(w.work))
    assert json.loads(w.raw("GET", "/api/state")[1])["folders"] == [str(w.work)]


def test_conversations_open_while_muse_loads(w, monkeypatch):
    go = threading.Event()
    monkeypatch.setattr(Fake, "healthy", lambda self: False); monkeypatch.setattr(Fake, "up", lambda self: go.wait(15))
    t = threading.Thread(target=w.a.start_engine); t.start()
    try:
        began = time.time()
        sid = w.post("new", folder=str(w.work))["id"]
        assert w.raw("GET", f"/api/session?id={sid}")[0] == 200 and time.time() - began < 3
        assert w.a.engine_state == "starting"
    finally:
        go.set(); t.join()


@pytest.mark.parametrize("stopped", [False, True])
def test_a_message_written_while_a_turn_ends_is_answered(w, stopped):
    sid = w.post("new", folder=str(w.work))["id"]; s = w.a.get(sid); a = s.build(); save, n = a.save, []
    def late():
        n.append(1)
        if len(n) == 1:
            w.post("send", id=sid, text="and this?")
            if stopped:
                a.stop.set()
        return save()
    a.save = late; Fake.script = ["First.", "Second."]; w.post("send", id=sid, text="go"); time.sleep(1)
    e = w.until(sid, lambda s: s["status"]["state"] == "idle")["events"]
    assert [x["k"] for x in e].count("done") == (1 if stopped else 2) and ("Second." in json.dumps(e)) != stopped, e
    assert not a.inbox


def test_preview_stays_in_the_folder(w):
    (w.work / "page.html").write_text("<p>hi</p>"); (w.work / "sub").mkdir()
    sid = w.post("new", folder=str(w.work))["id"]
    key = w.get(f"session?id={sid}")["preview"]
    code, body, h = w.raw("GET", f"/preview/{key}/page.html?123", Cookie="")
    assert code == 200 and body == b"<p>hi</p>" and h["Content-Security-Policy"].startswith("sandbox") and "allow-same-origin" not in h["Content-Security-Policy"]
    for p in ("../outside.html", "%2e%2e/outside.html", "..%5coutside.html", ".env", "sub", "C:/Windows/win.ini", "/C:/Windows/win.ini"):
        assert w.raw("GET", f"/preview/{key}/{p}", Cookie="")[0] == 404, p
    assert w.raw("GET", "/preview/wrong/page.html")[0] == 404
    assert w.get(f"view?id={sid}&path=.env")[0] == 400 and w.get(f"view?id={sid}&path=../outside.html")[0] == 400


def test_a_whole_task(w):
    Fake.script = [call("plan", steps=["look", "change"]), [call("read", path="a.txt"), call("search", pattern="two")], call("edit", path="a.txt", old="two", new="three"), call("bash", command="cat a.txt"), "All done.", "Checked."]
    sid = w.post("new", folder=str(w.work))["id"]
    assert w.post("send", id=sid, text="Change two to three") == {}
    s = w.finished(sid)
    assert [e["k"] for e in s["events"]].count("tool") == 5 and all(e["state"] == "ok" for e in s["events"] if e["k"] == "tool")
    assert (w.work / "a.txt").read_text() == "one\nthree\n" and s["status"]["plan"]["steps"] == ["look", "change"] and s["status"]["changed"] == ["a.txt"]
    d = w.get(f"diffs?id={sid}")
    assert d[0]["plus"] == 1 and d[0]["minus"] == 1 and "+three" in d[0]["rows"]
    assert w.get("state")["sessions"][0]["title"] == "Change two to three"
    assert w.get("find?q=three%20done")[0]["id"] == sid
    w.post("undo", id=sid, to=0)
    assert (w.work / "a.txt").read_text() == "one\ntwo\n" and w.get(f"diffs?id={sid}") == []


def test_permission_yes_no_always(w):
    out = w.work.parent / "x.txt"
    go = [call("bash", command="echo 1 > ../x.txt")]
    Fake.script = go + ["No then."] + go + go + ["ok"] + ["ok"]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="go")
    e = w.asked(sid); assert "outside" in e["reason"] and e["detail"] == "echo 1 > ../x.txt"
    w.post("answer", id=sid, ask=e["id"], value="no")
    s = w.finished(sid); assert not out.exists() and [x for x in s["events"] if x["k"] == "ask"][0]["state"] == "no"
    w.post("send", id=sid, text="again")
    w.post("answer", id=sid, ask=w.asked(sid)["id"], value="always")
    s = w.finished(sid); assert out.exists() and [x["state"] for x in s["events"] if x["k"] == "ask"] == ["no", "always"]


def test_stop_ends_a_question(w):
    Fake.script = [call("ask_user", question="Which one?", options=["a", "b"]), "never"]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="go"); w.asked(sid, "question"); w.post("stop", id=sid)
    s = w.finished(sid); assert s["events"][-1]["how"] == "stopped" and Fake.script == ["never"]


def test_question_is_answered(w):
    Fake.script = [call("ask_user", question="Which one?", options=["a", "b"]), "Took b."]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="go"); w.post("answer", id=sid, ask=w.asked(sid, "question")["id"], value="b")
    w.finished(sid); assert "The user answered: b" in Fake.seen[-1][-1]["content"]


def test_messages_while_muse_works(w):
    Fake.script = [call("bash", command="sleep 1"), "Both done."]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="first")
    w.until(sid, lambda s: any(e["k"] == "tool" for e in s["events"]))
    w.post("send", id=sid, text="and also second")
    w.finished(sid)
    assert Fake.seen[-1][-1] == {"role": "user", "content": "and also second"} and Fake.seen[-1][-2]["role"] == "tool"


def test_look_only_and_ask_first(w):
    Fake.script = [[call("write", path="n.txt", content="x"), call("bash", command="touch m.txt"), call("bash", command="cat a.txt")], "Would write."]
    sid = w.post("new", folder=str(w.work), mode="look")["id"]
    w.post("send", id=sid, text="go"); s = w.finished(sid)
    assert [e["state"] for e in s["events"] if e["k"] == "tool"] == ["failed", "failed", "ok"] and not (w.work / "n.txt").exists() and not (w.work / "m.txt").exists()
    w.post("set", id=sid, mode="ask")
    Fake.script = [call("write", path="n.txt", content="x"), "ok", "ok"]
    w.post("send", id=sid, text="go"); e = w.asked(sid); assert e["reason"] == "writes a file" and not (w.work / "n.txt").exists()
    w.post("answer", id=sid, ask=e["id"], value="yes"); w.finished(sid); assert (w.work / "n.txt").read_text() == "x"


def test_helpers_work_in_their_own_lanes(w):
    Fake.script = [call("helpers", tasks=["find x", "find y", "find z"]), "Together."]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="go"); s = w.finished(sid)
    card = next(e for e in s["events"] if e["k"] == "tool")
    assert [x["state"] for x in card["subs"]] == ["ok"] * 3 and card["out"].count("helper report") == 3 and Fake.lanes == {0, 1, 2}


@pytest.mark.parametrize("mode", ["look", "ask"])
def test_helpers_are_never_freer_than_the_conversation(w, monkeypatch, mode):
    said = []
    def helper(messages):
        if messages[-1]["role"] == "user":
            return call("bash", command="ls && touch made.txt")
        said.append(messages[-1]["content"])
        return "report"
    real = Fake.chat
    def chat(self, messages, *a, **k):
        if self.lane:  # the only helper, while the conversation waits for it
            Fake.script.insert(0, helper(messages))
            return real(Fake(), messages, *a, **k)
        return real(self, messages, *a, **k)
    monkeypatch.setattr(Fake, "chat", chat)
    Fake.script = [call("helpers", tasks=["find x"]), "Done."]
    sid = w.post("new", folder=str(w.work), mode=mode)["id"]
    w.post("send", id=sid, text="go")
    if mode == "ask":
        e = w.asked(sid); assert "touch made.txt" in e["detail"]
        w.post("answer", id=sid, ask=e["id"], value="no")
    w.finished(sid)
    assert not (w.work / "made.txt").exists() and ("look-only" if mode == "look" else "did not allow") in said[0]


def test_a_cut_question_says_so(w):
    sid = w.post("new", folder=str(w.work), mode="ask")["id"]
    Fake.script = [call("write", path="n.txt", content="x" * 30000), "Done."]
    w.post("send", id=sid, text="go"); e = w.asked(sid)
    assert e["detail"].startswith("[Too long: only the first 20000 of 30006 characters are shown.]") and len(e["detail"]) > 20000
    w.post("answer", id=sid, ask=e["id"], value="no"); w.finished(sid)


def test_files_are_written_together(w):
    Fake.script = [call("write_files", files=[{"path": "a.py", "about": "class A"}, {"path": "sub/b.py", "about": "x"}, {"path": "b.py", "about": "x"}, {"path": "bad.py", "about": "x"}], shared="class A has go()"), "ok", "ok"]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="make them"); s = w.finished(sid)
    assert (w.work / "a.py").read_text() == "# a.py\n" and (w.work / "sub/b.py").exists() and (w.work / "b.py").read_text() == "x = 1\n" and not (w.work / "bad.py").exists()
    e = next(e for e in s["events"] if e["k"] == "tool")
    assert [x["state"] for x in e["subs"]] == ["ok", "ok", "ok", "failed"] and "bad.py was NOT written" in e["out"] and s["status"]["changed"] == ["a.py", "sub/b.py", "b.py"]
    asked = [m for m in Fake.seen if "You are the writer of" in m[-1]["content"]]
    assert len(asked) == 4 and all(m[:-1] == asked[0][:-1] and m[-1]["role"] == "tool" and "class A has go()" in m[-1]["content"] for m in asked)  # same start, so nothing is read twice
    assert {(a, l) for a, _, l in Fake.slots if a == "erase"} == {("erase", 1), ("erase", 2)}
    Fake.script = [call("write_files", files=[{"path": "a.py", "about": "x"}, {"path": "c.py", "about": "x"}]), "ok", "ok"]
    w.post("send", id=sid, text="again"); s = w.finished(sid)
    assert "exist already: a.py" in [e for e in s["events"] if e["k"] == "tool"][-1]["out"] and not (w.work / "c.py").exists()


def test_look_only_writes_nothing_together(w):
    Fake.script = [call("write_files", files=[{"path": "a.py", "about": "x"}, {"path": "c.py", "about": "x"}]), "ok"]
    sid = w.post("new", folder=str(w.work), mode="look")["id"]
    w.post("send", id=sid, text="go"); w.finished(sid); assert not (w.work / "a.py").exists() and Fake.lanes == {0}


def test_a_sleeping_engine_starts_anew_and_the_conversation_comes_back(w, monkeypatch):
    done, sleeping = [], [False]
    monkeypatch.setattr(eng, "SLEEP_AFTER", 300.3); monkeypatch.setattr(Fake, "asleep", lambda self: sleeping[0])
    monkeypatch.setattr(Fake, "down", lambda self: done.append("down") or sleeping.__setitem__(0, False) or True); monkeypatch.setattr(Fake, "up", lambda self: done.append("up") or 0)
    Fake.script = ["one", "two"]
    c = w.post("new", folder=str(w.work))["id"]; w.post("send", id=c, text="hello"); w.finished(c); w.a.get(c).agent.used = 9000
    time.sleep(0.8)
    assert Fake.slots.count(("save", f"chat-{c}.bin", 0)) == 1  # saved by itself before the sleep
    (w.home / "saved" / f"chat-{c}.bin").write_bytes(b"x")
    sleeping[0], Fake.slots = True, []
    w.a.keep_lane(); assert not Fake.slots  # that would wake it for nothing
    w.post("send", id=c, text="again"); w.finished(c)
    assert done == ["down", "up"] and ("restore", f"chat-{c}.bin", 0) in Fake.slots


def test_one_lane_puts_the_conversation_aside(w, monkeypatch):
    monkeypatch.setattr(eng, "LANES", 1)
    Fake.script = [call("helpers", tasks=["find x"]), "report of the helper", "Together."]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="go"); w.finished(sid)
    names = [(a, n) for a, n, _ in Fake.slots]
    assert names.index(("save", "chat-team.bin")) < names.index(("restore", "chat-team.bin")) and "report of the helper" in Fake.seen[-1][-1]["content"]


def test_two_conversations_and_coming_back(w):
    Fake.script = ["First.", "Second.", "Third."]
    a, b = (w.post("new", folder=str(w.work))["id"] for _ in range(2))
    w.a.get(a).build().used = 9000
    for sid, text in ((a, "one"), (b, "two")):
        w.post("send", id=sid, text=text); w.finished(sid); w.a.get(sid).agent.used = 9000
    (w.home / "saved" / f"chat-{a}.bin").write_bytes(b"x")
    w.post("send", id=a, text="three"); w.finished(a)
    assert ("save", f"chat-{a}.bin", 0) in Fake.slots and ("save", f"chat-{b}.bin", 0) in Fake.slots and Fake.slots[-1] == ("restore", f"chat-{a}.bin", 0)
    assert [m["content"] for m in Fake.seen[-1] if m["role"] == "assistant"] == ["First."]
    w.a.sessions.clear()  # as after closing the app
    Fake.script = ["Fourth."]
    w.post("send", id=a, text="four"); s = w.finished(a)
    assert [m["content"] for m in Fake.seen[-1] if m["role"] == "assistant"] == ["First.", "Third."] and [e["text"] for e in s["events"] if e["k"] == "user"] == ["one", "three", "four"]
    w.post("delete", id=a); assert [x["id"] for x in w.get("state")["sessions"]] == [b] and (w.work / "a.txt").exists()


def test_attached_files_memory_and_saved_instructions(w):
    sid = w.post("new", folder=str(w.work))["id"]
    code, body, _ = w.raw("POST", f"/api/upload?id={sid}&name=..%2F..%2Fnote.txt", b"hello")
    d = json.loads(body); assert code == 200 and d["name"] == "note.txt" and Path(d["path"]).parent == w.home / "sessions" / sid / "files"
    Fake.script = [[call("read", path=d["path"]), call("remember", text="The user likes tabs"), call("remember", text="password: abc")], "ok", "ok", "ok"]
    w.post("send", id=sid, text="/review the parser", files=[d["path"], "C:/Windows/win.ini"]); s = w.finished(sid)
    first = Fake.seen[0][1]["content"]
    assert "real bugs" in first and "the parser" in first and "note.txt" in first and "win.ini" not in first
    assert [e["state"] for e in s["events"] if e["k"] == "tool"] == ["ok", "ok", "failed"]
    other = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=other, text="hi"); w.finished(other)
    assert "likes tabs" in Fake.seen[-1][1]["content"]
    w.post("forget", id=other); assert w.get(f"memory?id={other}")["text"] == ""


def test_hidden_characters_are_shown_in_questions(w):
    Fake.script = [call("bash", command="echo \u202egpj.exe > ../x.txt"), "ok"]
    sid = w.post("new", folder=str(w.work))["id"]
    w.post("send", id=sid, text="go"); e = w.asked(sid); assert "<U+202E>" in e["detail"]
    w.post("answer", id=sid, ask=e["id"], value="no"); w.finished(sid)


def test_live_updates_rebuild_the_same_conversation(w):
    sid = w.post("new", folder=str(w.work))["id"]
    got, ready = [], threading.Event()

    def follow():
        c = http.client.HTTPConnection(w.host, timeout=20); c.request("GET", "/api/live", headers={"Cookie": w.cookie})
        for l in c.getresponse():
            if l.startswith(b"data:"):
                got.append(json.loads(l[5:])); ready.set()
                if got[-1].get("op") == "status" and got[-1]["status"]["state"] == "idle":
                    return
    t = threading.Thread(target=follow, daemon=True); t.start(); ready.wait(5)
    Fake.script = [call("bash", command="echo hi"), "All **done**."]
    w.post("send", id=sid, text="go"); s = w.finished(sid); t.join(5)
    mine, events = [m for m in got if m.get("sid") == sid], []
    assert [m["rev"] for m in mine] == list(range(1, len(mine) + 1))
    for m in mine:
        if m["op"] == "add": assert m["i"] == len(events); events.append(m["e"])
        elif m["op"] == "more": events[m["i"]]["text"] += m["text"]
        elif m["op"] == "set": events[m["i"]] = m["e"]
    assert events == s["events"]


@pytest.mark.parametrize("cmd,free", [("ls -la; cat a.txt | head", 1), ("git status && git diff", 1), ("cat a 2>/dev/null", 1), ("grep -rn 'x > y' .", 1), ("python x.py", 0), ("echo a > b", 0), ("sed -i s/a/b/ x", 0),
                                      ("find . -delete", 0), ("git push", 0), ("ls $(rm x)", 0), ("git branch -D x", 0), ("find . | xargs rm", 0), ("sort a -o b", 0), ("ls & rm x", 0), ("cat <(rm x)", 0), ("cat a\nrm x", 0), ("git -C . clean -f", 0),
                                      ("env rm x", 0), ("command rm x", 0), ("\\rm x", 0), ("/bin/rm x", 0), ("'rm' x", 0), ("if true; then rm x; fi", 0), ("sed 's/a/b/w out' x", 0), ("time touch x", 0), ("git log --output=x", 0), ("cd /tmp && ls", 1), ("sed -n 5,20p a.py", 1), ("sed -n '1p;w x' a", 0), ("uniq a b", 0), ("X=1 ls", 0), ("git grep -O x", 0), ("git diff HEAD~1 -- a.py | head -50", 1), ("rg --pre rm x", 0),
                                      ("find . -name '*.py' -not -path './x/*'", 1), ("cat > a <<E\nx\nE", 0), ("ls '", 0), ("sort -ro x a", 0), ("echo '$(rm x)'", 0), ("date -s 2020-01-01", 0), ("", 0)])
def test_what_counts_as_looking(cmd, free):
    assert desk.only_looks(cmd) == bool(free)


def test_documents(tmp_path):
    import zipfile
    with zipfile.ZipFile(tmp_path / "a.docx", "w") as z:
        z.writestr("word/document.xml", '<w:document xmlns:w="w"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Title</w:t></w:r></w:p><w:p><w:r><w:t>Hello </w:t></w:r><w:r><w:t>you</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>a</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>b</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
    assert docs.text(tmp_path / "a.docx") == "# Title\nHello you\na | b"
    with zipfile.ZipFile(tmp_path / "a.xlsx", "w") as z:
        z.writestr("xl/workbook.xml", '<workbook xmlns:r="r"><sheets><sheet name="S" sheetId="1" r:id="r1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<R><x Id="r1" Target="worksheets/sheet1.xml"/></R>')
        z.writestr("xl/sharedStrings.xml", "<sst><si><t>name, first</t></si></sst>")
        z.writestr("xl/worksheets/sheet1.xml", '<worksheet><sheetData><row><c r="A1" t="s"><v>0</v></c><c r="C1"><v>5</v></c></row></sheetData></worksheet>')
    assert docs.text(tmp_path / "a.xlsx") == '[sheet S, 1 rows]\n"name, first",,5'
    pypdf = pytest.importorskip("pypdf"); p = pypdf.PdfWriter(); p.add_blank_page(100, 100); p.write(str(tmp_path / "a.pdf"))
    assert "scanned" in docs.text(tmp_path / "a.pdf")


def test_looks_up_a_passage_in_a_book(tmp_path, monkeypatch):
    import tools
    t = tools.Tools(tmp_path, tmp_path / "state"); (tmp_path / "book.pdf").write_bytes(b"x" * 400_000); opened = []
    pages = [f"[page {i} of 900]\nChapter text number {i} about other things.\nMore words." for i in range(1, 901)]
    pages[611] = "[page 612 of 900]\nA race condition between check and use lets two requests spend the same balance."
    monkeypatch.setattr(docs, "text", lambda p: opened.append(p) or "\n\n".join(pages))
    r = t.read("book.pdf", find="race condition between check and use")
    assert r.startswith("[page 612]") and "same balance" in r and len(r) < 6000
    assert "no passage fits" in t.read("book.pdf", find="zebra") and len(opened) == 1   # unpacked only once
    assert "page 1 of 900" in t.read("book.pdf")


def test_the_window_shows_what_muse_would_answer_now(w, tmp_path, monkeypatch):
    monkeypatch.setattr(eng, "V26", True); look = dict(n=1000, line="**998**", sure=.97, same=0, read=41, ms=500)

    def long_thought(messages):
        a = w.a.sessions[sid].agent; assert a.reader == eng.LANES - 1 == 2
        a.on("think", "Let me see."); a.on("peek", look); a.on("think", " Still 998."); a.on("peek", {**look, "n": 1750, "same": 1})
        Fake.ended = False
        s = w.get(f"session?id={sid}"); assert s["events"][-1]["open"] and [l["same"] for l in s["events"][-1]["looks"]] == [0, 1]
        assert w.post("enough", id=sid) == {"ended": True} and Fake.ended
        return "It is 998."
    sid = w.post("new", folder=str(tmp_path))["id"]; Fake.script[:] = [long_thought]
    w.post("send", id=sid, text="How many?", files=[]); s = w.finished(sid)
    thought = next(e for e in s["events"] if e["k"] == "think")
    assert thought["text"].startswith("Let me see. Still 998.") and len(thought["looks"]) == 2 and [e["text"] for e in s["events"] if e["k"] == "text"] == ["It is 998."]



def test_a_confirmed_answer_stands_whole_in_the_window_and_on_the_phone(w, tmp_path, monkeypatch):
    import agent
    monkeypatch.setattr(agent.Agent, "doubts", lambda self, answer, unsure, round_: None if round_ or self.hurry else "You were not sure about the name.")
    sid = w.post("new", folder=str(tmp_path))["id"]; Fake.script[:] = ["Anna Keller built it.", "FINE https://x.example/k"]
    w.post("send", id=sid, text="Who built the bridge?", files=[]); s = w.finished(sid); whole = "Anna Keller built it.\n\nLooked up: https://x.example/k"
    assert [e["text"] for e in s["events"] if e["k"] == "text"] == ["Anna Keller built it.", whole] and w.a.remote.result(w.a.sessions[sid]) == whole

    def pressed(messages):
        w.post("enough", id=sid); return "Anna Keller."
    n = len(Fake.seen); Fake.script[:] = [pressed]; w.post("send", id=sid, text="Again, who?", files=[])
    w.until(sid, lambda s: s["status"]["state"] == "idle" and s["events"][-1]["k"] == "done" and len(Fake.seen) > n)
    assert len(Fake.seen) == n + 1      # "Answer now" means now: no second look

def test_no_looks_with_an_engine_that_would_read_everything_again(w, tmp_path, monkeypatch):
    monkeypatch.setattr(eng, "V26", False); seen = []; sid = w.post("new", folder=str(tmp_path))["id"]; Fake.script[:] = [lambda messages: seen.append(w.a.sessions[sid].agent.reader) or "Done."]
    w.post("send", id=sid, text="How many?", files=[]); w.finished(sid); assert seen == [0]
