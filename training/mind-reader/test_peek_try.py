"""peek_try.py against a stand-in engine that thinks 200 words a second."""
import json, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import peek_try as T
ended = threading.Event(); START = "<|start|>user<|message|>q<|eot|><|start|>assistant"


class H(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def out(s, d): raw = json.dumps(d).encode(); s.send_response(200); s.send_header("Content-Length", str(len(raw))); s.end_headers(); s.wfile.write(raw)
    def do_GET(s): s.out(dict(total_slots=2, default_generation_settings=dict(n_ctx=32768 + 8192), is_sleeping=False))
    def do_POST(s):
        d = json.loads(s.rfile.read(int(s.headers["Content-Length"])) or b"{}")
        if s.path == "/apply-template": return s.out(dict(prompt=START))
        if s.path == "/completion": n = len(re.findall(r"w\d+", d["prompt"])); time.sleep(.05); a = "16" if n > 700 else "17"; return s.out(dict(content=f" **{a}**", completion_probabilities=[dict(token=" **", logprob=-.1), dict(token=a, logprob=-.01), dict(token="**", logprob=0)], timings=dict(prompt_n=60, prompt_ms=30, predicted_ms=20)))
        if s.path.endswith("control"): ended.set(); return s.out(dict(success=True))
        if s.path != "/v1/chat/completions": return s.out({})
        s.send_response(200); s.end_headers(); ended.clear()
        send = lambda **delta: (s.wfile.write(f"data: {json.dumps(dict(id='c1', choices=[dict(delta=delta)], timings=dict(predicted_n=1)))}\n\n".encode()), s.wfile.flush())
        for i in range(1500):
            if ended.is_set(): send(reasoning_content=" I have thought long enough."); break
            send(reasoning_content=f"w{i} "); time.sleep(.001)
        send(content="There are 16."); s.wfile.write(b"data: [DONE]\n\n")


def test_the_whole_way(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(T.L, "busy", lambda: []); monkeypatch.setattr(T.L, "battery", lambda: 100); h = ThreadingHTTPServer(("127.0.0.1", T.E.PORT), H); threading.Thread(target=h.serve_forever, daemon=True).start(); T.main(str(tmp_path / "o.json")); h.shutdown(); h.server_close(); out = capsys.readouterr().out; print(out)
    assert "CHEAP: YES" in out and "SAME: YES" in out and "UNTOUCHED: YES" in out and "ANSWER NOW: YES" in out; d = json.load(open(tmp_path / "o.json")); assert [l["n"] for l in d["looks"]] == [400, 800, 1200] and [l["line"] for l in d["looks"]] == ["**17**", "**16**", "**16**"] and len(d["again"]) == 3 and d["again"][0]["n"] == 400


def test_the_cost_of_a_look():
    t, W = 0., []
    for i in range(100): t += .1 if not 50 <= i < 60 else .2; W.append((t, "think", "x"))
    v, lost = T.cost(W, [dict(began=W[49][0], at=W[59][0])]); assert abs(v - 10) < .1 and abs(lost[0] - 1.) < .15
