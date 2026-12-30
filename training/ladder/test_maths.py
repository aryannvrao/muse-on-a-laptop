"""maths.py with a stand-in for vLLM: a thought knows the number from word 700 on; the server counts what it is asked."""
import http.server, json, math, sys, threading
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "one"), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import limit, maths


class Fake(http.server.BaseHTTPRequestHandler):
    busy, asked = [0.], []
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(f"# HELP\nvllm:num_requests_running{{engine=\"0\",model_name=\"muse\"}} {s.busy[0]}\nvllm:num_requests_waiting{{engine=\"0\",model_name=\"muse\"}} 0.0\nvllm:num_requests_waiting_by_reason{{engine=\"0\"}} 99.0\n".encode())
    def do_POST(s):
        b = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); s.asked.append((s.path, b))
        if s.path == "/tokenize": out = dict(tokens=[1, 2, 3] if "messages" in b else {"<|eot|>": [7], "<|eom|>": [8]}.get(b["prompt"], [8, 9] if "<|eom|>" in b["prompt"] else [5]))
        elif s.path == "/detokenize": out = dict(prompt=f"{len(b['tokens'])} words")
        else:
            n = len(b["prompt"]); u = dict(prompt_tokens=n, completion_tokens=5, prompt_tokens_details=dict(cached_tokens=n - 5)); knows = n > 700
            if b.get("logprobs"): t = ["99", "8", "}$"] if knows else ["1", "2", "}"]; out = dict(choices=[dict(logprobs=dict(tokens=t, token_logprobs=[-.01, -.02, -3.] if knows else [-1., -1., -1.]))], usage=u)
            else: m = b["max_tokens"]; end = n > 1400; ids = [4] * 200 + [8, 4, 4, 7] if end else [4] * m; out = dict(choices=[dict(token_ids=ids, text="", finish_reason="stop" if end else "length")], usage=u)
        s.send_response(200); s.end_headers(); s.wfile.write(json.dumps(out).encode())
    def log_message(s, *a): pass


def test_a_problem_from_question_to_line(tmp_path, monkeypatch, capsys):
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=h.serve_forever, daemon=True).start(); monkeypatch.setattr(maths.time, "sleep", lambda s: None); monkeypatch.setenv("MUSE_WHO", json.dumps(dict(model="app", level="xhigh", line="Think efficiently."))); f = tmp_path / "p.json"; f.write_text(json.dumps([dict(id=f"x/{k}", text="How many?", answer="998") for k in range(3)])); limit.TURN.clear()
    R = maths.main(h.server_address[1], 60, tmp_path / "o.jsonl", f); out = capsys.readouterr().out; h.shutdown(); assert "MATHS DONE: 3 of 3 started problems complete, late [], lost []" in out and len(R) == 3 and len((tmp_path / "o.jsonl").read_text().splitlines()) == 3
    t = R[0]["thoughts"][0]; assert t["over"] and t["n"] == 1700 and [x[0] for x in t["look"]] == [500, 1000, 1500, 1700] and [x[1] for x in t["look"]] == ["12", "998", "998", "998"] and t["look"][1][2] == round(math.exp(-.03), 4)
    W = [b for p, b in Fake.asked if p == "/v1/completions" and not b.get("logprobs")]; assert all(b["model"] == "app" and 8 not in b["prompt"] for b in W) and len({b["seed"] for b in W}) == len(W); q = next(b for p, b in Fake.asked if "messages" in b); assert q["messages"][0]["role"] == "system" and q["messages"][1]["content"].endswith("\\boxed{}.")


def test_it_waits_for_empty_lanes_and_starts_nothing_too_late(tmp_path, monkeypatch, capsys):
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=h.serve_forever, daemon=True).start(); naps = []; monkeypatch.setattr(maths.time, "sleep", lambda s: (naps.append(s), Fake.busy.__setitem__(0, 64. if len(naps) < 5 else 60.))); Fake.busy[0] = 64.; f = tmp_path / "p.json"; f.write_text(json.dumps([dict(id="x/1", text="?", answer="998")])); R = maths.main(h.server_address[1], 60, tmp_path / "o.jsonl", f); assert len(R) == 1 and naps.count(2) >= 4
    R = maths.main(h.server_address[1], 10, tmp_path / "p.jsonl", f); assert R == [] and "no new problem after 0" in capsys.readouterr().out; h.shutdown(); Fake.busy[0] = 0.


def test_number_in_the_box():
    assert maths.number(["40", "50", "}$"], [-.1, -.1, -5]) == ("4050", round(math.exp(-.2), 4)) and maths.number(["1", "{,", "}", "000", "}$."], [0, 0, 0, -.5, -9])[0] == "1000" and maths.number(["7}$"], [-.3]) == ("7", round(math.exp(-.3), 4)) and maths.number(["x", "}"], [0, 0]) == ("", 0.)


def test_a_lost_thought_takes_only_its_own_problem_along(tmp_path, monkeypatch, capsys):
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=h.serve_forever, daemon=True).start(); monkeypatch.setattr(maths.time, "sleep", lambda s: None); f = tmp_path / "p.json"; f.write_text(json.dumps([dict(id=f"x/{k}", text="?", answer="998") for k in range(3)])); real = maths.limit.post
    def shaky(port, path, body, seconds=600):
        if body.get("seed") == 101001: raise OSError("connection lost")
        return real(port, path, body, seconds)
    monkeypatch.setattr(maths.limit, "post", shaky); R = maths.main(h.server_address[1], 60, tmp_path / "o.jsonl", f); h.shutdown(); assert sorted(r["order"] for r in R) == [0, 2] and "late [], lost [1]" in capsys.readouterr().out
