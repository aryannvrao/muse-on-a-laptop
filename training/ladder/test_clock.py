import http.server, json, random, sys, threading
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent / "almost-repaired/src"), str(H.parents[2] / "Invention of 24 December/third")]
import clock, limit


def test_first_finds_the_earliest_place():
    for stands in (0, 1500, 1501, 3000, 5000, 8500, 9000, 20000):
        asked = []
        def right(p): asked.append(p); return p >= stands, 500
        want = min([g + 500 for g in clock.GRID if g >= stands and g <= 9700] + [10800]); assert clock.first(10000, 10800, right) == want and len(asked) <= 3
    assert clock.first(1200, 1700, None) == 1700 and clock.first(9000, 9900, lambda p: None) is None      # too short for a place; no time left


def rows(speed, r, n=125):
    out = []
    for i in range(n):
        height = r.gauss(9.1, .7)
        for arm, c in (("app", 1), ("new", speed)): t = int(c * 2.718 ** (height + r.gauss(0, .2))); out.append(dict(id=str(i), arm=arm, cls="solved" if t < 12000 else "open", tokens=min(t, 17000), thinking="x"))
    return out


def test_no_change_no_alarm_and_a_gain_is_seen(capsys):
    r = random.Random(3); alarms = sum(o["new"][1] > 0 or o["new"][2] < 0 for o in (clock.read(rows(1, r)) for _ in range(40))); seen = [clock.read(rows(.85, r))["new"] for _ in range(20)]
    assert alarms <= 5 and sum(x[1] > 0 for x in seen) >= 18 and 5 < sum(x[0] for x in seen) / 20 < 15      # only the part of the problems below the limit can show the 15%


def test_talking_less_is_not_thinking_better(capsys):
    r = random.Random(4); R = rows(1, r)
    for x in R: x["tokens"] = int(x["tokens"] * (.7 if x["arm"] == "new" else 1))
    known = {n: 4000 for n, x in enumerate(R) if x["cls"] == "solved"}; assert clock.read(R)["new"][1] > 0; k = clock.read(R, known)["new"]; assert k[1] <= 0 <= k[2] or abs(k[0]) < 5


def test_a_hole_takes_the_whole_problem_out(capsys):
    R = rows(1, random.Random(5), 20); n = next(i for i, x in enumerate(R) if x["cls"] == "solved"); known = {i: 3000 for i, x in enumerate(R) if x["cls"] == "solved" and i != n}; assert clock.read(R, known)["new"][3] == 19


class Fake(http.server.BaseHTTPRequestHandler):
    """The words of a thought are single letters; after a stop the answer is right from NEED[arm] letters on."""
    NEED = {"app": 5000, "new": 2500}
    def log_message(self, *a): pass
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/tokenize":
            if "messages" in b: r = dict(tokens=[100])
            elif b["prompt"].startswith("<|") and b["prompt"] in ("<|eot|>", "<|eom|>"): r = dict(tokens=[1 if "eot" in b["prompt"] else 2])
            elif b["prompt"].startswith(limit.STOP_NOW): r = dict(tokens=[9, 2, 3])
            elif b["prompt"].startswith(" to=self"): r = dict(tokens=[50, 51])
            else: r = dict(tokens=[7] * len(b["prompt"]))
        else:
            p = b["prompt"]; assert p[:3] == [100, 50, 51] and p[-3:] == [9, 2, 3]; ok = len(p) - 6 >= self.NEED[b["model"]]; r = dict(choices=[dict(token_ids=[8] * 400, text="```cpp\n" + ("good" if ok else "bad") + "\n```<|eot|>", finish_reason="stop")])
        d = json.dumps(r).encode(); self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)


def test_follows_the_exam(tmp_path, capsys):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=s.serve_forever, daemon=True).start(); (tmp_path / "tests").mkdir(); arms = {a: dict(model=a, line="think", cap=12000, chat_template_kwargs={}) for a in ("app", "new")}
    P = [dict(id=f"{n}/A", rating=2000, title="T", description="d", input_format="", output_format="", note="", time_limit=1, memory_limit=256, examples=[]) for n in range(8)]; (tmp_path / "tasks.json").write_text(json.dumps(P)); [(tmp_path / "tests" / f"{n}-A.json").write_text("[]") for n in range(8)]
    line = lambda n, a, cls="solved": json.dumps(dict(id=f"{n}/A", arm=a, rating=2000, cls=cls, tokens=9000, thinking="x" * 8000, head=" to=self<|message|>")) + "\n"; exam, out, over = tmp_path / "e.jsonl", tmp_path / "k.jsonl", tmp_path / "over"
    exam.write_text("".join(line(n, a) for n in range(6) for a in arms) + line(6, "app") + line(7, "app", "open") + line(7, "new") + line(6, "new")[:40])      # 6: the other arm is still being written
    def later(): exam.write_text(exam.read_text()[:-40] + line(6, "new")); over.write_text("x")
    threading.Timer(1.5, later).start(); known = clock.know(tmp_path, s.server_port, 3, exam, arms, out, over, judge=lambda t, x, c: ("solved" if "good" in c else "wrong", "", 1), pause=.3); s.shutdown()
    R = clock.book(exam); assert len(known) == 15 and clock.loaded(out) == known and {(R[n]["arm"], k) for n, k in known.items()} == {("app", 6400), ("new", 3400)}
    assert clock.read(R, known)["new"][1] > 40 and abs(clock.read(R)["new"][0]) < 10
