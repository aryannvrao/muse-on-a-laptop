"""The mind reader with a stand-in for llama-server and invented thoughts."""
import http.server, json, random, threading
import games, meter


class Fake(http.server.BaseHTTPRequestHandler):
    keys, calls = {}, []
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"{}")
    def do_POST(s):
        b = json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if s.path == "/tokenize": w = b["content"].split(" "); out = dict(tokens=[dict(id=x, piece=x + " ") for x in w] if b.get("with_pieces") else w)
        else:
            s.calls.append(b); t = " ".join(b["prompt"]); q = t.split("<|im_end|>")[0].split("user\n", 1)[1]; good = "FOUND" in t; out = dict(content=" " + (s.keys[q] if good else "nonsense"), stop_type="word", completion_probabilities=[dict(logprob=-.01 if good else -2.)])
        s.send_response(200); s.end_headers(); s.wfile.write(json.dumps(out).encode())
    def log_message(s, *a): pass


def test_the_whole_way(tmp_path, monkeypatch, capsys):
    T = meter.puzzles(); assert len(T) == 240; Fake.keys = {t["q"]: t["key"] for t in T.values()}; R = random.Random(3); rows = []
    for i, t in T.items():
        for k in (0, 1):
            w = ["w"] * 1990; w[R.randrange(300, 1900)] = "FOUND"; rows.append(dict(id=i, kind=t["kind"], level=t["level"], take=k, tokens=2000, thinking=" ".join(w), text="", end="length", cls="open"))
    rows[0].update(thinking=" ".join(["w"] * 500 + ["FOUND"] + ["w"] * 700), text="Answer: " + T[rows[0]["id"]]["key"], cls="solved", end="stop", tokens=1400)
    (tmp_path / "round1.jsonl").write_text("\n".join(map(json.dumps, rows))); monkeypatch.setenv("SAVED", str(tmp_path)); h = http.server.ThreadingHTTPServer(("127.0.0.1", meter.PORT), Fake); threading.Thread(target=h.serve_forever, daemon=True).start()
    class P: poll = lambda s: None; kill = lambda s: None
    monkeypatch.setattr(meter.subprocess, "Popen", lambda *a, **k: P()); logs = []
    for part in ("1/2", "2/2"): meter.main("server", "model", 30, part); out = capsys.readouterr().out; assert "marked as before: 100.0%" in out and out.count("ROW {") == 240 and "METER DONE part" in out; logs.append(tmp_path / f"log{part[0]}.txt"); logs[-1].write_text(out, encoding="utf-8")
    h.shutdown(); h.server_close(); assert all(c["prompt"][-1].endswith("</think>\n\nAnswer:") for c in Fake.calls)
    got = meter.read(logs); out = capsys.readouterr().out; print(out); assert "240 puzzles with two thoughts" in out and "M1 METER: at 90% or more right 100%, below 50% right 0% -> HONEST" in out and "ENOUGH LESSONS" in out and "M2 ONE STOPS SOONER: YES" in out
    assert got["one with the meter"][1][0] < -.3 and got["one with the meter"][0][0] == 0


def row(cls, n, look, own="7", i="round1-0/path"): return dict(id=i, take=0, cls=cls, n=n, own=own, look=look)


def test_one_thought():
    r = row("solved", 1000, [[100, 0, .2, "3"], [500, 1, .92, "7"], [1000, 1, .99, "7"]]); assert meter.alone(r, None) == (1, 1000) and meter.alone(r, .9) == (1, 500 + 2 * meter.COST) and meter.alone(r, None, 600) == (1, 600) and meter.alone(row("open", 2000, [[100, 0, .2, "3"], [2000, 1, .4, "7"]]), None) == (1, 2000)


def test_two_thoughts():
    a, b = row("open", 2000, [[m, m >= 600, .95, "7" if m >= 600 else "3"] for m in range(100, 2001, 100)]), row("open", 2000, [[m, m >= 900, .95, " 7." if m >= 900 else "5"] for m in range(100, 2001, 100)])
    assert meter.duo(a, b, .9) == (1, 900 / meter.DUO + 9 * meter.COST) and meter.duo(a, b, .99) == (1, 2000 / meter.DUO + 20 * meter.COST); c = row("wrong", 450, [[100, 0, .1, "1"], [450, 0, .9, "1"]]); assert meter.duo(a, c, .9) == (0, 450 / meter.DUO + 4 * meter.COST)


def test_same_answer_written_differently():
    assert meter.plain("liars", "Ada and Ben") == meter.plain("liars", "ben, ada") and meter.plain("path", "42.") == meter.plain("path", " **42** ") and meter.plain("rewrite", "X Y Z") == "xyz" and meter.plain("path", "42") != meter.plain("path", "43")


def test_cuts_go_back_to_a_line_end():
    p = ["a"] * 95 + [".\n\n"] + ["b"] * 104; assert meter.cuts(p) == [96, 200] and meter.cuts(["a"] * 250) == [100, 200, 250] and meter.cuts(["a"] * 60 + ["x."] + ["a"] * 60) == [61, 121]
