import http.server, json, sys, threading
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import limit
SPECIAL = {"<|eot|>": 1, "<|eom|>": 2, "<|start|>": 3, "<|message|>": 4}; ASKED = []


class Fake(http.server.BaseHTTPRequestHandler):
    """Thinks HARD[id] words (word 7), then answers. The first number of the prompt says which problem, the second which arm."""
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/tokenize":
            if "messages" in b: t = b["messages"][-1]["content"]; n = int(t.split("# P")[1].split("\n")[0]); r = dict(tokens=[1000 + n, 1 if len(b["messages"]) > 1 else 0, {"high": 50, "xhigh": 51}[b["chat_template_kwargs"]["reasoning_effort"]]])
            else:
                t, out = b["prompt"], []
                while t:
                    k = next((k for k in SPECIAL if t.startswith(k)), None); out.append(SPECIAL[k] if k else 9); t = t[len(k) if k else 1:]
                r = dict(tokens=out)
        else:
            p = b["prompt"]; n, arm, got = p[0] - 1000, p[1], p[3:]; ASKED.append((n, arm, len(got), b["max_tokens"], b["model"])); need = 1000 * n * (1 if arm else 2)      # the app's version thinks half as long
            if 9 in got: ids, text = [8, 1], "```cpp\n" + ("good" if n % 3 == 0 else "bad") + "\n```<|eot|>"      # stopped early: only every third is right
            else:
                think = min(max(0, need - len(got)), b["max_tokens"]); ids, text = [7] * think, "x" * think if n < 30 or got else "x" * 4000 + "\n\nThus solution solved.\n\n" + "x" * think
                if think < b["max_tokens"]: ids, text = ids + [2, 3, 5, 4, 8, 1], text + "<|eom|><|start|>assistant to=user<|message|>```cpp\ngood\n```<|eot|>"
            r = dict(choices=[dict(token_ids=ids, text=text, finish_reason="stop" if ids and ids[-1] == 1 else "length")])
        d = json.dumps(r).encode(); self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)


def test_whole_run(tmp_path, capsys):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=s.serve_forever, daemon=True).start(); (tmp_path / "tests").mkdir()
    P = [dict(id=f"{n}/A", rating=2000, title=f"P{n}", description="d", input_format="", output_format="", note="", time_limit=1, memory_limit=256, examples=[]) for n in range(1, 25)] + [dict(id="99/A", rating=3200, title="P99", description="", input_format="", output_format="", note="", time_limit=1, memory_limit=1, examples=[])]
    (tmp_path / "tasks.json").write_text(json.dumps(P)); [(tmp_path / "tests" / f"{n}-A.json").write_text("[]") for n in range(1, 25)]
    out = limit.main(tmp_path, s.server_port, 40, 5, tmp_path / "o.jsonl", judge=lambda t, x, c: ("solved" if c and "good" in c else "wrong", "", 1), prove=lambda: None); s.shutdown(); R = [json.loads(l) for l in open(tmp_path / "o.jsonl")]
    V = {(r["id"], r["arm"]): r for r in R}; assert not any(r["id"] == "99/A" for r in R)
    assert V["11/A", "plain"]["cls"] == "solved" and V["11/A", "plain"]["thought"] == 22000 and V["13/A", "plain"]["end"] == "cut off" and V["23/A", "app"]["cls"] == "solved" and V["24/A", "app"]["end"] == "cut off"
    assert ("11/A", "app-12k") not in V and V["15/A", "app-12k"]["cls"] == "solved" and V["16/A", "app-12k"]["cls"] == "wrong" and V["16/A", "app-12k"]["tokens"] == 12002
    stops = [a for a in ASKED if a[3] == limit.REST]; assert len(stops) == 13 and all(a[4] == "app" and a[2] == limit.CAP + len(limit.TURN) for a in stops)
    m = out["app", "app-12k"]; assert abs(m[0] - 100 * 7 / 24) < 1e-6 and m[3] > .9 and "RAISE THE LIMIT" in capsys.readouterr().out


def test_no_late_start(tmp_path):
    (tmp_path / "tasks.json").write_text(json.dumps([dict(id="1/A", rating=2000)])); s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=s.serve_forever, daemon=True).start()
    assert limit.main(tmp_path, s.server_port, 20, 5, tmp_path / "o.jsonl", prove=lambda: None) is None and not (tmp_path / "o.jsonl").exists(); s.shutdown()


def test_clock_and_answer():
    assert limit.answer("a to=self<|message|>x<|eom|><|start|>assistant to=user<|message|>hello<|eot|>") == "hello" and limit.answer("thinking only") == ""
    R = [dict(id=str(i), rating=2000, arm=a, cls="open" if i < 3 else "solved", tokens=9000, thought=8000, end="time is up" if i < 3 else "stop", why="") for i in range(10) for a in ("plain", "app")]; o = limit.report(R); assert o["app", "plain"][0] == 0


def test_say_prove_stop(capsys):
    say = lambda at, shown, cls="solved", cost=500: dict(arm="", cls=cls, kind="stands", at=at, cost=cost, shown=shown, tokens=at + cost, end="stop"); F = []
    for i in range(20):
        a = dict(cls="solved" if i < 14 else "wrong", tokens=9000, thought=8000, end="stop"); v = dict(plain=a, app=a); v["app-12k"] = a
        if i < 10: v |= dict(say1=say(2000, False, "wrong"), say2=say(3000, True))            # second place proven: 3000 + 2 x 500
        if i == 10: v |= dict(say1=say(3000, True, "wrong"))                                  # passes the examples only: lost
        if i == 14: v |= dict(say1=say(3000, True))                                           # newly solved
        if i == 15: v |= dict(say1=say(8500, True))                                           # after the end of the thought: does not count
        F.append(v)
    m, w, good = limit.prove_and_stop(F, lambda r: r["cls"] == "solved"); assert m == 0 and good and abs(w - (10 * 4000 + 2 * 3500 + 8 * 9000) / 180000) < 1e-9 and "ALIVE" in capsys.readouterr().out
    for v in F: [v.pop(k, None) for k in ("say1", "say2")]
    assert limit.prove_and_stop(F, lambda r: r["cls"] == "solved")[2] is False


def test_side_answers_in_a_whole_run(tmp_path, capsys):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=s.serve_forever, daemon=True).start(); (tmp_path / "tests").mkdir(); N = range(30, 36); ASKED.clear()
    (tmp_path / "tasks.json").write_text(json.dumps([dict(id=f"{n}/A", rating=2000, title=f"P{n}", description="d", input_format="", output_format="", note="", time_limit=1, memory_limit=256, examples=[dict(input="1", output="2")]) for n in N])); [(tmp_path / "tests" / f"{n}-A.json").write_text("[]") for n in N]
    out = limit.main(tmp_path, s.server_port, 40, 3, tmp_path / "o.jsonl", judge=lambda t, x, c: ("solved" if c and "good" in c else "wrong", "", 1), prove=lambda: None); s.shutdown(); R = [json.loads(l) for l in open(tmp_path / "o.jsonl")]; S = [r for r in R if r["arm"] == "say1"]
    assert len(S) == 6 and all(r["at"] == 4000 + len("\n\nThus solution solved.") and r["kind"] == "stands" and r["cost"] == 2 for r in S) and {r["id"] for r in S if r["shown"] and r["cls"] == "solved"} == {"30/A", "33/A"}
    m, w, good = out["say"]; assert m == 0 and abs(w - (2 * 4025 + 4 * 12004) / (6 * 12002)) < 1e-9 and not good      # 78% of the words: not enough


def test_exam_under_the_rule_of_the_app(tmp_path, capsys):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=s.serve_forever, daemon=True).start(); t = lambda n: dict(id=f"{n}/A", rating=2000 + n, title=f"P{n}", description="d", input_format="", output_format="", note="", time_limit=1, memory_limit=256, examples=[]); arm = dict(model="new", line="L", cap=12000, chat_template_kwargs=dict(reasoning_effort="xhigh")); limit.TURN[:] = []
    a, b, c = (limit.ladder.ask(s.server_port, arm, t(n), 60) for n in (5, 15, 16)); assert (a["end"], a["forced"], "good" in a["text"], a["tokens"]) == ("stop", False, True, 5006) and (b["end"], b["forced"], "good" in b["text"], b["tokens"]) == ("stop", True, True, 12002) and "bad" in c["text"]
    assert all(x[4] == "new" for x in ASKED[-5:]) and [x[3] for x in ASKED[-5:]] == [12000, 12000, limit.REST, 12000, limit.REST]
    (tmp_path / "tasks.json").write_text(json.dumps([t(3 * n) for n in range(1, 9)])); limit.check(tmp_path, s.server_port, "app", tmp_path / "book.jsonl"); assert "CHECK DONE: 8 of 8" in capsys.readouterr().out; b = [json.loads(l) for l in open(tmp_path / "book.jsonl")]; assert len(b) == 8 and all(set(x["thinking"]) == {"x"} and x["cls"] == "solved" for x in b); s.shutdown()
