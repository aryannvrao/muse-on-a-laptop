"""The judge and the way of reading, with invented thoughts and a stand-in for the engine."""
import mind


def T(n, over, *look): return dict(n=n, over=over, look=[list(x) + [0.] for x in look])


def every(answer_at, n, over, right="7", wrong="3", sure=.95): return T(n, over, *[(min(m, n), right if m >= answer_at else wrong, sure if m >= answer_at else .1) for m in range(250, n + 250, 250)])


def test_two_that_agree_stop_the_race():
    a, b = every(1000, 5000, True), every(1500, 6000, True); assert mind.race([a, b], "7", .9) == (1, 1500 / .69 + 6 * 9) and mind.race([a, b], "7", 9) == (1, 5000 / .69) and mind.race([a, b], "7", .99) == (1, 5000 / .69 + 19 * 9)


def test_two_sure_and_wrong_are_wrong(): assert mind.race([every(1000, 5000, True, "8"), every(1500, 6000, True, "8")], "7", .9)[0] == 0


def test_at_the_limit_the_surest():
    a, b = every(99999, 12000, False), T(12000, False, *[(m, "7", .4) for m in range(250, 12001, 250)]); assert mind.race([a, b], "7", .9)[0] == 1 and mind.alone(a, "7") == (0, 12000)


def test_judge_sees_a_faster_race(tmp_path, capsys):
    import json; f = tmp_path / "x.jsonl"; f.write_text("\n".join(json.dumps(dict(id=str(i), answer="7", minutes=1, thoughts=[every(800 + 250 * k, 6000, True) for k in range(4)])) for i in range(30))); mind.judge(f); out = capsys.readouterr().out; assert "MIND READER: FASTER" in out and "right 100.0%" in out


class Muse:
    """Knows the number once the word 5 stands in the thought. Tokens are letters."""
    def __init__(s): s.lanes, s.asked = {}, []
    def words(s, t): return [1] if t == "<|eom|>" else [ord(c) for c in t]
    def erase(s, lane): s.lanes[lane] = []; return True
    def post(s, path, b):
        s.asked.append(b); p, old = b["prompt"], s.lanes.get(b["id_slot"], []); assert p[:len(old)] == old, "a reader's lane may only be written on, never cut"; s.lanes[b["id_slot"]] = list(p); knows = 5 in p; say = "998" if knows else "12"
        if "score_from" in b: a = "".join(map(chr, p[b["score_from"]:])); return dict(prompt_scores=[[0, -.01 if a == say else -5., []]])
        if b["n_predict"]: s.lanes[b["id_slot"]] += [ord(c) for c in say]
        return dict(content=" " + say)


def test_reading_leaves_the_thought_alone():
    M = Muse(); R = mind.Reader(M.post, M.words, M.erase); before = [2] * 40; assert R.read(4, before, "998") == ["12", round(2.718281828 ** -.01, 4), round(2.718281828 ** -5, 4)]; assert R.read(4, before + [5], "998") == ["998", .99, .99] and all(b["id_slot"] == 4 for b in M.asked) and before == [2] * 40


def test_what_started_after_a_late_problem_does_not_count(tmp_path, capsys):
    import json; f = tmp_path / "x.jsonl"; f.write_text("\n".join([json.dumps(dict(id=str(i), order=i, answer="7", minutes=1, thoughts=[every(800, 6000, True) for _ in range(4)])) for i in range(9) if i != 5] + [json.dumps(dict(id="5", order=5, late=True))])); mind.judge(f); assert "5 problems, 20 thoughts" in capsys.readouterr().out


def test_a_second_try_only_on_doubt():
    T = [dict(n=1000, over=True, look=[[1000, "42", .99, .99]]), dict(n=3000, over=False, look=[[3000, "7", .2, .1]])]; assert mind.second(T, "42", .95) == (1, (1000 + 4000) / 2) and mind.second(T, "7", .95) == (0, 2500) and mind.second(T, "42", .1) == (.5, 2000)
