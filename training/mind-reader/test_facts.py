import json, math, random
import facts as F


def test_marking():
    ok = [("120,000 euros", "120,000 euros", "Number"), ("€120,000", "120,000 euros", "Number"), ("1060", "1,067 (acceptable range: anything between 1,056 and 1,078)", "Number"), ("2 June 1978", "June 2, 1978", "Date"), ("June 1978.", "June 1978", "Date"), ("Johanna Sigurdardottir", "Jóhanna Sigurðardóttir".replace("ð", "d"), "Person"), ("Masoodi", "Hasnain Masoodi", "Person"), ("H. Masoodi", "Hasnain Masoodi", "Person"), ("The Louvre", "Louvre", "Place"), ("Paris, France", "Paris", "Place"), ("Best Actress award", "Best Actress", "Other")]
    no = [("130,000 euros", "120,000 euros", "Number"), ("1080", "1,067 (acceptable range: anything between 1,056 and 1,078)", "Number"), ("June 3, 1978", "June 2, 1978", "Date"), ("1978", "June 2, 1978", "Date"), ("Omar Masoodi", "Hasnain Masoodi", "Person"), ("Lyon", "Paris", "Place"), ("", "Paris", "Place"), ("I don't know", "Paris", "Place"), ("Best Director", "Best Actress", "Other")]
    assert [x for x in ok if not F.right(*x)] == [] and [x for x in no if F.right(*x)] == []


def test_every_key_marks_itself_right():
    Q = F.questions(); assert len(Q) == 1000; bad = [q for q in Q if not F.right(q["key"].split("(")[0], q["key"], q["type"])]; assert len(bad) <= 10, [(q["key"], q["type"]) for q in bad][:12]


def test_run_and_judge(tmp_path, capsys):
    """A stand-in that knows 30% of the answers and is honest about it."""
    Q = F.questions()[:300]; know = {q["ask"]: random.Random(q["id"]).random() < .3 for q in Q}; key = {q["ask"]: q["key"].split("(")[0].strip() for q in Q}; seen = []

    def post(path, b):
        if path == "/apply-template": return dict(prompt=b["messages"][1]["content"])
        ask, may = b["prompt"].split(F.ASK)[0], F.MAY in b["prompt"]; assert b["prompt"].endswith(" to=user<|message|>") and b["temperature"] == 0 and 0 <= b["id_slot"] < 4; seen.append(b["id_slot"]); p = .9 if know[ask] else .1
        return dict(content=key[ask] if know[ask] else "I don't know." if may and random.Random(ask).random() < .5 else "Zzyzx 77", completion_probabilities=[dict(token="x", logprob=math.log(p) / 2)] * 2)
    out = tmp_path / "f.jsonl"; F.ask(post, out, 5, list(Q)); F.ask(post, out, 5, list(Q)); L = [json.loads(l) for l in open(out, encoding="utf-8")]; assert len(L) == 300 == len({r["id"] for r in L}) and set(seen) == {0, 1, 2, 3} and abs(L[0]["plain"][1] - (.9 if know[L[0]["ask"]] else .1)) < 1e-3
    caught, lost, d = F.judge(out); t = capsys.readouterr().out; assert caught > .95 and lost < .05 and d[1] > 0 and t.count("YES") == 2, t
