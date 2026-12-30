"""The engine link, tool servers, screen, and what happens when something breaks. No model needed."""
import json, os, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import engine as eng
import extra as ex
import muse
import tools as tl
from agent import Agent
from job import program
from test_harness import Fake, agent, t  # noqa: F401


# ---- tools ----
def test_backslashes_survive(t):
    want = r"P = 'C:\\new\\temp'" + "\n" + r"import re; re.sub(r'\\d', '\n', '')" + "\n"
    t.run("bash", {"command": f"cat > a.py <<'E'\n{want}E"})
    assert (t.root / "a.py").read_text() == want
    assert t.run("bash", {"command": r"""python -c "print(r'a\\b')" """})[0] == r"a\\b".replace(r"\\", "\\")  # inside "..." Bash itself makes one of two
    out, _ = t.run("bash", {"command": r"export W='x\\y'", })
    assert t.run("bash", {"command": 'printf "%s" "$W"'})[0] == r"x\\y"
    assert r"q\\q" in t.run("bash", {"command": r"echo 'q\\q'", "background": True})[0]


def test_path_change_in_the_first_command_is_kept(t):
    (t.root / "bin").mkdir()
    (t.root / "bin/hello").write_text("#!/bin/sh\necho hi there\n", newline="\n")
    assert t.run("bash", {"command": 'export PATH="$PWD/bin:$PATH"'})[1]
    assert t.run("bash", {"command": "hello"})[0] == "hi there"
    t.run("bash", {"command": 'export PATH="/nowhere:$PATH"'})
    assert t.run("bash", {"command": "echo $PATH; hello"})[0].startswith("/nowhere")


def test_background_after_a_failure_counts_as_started(t):
    assert not t.run("bash", {"command": "exit 4"})[1]
    assert t.run("bash", {"command": "sleep 20", "background": True})[1]
    assert not t.run("bash", {"command": "exit 4", "background": True})[1]


@pytest.mark.parametrize("raw,old,new,want", [
    (b"a\x81b\nold\n", "old", "new", b"a\x81b\nnew\n"),
    ("caf\xe9;1\r\nold;2\r\n".encode("cp1252"), "old", "new", "caf\xe9;1\r\nnew;2\r\n".encode("cp1252")),
    (b"one\r\ntwo\nthree\r\nfour\n", "two", "2", b"one\r\n2\nthree\r\nfour\n"),
    (b"one\r\ntwo\r\nthree\r\n", "two", "2\n2b", b"one\r\n2\r\n2b\r\nthree\r\n"),
    (b"\xef\xbb\xbf{\"a\": 1}", "1", "2", b"\xef\xbb\xbf{\"a\": 2}"),
    ("x = old\n".encode("utf-16"), "old", "new", "x = new\n".encode("utf-16")),
    (b"aXa\naXa\n", "X", "XX", b"aXXa\naXXa\n"),
])
def test_edit_leaves_the_rest_alone(t, raw, old, new, want):
    f = t.root / "f.json"
    f.write_bytes(raw)
    out, ok = t.run("edit", {"path": "f.json", "old": old, "new": new, "all": True})
    assert ok and f.read_bytes() == want
    assert t.undo() and f.read_bytes() == raw
    if raw.startswith(b"\xef"):
        assert "syntax" not in out


def test_edit_says_when_a_character_does_not_fit(t):
    (t.root / "f.txt").write_bytes("caf\xe9 old".encode("cp1252"))
    out, ok = t.run("edit", {"path": "f.txt", "old": "old", "new": "→"})
    assert not ok and "cp1252" in out and (t.root / "f.txt").read_bytes() == b"caf\xe9 old"


def test_undo_keeps_later_work(t):
    t.run("write", {"path": "n.txt", "content": "muse"})
    (t.root / "n.txt").write_text("muse and my own text")
    said = t.undo()
    assert not (t.root / "n.txt").exists() and Path(said.split("kept in ")[1]).read_text() == "muse and my own text"


def test_looking_is_not_testing(t):
    for cmd, left in (("ls && cat out.py", ["out.py"]), ("git diff | head", ["out.py"]), ("cat > x <<'E'\npython\nE", ["out.py"]), ("cd . && python out.py", []), ("./run.sh || true", [])):
        t.unchecked = ["out.py"]
        t.run("bash", {"command": cmd + "\ntrue"})
        assert t.unchecked == left, cmd
    t.unchecked = ["report.csv"]
    t.run("bash", {"command": "head report.csv; true"})
    assert t.unchecked == []


def test_no_ok_after_stop(t):
    t.ask = lambda *_: True
    t.stop.set()
    out, ok = t.run("write", {"path": "../y.txt", "content": "x"})
    assert not ok and not (t.root.parent / "y.txt").exists()


def test_programs_never_come_from_the_current_folder(tmp_path, monkeypatch):
    (tmp_path / "lms.bat").write_text("echo bad")
    (tmp_path / "node.exe").write_text("bad")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", f".;;{os.environ['PATH']}")
    monkeypatch.delenv("NoDefaultCurrentDirectoryInExePath", raising=False)
    for name in ("lms", "node"):
        assert not program(name) or Path(program(name)).parent != tmp_path


# ---- the loop ----
def valid(messages):
    """Each tool call is followed by its results, as the engine demands."""
    open_ = []
    for m in messages:
        if m["role"] == "tool":
            open_.remove(m["tool_call_id"])
        else:
            assert not open_, open_
            open_ = [c["id"] for c in m.get("tool_calls") or []]
    return not open_


def test_shortening_keeps_the_current_task(t):
    a, e = agent(t, "Hello.", *[[("bash", {"command": f"echo {i}"})] for i in range(5)], "NOTES-1", *[[("bash", {"command": f"echo {i}"})] for i in range(5, 9)], "NOTES-2", "end", context=1000)
    old, full = e.chat, {6, 11}

    def chat(*args, **k):
        r = old(*args, **k)
        r["timings"]["cache_n"] = 900 if len(e.seen) in full else 0
        return r
    e.chat = chat
    a.ask("FIRST TASK")
    r = a.ask("SECOND TASK")
    start = e.seen[-1][1]["content"]
    assert r["shortened"] == 2 and r["answer"] == "end"
    assert "SECOND TASK" in start and "FIRST TASK" not in start and "NOTES-2" in start and "NOTES-1" not in start and "work folder" in start
    assert all(valid(m) for m in e.seen)


def test_shortening_keeps_little_when_the_context_is_small(t):
    a, e = agent(t, *[[("bash", {"command": f"echo {i}{'x' * 900}"})] for i in range(12)], "NOTES", "end", context=4000)
    old = e.chat

    def chat(*args, **k):
        r = old(*args, **k)
        r["timings"]["cache_n"] = 3900 if len(e.seen) == 12 else 0
        return r
    e.chat = chat
    r = a.ask("a job")
    assert r["shortened"] == 1 and r["answer"] == "end"
    assert 2 < len(e.seen[-1]) and sum(len(json.dumps(m)) for m in e.seen[-1][2:]) <= 4000 and valid(e.seen[-1])


def test_a_chat_longer_than_the_engine_now_allows_is_shortened_without_notes(t):
    a, e = agent(t, *[[("bash", {"command": f"echo {i}"})] for i in range(4)], "end", context=32768)
    a.used, a.messages = 100000, a.messages + [{"role": "user", "content": "old"}, *[{"role": r, "content": "x"} for r in ("assistant", "user") * 4]]
    r = a.ask("a job")
    assert r["shortened"] == 1 and len(e.seen) == 5 and "a job" in e.seen[0][1]["content"]


def test_no_room_even_for_the_notes(t):
    a, e = agent(t, *[[("bash", {"command": f"echo {i}"})] for i in range(4)], "end", context=32768)
    a.used, a.messages = 32000, a.messages + [{"role": r, "content": "x"} for r in ("user", "assistant") * 4]
    old = e.chat

    def chat(messages, *args, **k):
        if len(messages) > 9 and not e.seen:
            raise eng.EngineError('engine error 400: {"error":{"message":"the request exceeds the available context size"}}')
        return old(messages, *args, **k)
    e.chat = chat
    r = a.ask("a job")
    assert r["shortened"] == 1 and r["answer"] == "end" and "a job" in e.seen[0][1]["content"] and valid(e.seen[-1])


def test_a_long_context_is_used_almost_to_the_end(t):
    for context, used, shortened in ((32768, 23000, 0), (32768, 24000, 1), (262144, 237000, 0), (262144, 239000, 1)):
        a, e = agent(t, "NOTES", "end", "end", context=context)
        a.used, a.messages = used, a.messages + [{"role": r, "content": "x"} for r in ("user", "assistant") * 4]
        assert a.ask("a job")["shortened"] == shortened, (context, used)


def test_too_long_for_the_engine_is_shortened(t):
    a, e = agent(t, [("bash", {"command": "echo 1"})], "end")
    old, broke = e.chat, []

    def chat(messages, *args, **k):
        if len(messages) == 4 and not broke:
            broke.append(1)
            raise eng.EngineError('engine error 400: {"error":{"code":400,"message":"the request exceeds the available context size, try increasing it","type":"exceed_context_size_error"}}')
        return old(messages, *args, **k)
    e.chat = chat
    r = a.ask("a job")
    assert r["answer"] == "end" and r["shortened"] == 1 and "a job" in e.seen[-1][1]["content"]


def test_history_is_repaired_after_a_crash(t):
    a, e = agent(t, [("bash", {"command": "echo 1"}), ("read", {"path": "."})], "fine")
    real = a.run_calls
    a.run_calls = lambda calls: 1 / 0
    with pytest.raises(ZeroDivisionError):
        a.ask("x")
    a.run_calls = real
    assert a.ask("go on")["answer"] == "fine" and valid(e.seen[-1])


def test_stop_in_the_middle_leaves_a_valid_history(t):
    a, e = agent(t, [("bash", {"command": "sleep 20"}), ("bash", {"command": "echo never"})], "fine")
    threading.Timer(1, a.stop.set).start()
    s = time.time()
    assert a.ask("x")["how"] == "stopped" and time.time() - s < 5
    assert a.ask("go on")["answer"] == "fine" and valid(e.seen[-1])


def test_half_characters_do_not_break_the_request(t):
    a, e = agent(t, [("use_tool", {"name": "x.y", "arguments": {}})], "ok")
    t.run = lambda *_: ("smile \ud83d end", True)
    a.ask("x")
    json.dumps(e.seen[-1], ensure_ascii=False).encode("utf-8")


# ---- engine link ----
class Web(BaseHTTPRequestHandler):
    def log_message(self, *_): pass

    def do_GET(self):
        self.send_response(self.server.health.pop(0) if len(self.server.health) > 1 else self.server.health[0]); self.end_headers()
        if self.path == "/props":
            self.wfile.write(json.dumps(self.server.props).encode())

    def do_POST(self):
        self.server.body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        code, chunks, wait = self.server.reply
        self.send_response(code); self.end_headers()
        try:
            for c in chunks:
                self.wfile.write(c if isinstance(c, bytes) else f"data: {json.dumps(c)}\n\n".encode()); self.wfile.flush()
                time.sleep(wait)
        except OSError:
            self.server.dropped = True


@pytest.fixture
def web():
    s = ThreadingHTTPServer(("127.0.0.1", 0), Web)
    s.health, s.reply, s.dropped, s.props = [200], (200, [], 0), False, {}
    threading.Thread(target=s.serve_forever, daemon=True).start()
    s.engine = eng.Engine(s.server_port)
    yield s
    s.shutdown(); s.server_close()


def delta(**k):
    return {"choices": [{"delta": k}]}


def test_stream_is_put_together(web):
    web.reply = (200, [delta(reasoning_content="hm "), delta(reasoning_content="ok"), delta(content="Hé"), delta(content="llo"),
                       delta(tool_calls=[{"index": 0, "id": "a", "function": {"name": "bash", "arguments": "{\"com"}}]), delta(tool_calls=[{"index": 0, "function": {"arguments": "mand\":1}"}}]),
                       delta(tool_calls=[{"index": 1, "id": "b", "function": {"name": "read", "arguments": "{}"}}]),
                       {"choices": [{"delta": {}, "finish_reason": "tool_calls"}], "timings": {"predicted_n": 7}}, b"data: [DONE]\n\n"], 0)
    heard = []
    r = web.engine.chat([{"role": "user", "content": "x"}], [tl.BASH], on=lambda k, s: heard.append((k, s)))
    m = r["message"]
    assert m["content"] == "Héllo" and m["reasoning_content"] == "hm ok" and r["finish"] == "tool_calls" and r["timings"]["predicted_n"] == 7
    assert [(c["id"], c["function"]["name"], c["function"]["arguments"]) for c in m["tool_calls"]] == [("a", "bash", '{"command":1}'), ("b", "read", "{}")]
    assert ("think", "ok") in heard and ("text", "llo") in heard and web.body["cache_prompt"] and web.body["id_slot"] == 0


def test_engine_errors_are_reported(web):
    web.reply = (400, [b"exceed_context_size_error"], 0)
    with pytest.raises(eng.EngineError, match="400.*exceed_context"):
        web.engine.chat([])
    web.reply = (200, [delta(content="a"), {"error": {"message": "boom"}}], 0)
    with pytest.raises(eng.EngineError, match="boom"):
        web.engine.chat([])
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
    with pytest.raises(eng.EngineError, match="lost the engine"):
        eng.Engine(free).chat([])


def test_stop_ends_the_stream(web):
    web.reply = (200, [delta(content="word ")] * 200, 0.05)
    stop = threading.Event()
    threading.Timer(0.5, stop.set).start()
    s = time.time()
    r = web.engine.chat([], stop=stop)
    assert r["finish"] == "stopped" and r["message"]["content"].startswith("word word") and time.time() - s < 2


def test_stop_works_while_muse_still_reads(web):
    web.reply = (200, [b": wait\n\n", b""], 8)  # nothing arrives for a long time
    stop = threading.Event()
    threading.Timer(0.5, stop.set).start()
    s = time.time()
    assert web.engine.chat([], stop=stop)["finish"] == "stopped" and time.time() - s < 2


def test_a_second_window_waits_for_the_first(web, monkeypatch):
    web.health = [503, 503, 200]
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: pytest.fail("started a second engine"))
    assert web.engine.up() > 0


def memory(monkeypatch, limit, used, free, fixed=0, added=False):
    monkeypatch.setattr(eng, "ADDED", added)
    for name, value in (("graphics_limit", limit), ("graphics_used", used), ("memory_free", free)):
        monkeypatch.setattr(eng, name, lambda value=value: value)
    monkeypatch.setattr(eng, "FIXED", fixed); monkeypatch.setattr(eng, "CTX", fixed or 32768); monkeypatch.setattr(eng, "LANES", 1)


def test_the_longest_conversation_that_fits(monkeypatch):
    for limit, used, free, longest in ((18.08, 1.25, 22.3, 32768), (18.08, 0.9, 22.3, 65536), (22, 1.3, 22.3, 262144), (22, 1.3, 21, 131072), (22, 1.3, 16, 32768), (0, 1, 21, 32768), (22, None, 21, 32768), (22, 1, None, 32768)):
        memory(monkeypatch, limit, used, free)
        assert eng.longest_that_fits(4, used) == longest, (limit, used, free)
    memory(monkeypatch, 18.08, 1.25, 21.3, fixed=98304)
    assert eng.longest_that_fits(4, 1.25) == 98304  # MUSE_CTX decides, and the check of the lanes says no
    with pytest.raises(eng.EngineError, match="Close some programs"):
        eng.lanes_that_fit(4, 1.25)


def test_longer_conversations_stay_under_the_limit(monkeypatch):
    for limit in (18.08, 20, 22, 25):
        for used in [x / 20 for x in range(0, 22)]:
            for free, added in ((16, False), (19, limit > 19), (21.3, False), (30, limit > 19)):  # with the add-on the old limit of 18.08 is too tight
                memory(monkeypatch, limit, used, free, added=added)
                eng.CTX = eng.longest_that_fits(4, used)
                n = eng.lanes_that_fit(4, used)
                assert used + eng.need(n) <= limit - eng.RESERVE and (eng.CTX == 32768 or eng.need(2) <= free - eng.RESERVE_NORMAL)


def test_length_of_an_engine_that_already_runs(web, monkeypatch):
    memory(monkeypatch, 22, 1, 21); monkeypatch.setattr(eng, "LANES", 4)
    web.props = {"total_slots": 2, "default_generation_settings": {"n_ctx": 131072 + 8192}}
    web.engine.up()
    assert (eng.LANES, eng.CTX) == (2, 131072) and not web.engine.asleep()
    web.props["is_sleeping"] = True
    assert web.engine.asleep()


def test_a_crash_at_the_start_is_tried_once_more(tmp_path, monkeypatch):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
    real, starts = subprocess.Popen, []
    monkeypatch.setattr(eng, "HOME", tmp_path)
    monkeypatch.setattr(eng, "EXE", Path(sys.executable))
    monkeypatch.setattr(eng, "loaded_in_lmstudio", lambda: False)
    memory(monkeypatch, 22, 1.0, 26); monkeypatch.setattr(eng, "LANES", 4)
    monkeypatch.setattr(subprocess, "Popen", lambda args, **k: starts.append((args[args.index("--parallel") + 1], args[args.index("--ctx-size") + 1])) or real([sys.executable, "-c", "print('driver abort')"], **k))
    with pytest.raises(eng.EngineError, match="stopped while starting"):
        eng.Engine(free).up()
    assert starts == [("4", str(262144 + 8192)), ("1", "32768")] and "driver abort" in (tmp_path / "engine.log").read_text()


def test_the_engine_never_fills_graphics_memory(monkeypatch):
    memory(monkeypatch, 18.08, 0, 21)
    for wanted in (1, 2, 4, 8):
        for used in [x / 20 for x in range(0, 60)]:
            try:
                n = eng.lanes_that_fit(wanted, used)
            except eng.EngineError as e:
                assert "Close some programs" in str(e) and used > 1.1
            else:
                assert 1 <= n <= wanted and used + eng.need(n) <= 18.08 - eng.RESERVE
    assert eng.lanes_that_fit(4, None) == 1


def test_no_start_when_memory_is_tight(tmp_path, monkeypatch):
    monkeypatch.setattr(eng, "HOME", tmp_path); monkeypatch.setattr(eng, "EXE", Path(sys.executable)); monkeypatch.setattr(eng, "loaded_in_lmstudio", lambda: False)
    memory(monkeypatch, 18.08, 2.5, 21)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: pytest.fail("started anyway"))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        free = s.getsockname()[1]
    with pytest.raises(eng.EngineError, match="could freeze the screen"):
        eng.Engine(free).up()


@pytest.mark.parametrize("added", [True, False])
def test_with_an_add_on_the_lane_learns_of_it_before_a_chat_comes_back(monkeypatch, added):
    """Otherwise a fresh engine throws the restored chat away and reads everything again."""
    e, asked = eng.Engine(lane=2), []
    monkeypatch.setattr(eng, "ADDED", added)
    monkeypatch.setattr(e, "request", lambda how, path, body=None, timeout=0: (asked.append((path, body.get("id_slot"))), (200, "{}"))[1])
    assert e.slot("restore", "a.bin") and e.slot("save", "a.bin")
    assert asked == [("/completion", 2)] * added + [("/slots/2?action=restore", None), ("/slots/2?action=save", None)]


def test_only_my_own_engine_is_stopped(web, tmp_path, monkeypatch):
    monkeypatch.setattr(eng, "HOME", tmp_path)
    assert web.engine.owner() == str(os.getpid())
    assert web.engine.down() is False
    (tmp_path / "engine.pid").write_text("4")  # some other program
    assert web.engine.down() is False


# ---- tool servers ----
SERVER = '''
import json, sys, time
mode = sys.argv[1]
if mode == "silent": time.sleep(60)
for l in sys.stdin:
    m = json.loads(l)
    if "id" not in m: continue
    if m["method"] == "initialize": r = {"capabilities": {}}
    elif m["method"] == "tools/list": r = {"tools": [{"name": "add_numbers", "description": "Adds two numbers", "inputSchema": {"properties": {"a": {"type": "integer"}}, "required": ["a"]}}]}
    else:
        if m["params"]["name"] == "slow": time.sleep(60)
        r = {"content": [{"type": "text", "text": "got " + json.dumps(m["params"]["arguments"])}]}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
'''


@pytest.fixture
def servers(tmp_path, monkeypatch):
    (tmp_path / "s.py").write_text(SERVER)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "mynpx.cmd").write_text(f'@"{sys.executable}" "{tmp_path / "s.py"}" %*\n')  # npx is such a file on Windows
    monkeypatch.setenv("PATH", f"{bin_};{os.environ['PATH']}")
    monkeypatch.setattr(ex, "START", 2)

    def make(**modes):
        (tmp_path / "mcp.json").write_text(json.dumps({"mcpServers": {k: {"command": c, "args": [a]} for k, (c, a) in modes.items()}}))
        x = ex.Extra(tmp_path / "mcp.json", tmp_path / "cache.json")
        made.append(x)
        return x
    made = []
    yield make
    for x in made:
        x.close()


def test_tool_server_started_through_a_cmd_file(servers):
    x = servers(calc=("mynpx", "ok"))
    assert "calc.add_numbers(a: integer)" in x.find("add numbers")
    assert x.call("calc.add_numbers", {"a": 2}) == 'got {"a": 2}'
    p = x.running["calc"].job
    assert p.active() >= 2
    x.close()
    time.sleep(0.2)
    assert p.active() == 0 and p.p.poll() is not None


def test_broken_tool_servers_are_named_and_not_retried(servers):
    x = servers(calc=("mynpx", "ok"), dead=("mynpx", "silent"), none=("no_such_program", ""))
    out = x.find("add numbers")
    assert "calc.add_numbers" in out and "[dead does not work" in out and "none does not work: no_such_program is not installed" in out
    s = time.time()
    x.find("add numbers")
    assert time.time() - s < 0.5 and "dead" not in x.running and not x.cache.exists()


def test_a_slow_tool_can_be_stopped(servers):
    x = servers(calc=("mynpx", "ok"))
    stop = threading.Event()
    threading.Timer(0.5, stop.set).start()
    s = time.time()
    with pytest.raises(RuntimeError, match="stopped by the user"):
        x.call("calc.slow", {}, stop)
    assert time.time() - s < 3


# ---- screen ----
@pytest.mark.parametrize("typed,ok", [("y", True), ("YES ", True), ("a", True), ("always", True), ("", False), ("n", False), ("abort", False), ("absolutely not", False), ("a no", False), ("yes but no", False)])
def test_only_a_clear_yes_counts(typed, ok, monkeypatch):
    s = muse.Screen()
    monkeypatch.setattr("builtins.input", lambda *_: typed)
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False, raising=False)
    assert s.ask("deletes files", "rm x") is ok
    assert bool(s.always) == (typed in ("a", "always"))


def test_the_whole_command_is_shown(monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda *_: "n")
    muse.Screen().ask("x", "echo " + "a" * 3000 + "\nrm -rf /c/data\x1b[2K\rls")
    out = capsys.readouterr().out
    assert "rm -rf /c/data" in out and "\x1b[2K" not in out and "\\x1b" in out and "\\r" in out


def test_no_screen_means_no(monkeypatch):
    assert muse.Screen(interactive=False).ask("x", "y") is False
    monkeypatch.setattr("builtins.input", lambda *_: (_ for _ in ()).throw(EOFError()))
    assert muse.Screen().ask("x", "y") is False


# ---- lessons between sessions ----
def lessons(tmp_path):
    from lessons import Lessons
    (tmp_path / "w").mkdir(exist_ok=True)
    return Lessons(tmp_path / "w", tmp_path / "home")


def test_lessons_keep_what_worked_instead(tmp_path):
    a = lessons(tmp_path)
    a.saw("python tols/run.py --all", False, "python: can't open file 'tols/run.py': [Errno 2] No such file or directory")
    a.saw("python tools/run.py --all", True, "done")
    b = lessons(tmp_path)
    assert b.fixed == [["python tols/run.py --all", "python tools/run.py --all"]] and "did not work" in b.text()
    b.saw("python tols/run.py --all", True, "done")  # the file is there now
    assert lessons(tmp_path).fixed == []


def test_lessons_from_chained_commands(tmp_path):
    a = lessons(tmp_path)
    a.saw("pytst -q; echo EXIT:$?\npwd; ls -la", True, "out/1.sh: line 3: pytst: command not found\nEXIT:127\n/tmp/x")
    a.saw("which python; python -m pytest -q 2>&1 | head -n 100; ls", True, "/c/python\n1 failed, 2 passed in 0.1s")
    a.saw("cat notes.txt", True, "bash: rg: command not found")  # only a text that mentions it
    b = lessons(tmp_path)
    assert b.missing == ["pytst"] and b.tests == ["python -m pytest -q"]
    assert b.text() == "[From earlier sessions in this folder: tests ran with `python -m pytest -q`; not available: pytst.]"
    b.saw("pytst -q", True, "3 passed")
    assert lessons(tmp_path).missing == []
    b.forget()
    assert lessons(tmp_path).text() == ""


@pytest.mark.parametrize("bad,out,good", [
    ("python -m pytest -q", "1 failed, 2 passed", "python -m pytest -q -x"),  # the code was wrong, not the command
    ("python a.py --token abc", "error: unrecognized arguments", "python b.py --token abc"),
    ("cat .env.local", "No such file or directory", "cat .env"),
    ("git push orign main", "No such file or directory", "git push origin main"),
    ("curl https://u:pw@a.example/x", "command not found", "curl https://u:pw@a.example/xy")])
def test_lessons_leave_out_what_does_not_belong(tmp_path, bad, out, good):
    a = lessons(tmp_path)
    a.saw(bad, False, out)
    a.saw(good, True, "fine")
    assert a.fixed == []


def test_broken_lessons_file_is_ignored(tmp_path):
    a = lessons(tmp_path)
    a.file.parent.mkdir(parents=True)
    for text in ("{", "[]", '{"fixed": 3, "tests": [], "missing": []}', '{"fixed": [["a"]], "tests": [], "missing": []}'):
        a.file.write_text(text)
        assert lessons(tmp_path).text() == ""


def test_lessons_reach_the_next_session(t, tmp_path):
    from lessons import Lessons
    a, _ = agent(t, [("bash", {"command": "python helo.py"})], [("bash", {"command": "python hello.py"})], "It prints hi.", "It prints hi.", "It prints hi.", lessons=Lessons(t.root, tmp_path / "home"))
    (t.root / "hello.py").write_text("print('hi')")
    a.ask("Run the program")
    b, e = agent(t, "Hi.", lessons=Lessons(t.root, tmp_path / "home"))
    b.ask("Hello")
    assert "`python helo.py` did not work, `python hello.py` did" in e.seen[0][1]["content"]


def test_one_long_line_does_not_hide_the_rest(t):
    out, ok = t.run("bash", {"command": "python -c \"print('start'); print('x' * 9000); [print('line', i) for i in range(20)]\""})
    assert ok and "start" in out and "line 0\n" in out and "line 19" in out and len(out) < 1200
    assert "x" * 9000 in open(out.split("everything is in ")[1].rstrip("]"), encoding="utf-8").read()
