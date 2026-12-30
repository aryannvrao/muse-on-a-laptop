"""The reader test with a stand-in for llama-server and invented thoughts: right numbers, right order, right verdicts."""
import http.server, json, random, threading
import reader, games


class Fake(http.server.BaseHTTPRequestHandler):
    keys, calls = {}, []
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"{}")
    def do_POST(s):
        b = json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if s.path == "/tokenize": out = dict(tokens=b["content"].split(" "))
        elif s.path == "/detokenize": out = dict(content=" ".join(b["tokens"]))
        else:
            s.calls.append(b); q = b["prompt"].split("<|im_end|>")[0].split("user\n", 1)[1]; good = "FOUND" in b["prompt"]; out = dict(content="Answer: " + (s.keys[q] if good else "nonsense"), stop_type="word")
        s.send_response(200); s.end_headers(); s.wfile.write(json.dumps(out).encode())
    def log_message(s, *a): pass


def test_the_whole_way(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(reader.loop, "school", lambda n, easy=False: ([dict(id=f"math-{i}/math", kind="math", level=5, q=f"What is {i} + 1?", key=str(i + 1)) for i in range(24)], [])); T = reader.puzzles(); assert len(T) == 204; plain = lambda t: t["key"] if isinstance(t["key"], str) else None
    Fake.keys = {t["q"]: plain(t) for t in T.values()}; assert all(Fake.keys.values()); R = random.Random(3); rows = []
    for i, t in T.items():
        for who, early in (("", .3), ("mix-4", .7)):      # the trained thoughts have found the answer before word 1,600 more often
            words = ["w"] * 1990; words[700 if R.random() < early else 1800] = "FOUND"; rows.append(dict(set="exam1", who=who, id=i, kind=t["kind"], level=t["level"], take=0, tokens=2000, thinking=" ".join(words), text="", end="length", cls="open"))
    done = next(r for r in rows if r["who"] == ""); done.update(thinking="short thought", text="Answer: " + plain(T[done["id"]]), cls="solved", end="stop", tokens=900)
    (tmp_path / "early.jsonl").write_text("\n".join(map(json.dumps, rows[:50]))); (tmp_path / "exam1.jsonl").write_text("\n".join(map(json.dumps, rows[50:]))); monkeypatch.setenv("SAVED", str(tmp_path))
    h = http.server.ThreadingHTTPServer(("127.0.0.1", reader.PORT), Fake); threading.Thread(target=h.serve_forever, daemon=True).start()
    class P: poll = lambda s: None; kill = lambda s: None
    monkeypatch.setattr(reader.subprocess, "Popen", lambda *a, **k: P()); reader.main("server", "model", 30); h.shutdown(); h.server_close(); out = capsys.readouterr().out
    assert "marked as before: 100.0%" in out and "VERDICT A THINKING: YES | B HANDING IN: NOT SHOWN" in out and out.count("ROW {") == 204 and "READER DONE" in out
    longest = max(len(c["prompt"].split("<think>\n")[1].split("\n</think>")[0].split(" ")) for c in Fake.calls); assert longest == reader.MAIN and all(c["prompt"].endswith("\n</think>\n\n") for c in Fake.calls)
    f = tmp_path / "log.txt"; lines = [l for l in out.splitlines() if "ROW" in l]; f.write_text("\n".join(lines[:120])); g = tmp_path / "log2.txt"; g.write_text("\n".join(lines[90:])); reader.read([f, g]); assert "204 puzzles" in capsys.readouterr().out


def test_no_gain_is_no_gain(capsys):
    R = random.Random(5); rows = {f"{i}/x": [float(R.random() < .74), float(R.random() < .74), True, True, float(R.random() < .37), float(R.random() < .54)] for i in range(204)}; reader.report(rows, True); assert "A THINKING: NOT SHOWN" in capsys.readouterr().out


def test_a_stop_near_a_paragraph(monkeypatch):
    monkeypatch.setattr(reader, "ask", lambda path, **b: dict(tokens=list(b["content"])) if "content" in b else dict(content="".join(b["tokens"]))); assert reader.stopped("a" * 95 + "\n\n" + "b" * 50, 100) == "a" * 95 and reader.stopped("a" * 150, 100) == "a" * 100 and reader.stopped("a" * 90, 100) is None
