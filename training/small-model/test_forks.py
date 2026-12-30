"""Click lessons with a stand-in for llama-server."""
import http.server, json, random, threading
import forks, meter


def row(i, take, marks, n=2000):      # marks: + known, - not, one per 100 words
    return dict(id=i, take=take, cls="open", n=n, own="", look=[[100 * (j + 1), int(c == "+"), .99 if c == "+" else .3, "x"] for j, c in enumerate(marks)])


def test_places():
    rows = [row("a", 0, "--++++"), row("a", 1, "-+-+++--"), row("b", 0, "------"), row("c", 0, "++++--++"), row("d", 0, "----++")]; P = forks.places(rows); assert set(P) == {("a", 0, 100, "click2"), ("a", 1, 600, "slip"), ("c", 0, 400, "slip"), ("c", 0, 500, "click2"), ("d", 0, 300, "click2"), ("d", 0, 100, "click4")} and {x[0] for x in P[:3]} == {"a", "c", "d"} and {x[1] for x in P if x[0] == "a"} == {0, 1}


class Fake(http.server.BaseHTTPRequestHandler):
    keys, seen = {}, []
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"{}")
    def do_POST(s):
        b = json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if s.path == "/tokenize": w = ["</think>"] if b["content"] == "</think>" else b["content"].split(" "); out = dict(tokens=[dict(id=x, piece=x + " ") for x in w] if b.get("with_pieces") else w)
        elif b.get("n_cmpl"):
            s.seen.append(b); words = [["w"] * 180 + ["line\n"] + ["GOOD" if k % 2 else "BAD"] * 19 for k in range(7)] + [["GOOD", "</think>", "Answer:"]]; words[1][5] = words[3][5] = words[5][5] = "KNOWS"; out = [dict(tokens=x, content=" ".join(x), stop_type="limit") for x in words]
        else: t = " ".join(b["prompt"]); q = t.split("<|im_end|>")[0].split("user\n", 1)[1]; good = "KNOWS" in t; out = dict(content=" " + (s.keys[q] if good else "nonsense"), stop_type="word", completion_probabilities=[dict(logprob=-.01 if good else -2.)])
        s.send_response(200); s.end_headers(); s.wfile.write(json.dumps(out).encode())
    def log_message(s, *a): pass


def test_the_whole_way(tmp_path, monkeypatch, capsys):
    T = meter.puzzles(); Fake.keys = {t["q"]: t["key"] for t in T.values()}; ids = sorted(T)[:3]; rows = [dict(id=i, kind=T[i]["kind"], level=T[i]["level"], take=k, tokens=2000, thinking=" ".join(f"w{j}" for j in range(900)), text="", end="length", cls="open") for i in T for k in (0, 1)]; (tmp_path / "round1.jsonl").write_text("\n".join(map(json.dumps, rows)))
    P = [[ids[0], 0, 300, "click2"], [ids[1], 1, 500, "slip"]]; (tmp_path / "places.json").write_text(json.dumps(P)); monkeypatch.setenv("SAVED", str(tmp_path)); monkeypatch.setenv("PLACES", str(tmp_path / "places.json")); monkeypatch.setenv("OUT", str(tmp_path / "forks.jsonl")); h = http.server.ThreadingHTTPServer(("127.0.0.1", meter.PORT), Fake); threading.Thread(target=h.serve_forever, daemon=True).start()
    class Proc: poll = lambda s: None; kill = lambda s: None
    monkeypatch.setattr(forks.subprocess, "Popen", lambda *a, **k: Proc()); forks.main("server", "model", 30); h.shutdown(); h.server_close(); out = capsys.readouterr().out; assert "FORKS DONE: 2 of 2 places" in out and '"-+-+-+-e"' in out
    got = [json.loads(l) for l in open(tmp_path / "forks.jsonl")]; assert [len(r["forks"]) for r in got] == [8, 8] and Fake.seen[0]["prompt"][-1] == "w299" and [b["n_predict"] for b in Fake.seen] == [300, 200] and all(len(f[0]) == 181 for f in got[0]["forks"][:7]); L = forks.lessons(got); assert len(L) == 4 and all(g[1] and not b[1] and "KNOWS" in g[0] and "KNOWS" not in b[0] for _, g, b in L) and not any(f[4] for _, g, b in L for f in (g, b))
