"""The mind reader beside a running thought. A small web server stands in for the engine."""
import json, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
import engine as eng
import peek as P

START = "<|start|>system<|message|>Be Muse.<|eot|><|start|>user<|message|>How many?<|eot|><|start|>assistant"


@pytest.fixture
def server():
    class H(BaseHTTPRequestHandler):
        got, wait, says = [], 0, None

        def log_message(self, *_):
            pass

        def do_POST(self):
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            H.got.append((self.path, d))
            if self.path == "/completion":
                time.sleep(H.wait)
                words = H.says(d["prompt"])
                out = {"content": "".join(w for w, _ in words), "completion_probabilities": [{"token": w, "logprob": p} for w, p in words], "timings": {"prompt_n": 41, "prompt_ms": 200.0, "predicted_ms": 300.0}}
            else:
                out = {"prompt": START} if self.path == "/apply-template" else {"success": True}
            raw = json.dumps(out).encode()
            try:
                self.send_response(200); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
            except OSError:
                H.got.append(("gone", None))
    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    H.port = s.server_port
    yield H
    s.shutdown()


def until(test):
    end = time.time() + 5
    while not test():
        assert time.time() < end, "never happened"
        time.sleep(0.01)


def reader(server, on, **k):
    return P.Peek(eng.Engine(server.port), 1, [{"role": "user", "content": "How many?"}], [], "xhigh", on, **k)


def test_a_long_thought_is_read_beside_itself(server):
    server.says = lambda prompt: [[" **", -.1], ["99", -.05], ["8", -.05], ["**", -.2]] if prompt.count("w ") >= 175 else [[" **", -.1], ["112", -1.2], ["**", 0.]]
    seen = []; p = reader(server, lambda kind, d: seen.append((kind, d)), first=100, every=75)
    for i in range(99): p.heard("think", "w ")
    assert not server.got                                          # short thoughts cost nothing
    for n in (100, 175, 250):
        while len(p.parts) < n: p.heard("think", "w ")
        until(lambda: len(p.looks) == (n - 25) // 75 and not p.busy)
    assert [k for k, _ in seen].count("think") == 250              # the thought itself passes unchanged
    looks = [d for k, d in seen if k == "peek"]
    assert [(l["n"], l["line"], l["sure"], l["same"]) for l in looks] == [(100, "**112**", .301, 0), (175, "**998**", .905, 0), (250, "**998**", .905, 1)]
    asked = [d for path, d in server.got if path == "/completion"]
    assert asked[0]["prompt"] == START + " to=self<|message|>" + "w " * 100 + P.END and asked[0]["id_slot"] == 1 and asked[0]["n_probs"] == 1
    assert [path for path, _ in server.got].count("/apply-template") == 1
    p.heard("text", "It is 998."); p.close()
    assert server.got[-1][0] == "/slots/1?action=erase"
    p.look(); assert len(p.looks) == 3                             # nothing to look into any more


def test_the_end_of_the_thought_ends_a_look(server):
    server.says, server.wait = lambda prompt: [["7", 0.]], 1.0
    seen = []; p = reader(server, lambda kind, d: seen.append(kind), first=10)
    for i in range(12): p.heard("think", "w ")
    until(lambda: any(path == "/completion" for path, _ in server.got))
    t = time.time(); p.close()
    until(lambda: not p.busy)
    assert time.time() - t < .7 and "peek" not in seen


def test_a_broken_look_never_disturbs_the_thought(server):
    server.says = lambda prompt: 1 / 0
    seen = []; p = reader(server, lambda kind, d: seen.append(kind), first=10, every=10)
    for i in range(50): p.heard("think", "w "); time.sleep(.004)
    until(lambda: not p.busy)
    assert seen == ["think"] * 50 and [path for path, _ in server.got].count("/completion") == 1
    p.close()


def test_the_dial():
    one = lambda line, *words: P.chance(line, [list(w) for w in words])
    assert one(" The answer is 42.", (" The", -1), (" answer", -1), (" is", -1), (" 4", -.2), ("2", -.3), (".", -2)) == pytest.approx(.6065, abs=1e-3)
    assert one(" Paris", (" Par", -.1), ("is", -.1)) == pytest.approx(.8187, abs=1e-3)
    assert one(" Line 42 drops 3 rows, so the total is short.", (" Line", -.1)) is None   # two numbers: which one would the dial speak about?
    assert one(" The bug is in the date reader, which forgets the time zone when the hour is missing.", (" The", -.1)) is None
    assert P.alike("**998**", "The answer is 998.") and not P.alike("998", "999")
    assert P.alike("The bug is in parse_date: it drops the zone.", "The bug is in `parse_date`; it drops the zone") and not P.alike("Use a queue.", "Rewrite the loader first.")


def test_the_thought_can_be_ended(server):
    e = eng.Engine(server.port)
    assert not e.end_thought() and not server.got                  # nothing runs
    e.running = "chatcmpl-1"
    assert e.end_thought() and server.got == [("/v1/chat/completions/control", {"id": "chatcmpl-1", "action": "reasoning_end"})]
