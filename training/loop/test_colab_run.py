"""The rented machine is always given back: tried with an invented tool, no network."""
import json, os, sys, time
from pathlib import Path
import pytest
import colab_run as C
FAKE = '''import json, os, sys, time
F = os.environ["FAKE"]; S = json.load(open(F)); a = sys.argv[1:]; S["calls"].append(a); c = a[0]; out, code = "", 0
if S["offline"] and c in ("sessions", "stop"): S["offline"] -= 1; out, code = "no network", 1
elif c == "usage": out = S["usage"]
elif c == "new":
    card = a[a.index("--tpu" if "--tpu" in a else "--gpu") + 1]
    if card in S["refused"]: out, code = "Allocation refused", 1
    elif card in S["lost"]: S["running"] = "gpu-lost"; out, code = "timed out", 1
    elif "--high-mem" in a and card in S["small"]: out, code = "Backend rejected accelerator", 1
    else: S["running"] = a[2]; S["card"] = S["gives"].get(card, card)
elif c == "sessions": out = f"[{S['running'] if S['running'] != 'gpu-lost' else '?'}] {'gpu-lost' if S['running'] == 'gpu-lost' else 'gpu-1'} | Hardware: G4 | Shape: x" if S["running"] else "[colab] No active sessions."
elif c == "stop": S["running"] = None
elif c == "exec" and "CARD" in open(a[4]).read(): out = "CARD " + {"G4": "RTX PRO 6000, 97887", "A100": "A100, 81920", "L4": "L4, 23034", "V6E1": "tpu TPU v6e, 31990"}[S["card"]]
elif c == "exec" and S["running"] is None: out, code = "no such session", 1
elif c == "exec":
    t = open(a[4]).read(); start = "STARTED" in t; S["starts" if start else "looks"] += 1; n = S["looks"]
    if start and S["starts"] <= S["mute"]: S["began"] = S["began"] or time.time(); out, code = "Connection was lost.", 1
    elif start: S["began"] = S["began"] or time.time(); out = "STARTED"
    elif n in S["cut"]: out, code = "Connection was lost.", 1
    elif S["dies"] and n >= S["dies"]: S["running"] = None; out, code = "Connection was lost.", 1
    else:
        full, end = S.get("text") or "one\\ntwo\\n", str(S["run"]) if time.time() - S["began"] >= S["takes"] else ""; at = int(t.split("h.seek(")[1].split(")")[0]); out = "LOOK " + json.dumps([len(full) - at, end, full[at:]])
elif c == "download": S["gets"] += 1; code = int(S["gets"] <= S["bad_gets"])
elif c == "upload": code = S["upload"]
json.dump(S, open(F, "w")); print(out); sys.exit(code)'''


def go(tmp_path, monkeypatch, job={}, gap=0, **state):
    monkeypatch.setattr(C, "LATE", 0); (tmp_path / "fake.py").write_text(FAKE); f = tmp_path / "state.json"; f.write_text(json.dumps(dict(calls=[], running=None, card=None, usage="Balance: 173.2 compute units", refused=[], small=[], lost=[], gives={}, takes=0, run=0, upload=0, starts=0, looks=0, began=0, mute=0, cut=[], dies=0, gets=0, bad_gets=0, offline=0) | state)); monkeypatch.setenv("FAKE", str(f)); monkeypatch.setattr(C, "PAUSE", .05); monkeypatch.setattr(C, "ASKS", tmp_path / "asks.json"); monkeypatch.setattr(C, "GAP", gap); monkeypatch.setattr(C.time, "sleep", lambda s: None); monkeypatch.setattr(C, "TOOL", f"{sys.executable}|{tmp_path / 'fake.py'}")
    code = C.main(dict(notebook="n.ipynb", units=20, minutes=80, up={"a": "/content/a"}, down={"/content/b": "b"}, log=str(tmp_path / "log.txt")) | job); s = json.loads(f.read_text()); return code, s, [a[0] for a in s["calls"]]


def test_all_well(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch); assert code == 0 and s["running"] is None and calls.index("upload") < calls.index("download") < calls.index("stop") and s["card"] == "G4"


def test_smaller_card_goes_back_and_the_next_is_asked(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, gives={"G4": "L4"}); assert code == 0 and s["card"] == "A100" and calls.count("new") == 2 and calls.count("stop") == 2 and s["running"] is None


def test_no_card(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, refused=["G4", "A100"]); assert code == 2 and "upload" not in calls and s["running"] is None


@pytest.mark.parametrize("usage", ["Balance: 45 compute units", "something new", ""])
def test_no_start_without_a_known_balance(tmp_path, monkeypatch, usage):
    code, s, calls = go(tmp_path, monkeypatch, usage=usage); assert code == (3 if "45" in usage else 2) and "new" not in calls


@pytest.mark.parametrize("bad", [dict(run=1), dict(upload=1)])
def test_failure_gives_the_machine_back(tmp_path, monkeypatch, bad):
    code, s, calls = go(tmp_path, monkeypatch, **bad); assert code == 1 and s["running"] is None and "stop" in calls


def test_time_limit(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, job=dict(minutes=.03), takes=4); assert code == 1 and s["running"] is None and "download" not in calls


def test_a_lost_connection_does_not_end_the_run(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, cut=[2, 3, 4, 5], takes=1, mute=2, bad_gets=2); assert code == 0 and s["running"] is None and s["starts"] == 3 and calls.count("download") == 3 and (tmp_path / "log.txt").read_text().startswith("one\ntwo\nBalance")


def test_results_come_home_while_the_run_goes_on(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, text="one\nFETCH /content/b\nFETCH /content/c.jsonl\nnot FETCH /content/d\ntwo\n", takes=1); got = [a[3:] for a in s["calls"] if a[0] == "download"]
    assert code == 0 and got == [["/content/b", "early-b"], ["/content/c.jsonl", "early-c.jsonl"], ["/content/b", "b"]] and calls.index("download") < len(calls) - 1 - calls[::-1].index("exec")
    code, s, calls = go(tmp_path, monkeypatch, text="FETCH /content/b\n", dies=3, takes=99); assert code == 1 and [a[3:] for a in s["calls"] if a[0] == "download"][0] == ["/content/b", "early-b"]


def test_a_machine_that_vanished_ends_the_run(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, dies=2, takes=99); assert code == 1 and s["looks"] < 9


def test_giving_back_waits_for_the_network(tmp_path, monkeypatch): code, s, calls = go(tmp_path, monkeypatch); (tmp_path / "state.json").write_text(json.dumps(s | dict(running="gpu", offline=9))); assert C.give_back("gpu") and json.loads((tmp_path / "state.json").read_text())["running"] is None


def test_limit_of_units(tmp_path, monkeypatch): assert go(tmp_path, monkeypatch, job=dict(units=10))[0] == 3


def test_card_without_more_memory(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, small=["G4"]); assert code == 0 and s["card"] == "G4" and calls.count("new") == 2 and s["running"] is None


def test_machine_assigned_after_a_failed_request_is_given_back(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, lost=["G4", "A100"]); assert code == 2 and s["running"] is None and calls.count("stop") == 2


@pytest.mark.parametrize("answers, hours, tries", [([2, 2, 0, 0], 9, 3), ([2, 1, 0], 9, 2), ([3], 9, 1), ([2] * 9, 2, 3), ([2, 0], 0, 1)])
def test_patience_ends_after_one_run(monkeypatch, answers, hours, tries):
    seen, now = [], [0.]; monkeypatch.setattr(C, "main", lambda job: (seen.append(1), answers[len(seen) - 1])[1]); C.patient(dict(every=40, hours=hours), sleep=lambda s: now.__setitem__(0, now[0] + s), clock=lambda: now[0]); assert len(seen) == tries


def test_the_brake(tmp_path, monkeypatch):
    """Two cards are wanted, but only one ask an hour is allowed; and never more than eight in 24 hours."""
    code, s, calls = go(tmp_path, monkeypatch, gap=55, refused=["G4", "A100"]); assert code == 2 and calls.count("new") == 1
    now = [1e6]; monkeypatch.setattr(C, "ASKS", tmp_path / "more.json"); monkeypatch.setattr(C, "GAP", 55); monkeypatch.setattr(C.time, "time", lambda: now[0]); got = []
    for k in range(24 * 6): got.append(C.may_ask()); now[0] += 600      # tried every ten minutes for a day
    assert sum(got) == C.DAY and got[0] and not any(got[1:5]); now[0] += 3600; assert C.may_ask() and not C.may_ask()


def test_the_users_word_gives_one_ask_and_no_more(tmp_path, monkeypatch):
    now = [1e6]; monkeypatch.setattr(C, "ASKS", tmp_path / "w.json"); monkeypatch.setattr(C, "GAP", 55); monkeypatch.setattr(C.time, "time", lambda: now[0]); (tmp_path / "w.json").write_text(json.dumps([now[0] - 60 * k for k in range(100)]))
    monkeypatch.setenv("MUSE_WORD", "1"); assert not C.may_ask()      # just asked: the word does not help
    now[0] += 7 * 3600; assert not C.may_ask(); monkeypatch.setenv("MUSE_WORD", "1"); assert C.may_ask() and not C.may_ask()      # used up
    now[0] += 3600; monkeypatch.setenv("MUSE_WORD", "1"); assert not C.may_ask()      # an hour later: no second one


def test_tpu(tmp_path, monkeypatch):
    code, s, calls = go(tmp_path, monkeypatch, job=dict(cards=["V6E1"], memory=30000)); new = next(c for c in s["calls"] if c[0] == "new"); assert code == 0 and s["running"] is None and new[3:] == ["--tpu", "V6E1"]


def test_the_probe_finds_a_tpu_where_there_is_no_nvidia(tmp_path, monkeypatch, capsys):
    import subprocess, types; seen = []
    def run(a, **k): seen.append(a); return types.SimpleNamespace(stdout="tpu TPU v6e, 31990\n") if a[0] != "nvidia-smi" else (_ for _ in ()).throw(FileNotFoundError())
    monkeypatch.setattr(subprocess, "run", run); exec(C.CARD, {}); assert capsys.readouterr().out == "CARD tpu TPU v6e, 31990\n"; compile(seen[1][2], "x", "exec")


def test_workbench_files_go_to_the_machine_once(tmp_path, monkeypatch):
    b = tmp_path / "bench"; b.mkdir(); (b / "01-a.py").write_text("print(1)"); (b / "02-b.py").write_text("print(2)"); old = time.time() - 60; [os.utime(p, (old, old)) for p in b.iterdir()]; monkeypatch.setattr(C, "PAUSE", .1)
    code, s, calls = go(tmp_path, monkeypatch, takes=3, job=dict(bench=str(b), pause=.2)); up = [c[-1] for c in s["calls"] if c[0] == "upload"]; assert code == 0 and up.count("/content/bench/01-a.py") == 1 and up.count("/content/bench/02-b.py") == 1 and s["running"] is None
