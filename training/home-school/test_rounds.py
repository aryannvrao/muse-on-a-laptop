"""python test_rounds.py with the torch environment that has transformers. The loop with an invented model whose skill is a number, then the real pieces with a tiny Qwen3 and a stand-in for vLLM."""
import json, math, os, random, sys, tempfile, types
from pathlib import Path
os.environ.setdefault("BASE", "base"); import rounds, small, games
ALL = small.LEARN + small.NEW


class World:
    """Skill per kind. Learning helps kinds that were practised, a higher rate helps more (up to 2e-4, then it harms)."""
    def __init__(s, learns=1.): s.skill, s.learns, s.calls, s.F = {"base": {k: 0. for k in ALL}}, learns, [], None
    def play(s, F, name, model, jobs, slim=False):
        g = random.Random(name); R = []; s.calls.append(name)
        for t, k in jobs:
            p = 1 / (1 + math.exp(1.1 * (t["level"] - 1) - s.skill[str(model)][t["kind"]])); ok = g.random() < (.9 if t.get("given") else p); R.append(dict(id=t["id"], take=k, kind=t["kind"], level=t["level"], use=t.get("use", ""), right=ok, words=900, leak=bool(t.get("given")) and g.random() < .2, start=[1], thought=[2] * 50, key=[3], over=True, chance=.5))
        return [dict(id="signs", take=-1)] + R
    def school(s, F, name, model, tries, recipe, seed):
        R = [json.loads(l) for l in open(tries, encoding="utf-8")][1:]; new = dict(s.skill[str(model)]); good = {1e-4: .25, 2e-4: .4, 3e-4: .1}.get(round(recipe["rate"], 6), .15 if recipe["rate"] < 1e-4 else -.3) + .05 * recipe["given"]
        for k in {r["kind"] for r in R}: new[k] += s.learns * good
        assert all(r["chance"] is None for r in R if r["take"] == rounds.TAKES) and (recipe["given"] or not any(r["take"] == rounds.TAKES for r in R)); m = Path(F) / name / "model"; m.mkdir(parents=True); s.skill[str(m)] = new; return m


def loop(learns, minutes="600"):
    F = tempfile.mkdtemp(); w = World(learns); out = []; old = rounds.say; rounds.say = lambda *a: out.append(" ".join(map(str, a))); small.SEEN.clear()
    try: rounds.main(F, minutes, w.play, w.school)
    finally: rounds.say = old
    return out, [json.loads(l) for l in open(Path(F) / "diary.jsonl")], w


def test_a_learner_goes_on_gaining():
    out, D, w = loop(1.); v = [x for x in out if x.startswith("MARK")]; assert "YES" in v[0] and "YES" in v[1] and "NO" in v[2] and len(D) >= 5, (v, len(D)); assert len(D[0]["kinds"]) == 3 and len(D[1]["kinds"]) == 4 and any(d["given"] for d in D)      # a new kind joins every round, answers from outside come in
    assert max(d["recipe"]["rate"] for d in D) <= 3e-4 + 1e-9 and D[-1]["recipe"] != rounds.FIRST, D[-1]


def test_nothing_learned_nothing_claimed():
    out, D, _ = loop(0.); assert sum("YES" in x for x in out if x.startswith("MARK")) == 0, [x for x in out if "YES" in x]


def test_stops_in_time():
    clock = [0.]; real = rounds.time.time; w = World(); F = tempfile.mkdtemp(); start = rounds.T0; rounds.time.time = lambda: start + clock[0]; play = w.play
    def slow(*a, **k): clock[0] += 60 * 6; return play(*a, **k)
    try: rounds.main(F, "240", slow, w.school)
    finally: rounds.time.time = real
    n = len(open(Path(F) / "diary.jsonl").readlines()); assert 3 <= n <= 9 and clock[0] / 60 < 245, (n, clock[0] / 60)


def test_real_pieces():
    """write() with a stand-in for vLLM, a real tiny Qwen3 folder, the real school and the real melting; the melted model must say what model + add-on say."""
    import torch, transformers as tr; F = Path(tempfile.mkdtemp()); torch.manual_seed(0); c = tr.Qwen3Config(vocab_size=300, hidden_size=32, intermediate_size=64, num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=2048, tie_word_embeddings=True); m = tr.Qwen3ForCausalLM(c).float(); base = F / "base"; m.save_pretrained(base, safe_serialization=True); seen = []
    class Tok:
        def __call__(s, x, add_special_tokens=False): return dict(input_ids={"<|im_end|>": [298], "</think>": [299]}.get(x) or [min(ord(ch), 250) for ch in x][:400])
        def decode(s, ids): return "".join(chr(i) for i in ids)
    class SP:
        def __init__(s, **k): s.k = k; assert set(k) <= {"temperature", "top_p", "top_k", "max_tokens", "stop_token_ids", "seed", "stop", "logprobs"}
    class LLM:
        def __init__(s, model, **k): seen.append(k); s.g = random.Random(3)
        def generate(s, P, params, use_tqdm=False):
            L = params if isinstance(params, list) else [params] * len(P); out = []; assert len(L) == len(P)
            for p, q in zip(P, L):
                if "stop_token_ids" in q.k: n = s.g.randrange(120, 260); ids = [s.g.randrange(60, 120) for _ in range(n)] + [299]; o = types.SimpleNamespace(token_ids=ids, text="x" * n, finish_reason="stop", logprobs=None)
                else: a = " 42"; ids = [ord(ch) for ch in a] + [298]; o = types.SimpleNamespace(token_ids=ids, text=a, finish_reason="stop", logprobs=[{i: types.SimpleNamespace(logprob=-.1)} for i in ids])
                out.append(types.SimpleNamespace(outputs=[o]))
            return out
    tr.AutoTokenizer.from_pretrained = lambda p: Tok(); sys.modules["vllm"] = types.SimpleNamespace(LLM=LLM, SamplingParams=SP); small.SEEN.clear(); P = small.puzzles("t", [(k, 0) for k in small.LEARN if k not in ("liars", "rewrite")][:3], 9)
    for i, q in enumerate(P): q["use"] = "held" if i > 5 else "learn"; q["key"] = 42 if i % 2 else q["key"]; q["given"] = i == 1
    J = F / "j.json"; J.write_text(json.dumps(dict(model=str(base), out=str(F / "tries.jsonl"), jobs=[[q, k] for q in P for k in range(2)]))); rounds.write(J); R = [json.loads(l) for l in open(F / "tries.jsonl")]; assert len(R) == 19 and R[0]["tail"] and R[1]["thought"] and 299 not in R[1]["thought"]; assert seen[0]["dtype"] == "float16"
    f = F / "t2.jsonl"; f.write_text("".join(json.dumps(r if i == 0 else r | dict(chance=None, start=r["start"][:40], right=(i % 3 == 0))) + "\n" for i, r in enumerate(R)))
    import home, school; s = dict(tries=str(f), out=str(F / "v"), model=str(base), r=4, rate=3e-2, every=40, least=0., save=999, minutes=5, flight=3000); real = home.Folder; home.Folder = lambda p: real(p, "cpu", torch.float32)
    try: E = school.main(s)
    finally: home.Folder = real
    new = tr.Qwen3ForCausalLM.from_pretrained(F / "v/model", dtype=torch.float32).eval(); old = tr.Qwen3ForCausalLM.from_pretrained(base, dtype=torch.float32).eval(); x = torch.randint(0, 290, (1, 64)); a, b = new(x).logits, old(x).logits; assert (a - b).abs().max() > 1e-3, "nothing was melted in"
    net = real(F / "v/model", "cpu", torch.float32); z = torch.load(F / "v/state.pt", weights_only=False); add = home.fresh_add_on(net.shape, 4, "cpu", 1); [p.data.copy_(q) for p, q in zip([p for v in add.values() for ab in v.values() for p in ab], z["params"])]; base_net = real(base, "cpu", torch.float32); text = dict(ids=x[0].tolist(), probes=[], **{"from": 1})
    ca = home.step(net, {}, [text], None, 1., {})[0][0][0]; cb = home.step(base_net, add, [text], None, 1., {})[0][0][0]; assert (ca - cb).abs().max() < 5e-3, (ca - cb).abs().max(); print("   melted and separate agree within", float((ca - cb).abs().max()))


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_") and (len(sys.argv) < 2 or sys.argv[1] in k): v(); print("ok", k, flush=True)
