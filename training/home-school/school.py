"""A school night: Muse learns from its own thoughts, on the laptop.
THE NODDING TEACHER. Every EVERY words the thought is asked "and if you had to answer now?" (a probe, computed in the same pass): V = chance of the right answer. What counts is not V but what V says about the END:
U = expected success from here, from V, from how often the OTHER thoughts on this problem were right, and from how much room is left (a small curve, fitted again after every step to all readings so far); at the end U is the truth, 0 or 1.
A passage after which U stands higher gets a nod, one after which it stands lower a shake of the head; a part is handed on to the passages before it (LAM), because they prepared it. Passages that change nothing teach nothing, thoughts without any are not carried back.
ANCHOR: every word of a thought that is carried back also gets this small plain weight. These are Muse's own words, so at the start this pulls nowhere; the further the learning drifts away from the Muse of today, the more it pulls back.
plain: the ordinary way for comparison, one mark for the whole thought (right or wrong, less how often the others were right). model: a small Qwen3 file instead of Muse.
python school.py SETTINGS.json      goes on from OUT/state.pt after a stop"""
import collections, json, math, random, sys, time
from pathlib import Path
import home      # before torch: it sets the repair for the chip, which the driver reads only while torch is loaded
import torch
FIXED = dict(old=str(Path.home() / ".muse-harness/add-on.gguf"), r=16, rate=1e-4, every=150, lam=.7, anchor=.05, flight=8000, minutes=240, seed=1, least=.03, save=25, hold=0, plain=False, model=None)
say = lambda *a: print(">>", time.strftime("%H:%M"), *a, flush=True); mean = lambda v: sum(v) / max(1, len(v)); logit = lambda p: math.log(p / (1 - p))


def lesson(row, signs, every):
    """One thought with its probes. The key is written behind the tail, and the box is closed, so that 12 does not count for 123."""
    t = row["thought"]; m = signs["message"][0]; h = t.index(m) + 1 if m in t[:12] else 0; a, n = len(row["start"]) + h, len(row["start"]) + len(t); at = [a - 1] + list(range(a - 1 + every, n - every // 2, every)) + [n - 1]
    return dict(id=row["id"], take=row["take"], use=row["use"], right=row["right"], ids=row["start"] + t, probes=[[p, signs["tail"] + row["key"] + signs["close"]] for p in at], key=len(row["key"]) + 1, engine=row.get("chance"), room=[(p + 1 - a) / signs["cap"] for p in at]) | {"from": a}


def values(x, probes): return [math.exp(float(c[-x["key"]:].sum())) for c in probes]      # chance of the right answer, asked now


class Critic:
    """Expected success from here. Starts with the plain guess "as often as the others, more if V is high" and learns from every thought that was read."""
    def __init__(s): s.w0 = torch.tensor([0., .5, .8, -.5, .5, -.5], dtype=torch.float64); s.w, s.X, s.Y = s.w0.clone(), [], []
    def row(s, v, others, room): x, o = logit(min(max(v, .003), .997)), logit(others); return [1., x, o, room, x * room, o * room]
    def add(s, V, others, room, right): s.X += [s.row(v, others, r) for v, r in zip(V, room)]; s.Y += [float(right)] * len(V)
    def fit(s, hold=2.):
        X, Y = torch.tensor(s.X, dtype=torch.float64), torch.tensor(s.Y, dtype=torch.float64); share = 1 / 15      # the readings of one thought are no independent witnesses
        for _ in range(30): p = torch.sigmoid(X @ s.w); g = share * X.T @ (p - Y) + hold * (s.w - s.w0); s.w = s.w - torch.linalg.solve(share * (X * (p * (1 - p))[:, None]).T @ X + hold * torch.eye(6, dtype=torch.float64), g)
    def __call__(s, V, others, room, right): return torch.sigmoid(torch.tensor([s.row(v, others, r) for v, r in zip(V, room)], dtype=torch.float64) @ s.w).tolist()[:-1] + [float(right)]


def nods(U, lam):
    """Rise of U in every passage, with a share of the later rises."""
    out, g = [], 0.
    for a, b in reversed(list(zip(U, U[1:]))): g = b - a + lam * g; out.append(g)
    return out[::-1]


def spread(x, G):      # one number per passage -> one per scored word
    w = [0.] * (len(x["ids"]) - x["from"])
    for (a, _), (b, _), g in zip(x["probes"], x["probes"][1:], G): w[a + 1 - x["from"]:b + 1 - x["from"]] = [g] * (b - a)
    return w


def others(rows):
    """How often the other thoughts on the same problem were right, never quite 0 or 1."""
    by = collections.defaultdict(list); [by[r["id"]].append(r) for r in rows]; return {(r["id"], r["take"]): (sum(q["right"] for q in by[r["id"]] if q is not r) + .5) / len(by[r["id"]]) for r in rows}


def disputed(R):
    """Problems whose finished thoughts all agree on another number than the key: left out until somebody has checked the key (by 31 December 2 of 76 keys were wrong and 1 question had two readings)."""
    by, key = collections.defaultdict(list), {r["id"]: r.get("answer") for r in R}; [by[r["id"]].append(r["said"]) for r in R if r.get("over") and "answer" in r]; return {i for i, v in by.items() if len(v) > 1 and len(set(v)) == 1 and v[0] != key[i]}


def packs(L, flight):
    out, size = [[]], 0
    for x in L:
        n = len(x["ids"]) + sum(len(w) for _, w in x["probes"])
        if out[-1] and size + n > flight: out.append([]); size = 0
        out[-1].append(x); size += n
    return [p for p in out if p]


def look(net, add, old, L, flight): return [y for p in packs(L, flight) for y in home.step(net, add, p, None, 1., old)[0]]


def evidence(L, before, after, critic, O, lam):
    """Held-back thoughts, with the nods as they were BEFORE: did good passages become likelier than bad ones? -> per problem; also how much likelier the thoughts became, and V before and after"""
    by, drift, V = collections.defaultdict(list), [], []      # a word counts at most 2: about one in 3,000 stands on a knife's edge and jumps by 17 at the slightest change, that must not decide
    for x, (c0, p0), (c1, p1) in zip(L, before, after):
        v0, v1 = values(x, p0), values(x, p1); w = torch.tensor(spread(x, nods(critic(v0, O[x["id"], x["take"]], x["room"], x["right"]), lam))); d = (c1 - c0).clamp(-2, 2); by[x["id"]].append(float((w * d).sum())); drift.append(float(d.mean())); V.append((mean(v0), mean(v1)))
    E = [mean(v) for v in by.values()]; m = mean(E); sd = (sum((e - m) ** 2 for e in E) / max(1, len(E) - 1)) ** .5; return dict(evidence=round(m, 4), t=round(m / (sd / len(E) ** .5 + 1e-12), 2), problems=len(E), positive=sum(e > 0 for e in E), drift=round(mean(drift), 5), chance=[round(mean([a for a, _ in V]), 4), round(mean([b for _, b in V]), 4)])


def write(path, old, add, much=1.):
    """The installed add-on and the new one as ONE file for the engine (ranks side by side)."""
    import types; sys.modules.setdefault("yaml", types.ModuleType("yaml")); sys.path.insert(0, "SCRATCH/src/llama.cpp-b13614/gguf-py"); import gguf, numpy as np
    f = gguf.GGUFWriter(path, "muse-glimmer"); f.add_type("adapter"); f.add_string("adapter.type", "lora"); size = {}
    for l, v in add.items():
        for n, (A, B) in v.items(): size[l, n] = [(A.detach().float().cpu(), B.detach().float().cpu(), much)] + [(a.float().cpu(), b.float().cpu(), m) for a, b, m in [old.get(l, {}).get(n)] if a is not None] if old else [(A.detach().float().cpu(), B.detach().float().cpu(), much)]
    r = {sum(a.shape[0] for a, *_ in v) for v in size.values()}; assert len(r) == 1; r = r.pop(); f.add_float32("adapter.lora.alpha", r / 1024.); f.add_name("home school")
    for (l, n), v in size.items():
        A, B = torch.cat([a for a, *_ in v]), torch.cat([b * (m * 1024) for _, b, m in v], 1); assert B.abs().max() < 60000 and torch.isfinite(B).all()
        for k, x in ("a", A), ("b", B): f.add_tensor(f"blk.{l}.{n}.weight.lora_{k}", x.numpy().astype(np.float16))
    f.write_header_to_file(); f.write_kv_data_to_file(); f.write_tensors_to_file(); f.close()


def main(s, net=None, old=None):
    s = FIXED | s; out = Path(s["out"]); out.mkdir(parents=True, exist_ok=True); t0 = time.time(); R = [json.loads(l) for l in open(s["tries"], encoding="utf-8")]; signs = R[0]; assert signs["id"] == "signs"; full = collections.Counter(r["id"] for r in R[1:]); R = [r for r in R[1:] if full[r["id"]] > 1]; odd = set() if s["model"] else disputed(R); R = [r for r in R if r["id"] not in odd]; O = others(R)
    back = set(list(dict.fromkeys(r["id"] for r in R))[s["hold"] - 1::s["hold"]]) if s["hold"] else {r["id"] for r in R if r["use"] == "held"}      # hold: every so many problems one is kept back
    L = [lesson(r, signs, s["every"]) for r in R]; held = [x for x in L if x["id"] in back]; learn = [x for x in L if x["id"] not in back]; random.Random(s["seed"]).shuffle(learn); net = net or ((home.Folder if Path(s["model"]).is_dir() else home.Small)(s["model"]) if s["model"] else home.Muse()); old = {} if s["model"] else home.installed(s["old"], net.dev, net.kind) if old is None else old; add = home.fresh_add_on(net.shape, s["r"], net.dev, s["seed"])
    params = [p for v in add.values() for ab in v.values() for p in ab]; opt = torch.optim.AdamW(params, lr=s["rate"], weight_decay=0.); plan, critic, state, done, hist = packs(learn, s["flight"]), Critic(), out / "state.pt", 0, []; say("left out, key in doubt:", *sorted(odd)) if odd else None; say(f"{len(learn)} thoughts to learn from in {len(plan)} steps, {len(held)} held back; right {mean([x['right'] for x in L]):.0%}")
    if state.exists(): z = torch.load(state, map_location="cpu", weights_only=False); [p.data.copy_(q) for p, q in zip(params, z["params"])]; opt.load_state_dict(z["opt"]); done, before, critic.X, critic.Y, critic.w, hist = (z[k] for k in ("done", "before", "X", "Y", "w", "hist")); say(f"goes on at step {done + 1}")
    else:
        before = look(net, {}, old, held, s["flight"]); same = [abs(math.exp(float(p[-1][-x["key"]:-1].sum())) - x["engine"]) for x, (_, p) in zip(held, before) if x["engine"] is not None]
        if same: say(f"the engine and I give the right answer the same chance at the end of a thought: {mean(same):.3f} apart on average, at most {max(same):.3f}"); assert mean(same) < .06, "this is not the Muse that thought these thoughts"
        say(f"held-back thoughts read in {(time.time() - t0) / 60:.1f} minutes, chance of the right answer on average {mean([v for x, (_, p) in zip(held, before) for v in values(x, p)]):.3f}")
    def save(): torch.save(dict(params=[p.detach().cpu() for p in params], opt=opt.state_dict(), done=done, before=before, X=critic.X, Y=critic.Y, w=critic.w, hist=hist), state.with_suffix(".new")); state.with_suffix(".new").replace(state)
    last, first, t1, n0 = time.time(), done, time.time(), 0
    for k in range(done, len(plan)):
        pack, got = plan[k], []

        def weigh(said):
            V = [values(x, p) for x, (_, p) in zip(pack, said)]; [critic.add(v, O[x["id"], x["take"]], x["room"], x["right"]) for x, v in zip(pack, V)]; critic.fit(); W = []
            for x, v in zip(pack, V): g = [x["right"] - O[x["id"], x["take"]]] * (len(v) - 1) if s["plain"] else nods(critic(v, O[x["id"], x["take"]], x["room"], x["right"]), s["lam"]); strong = mean([e * e for e in g]) ** .5; got.append(strong); W.append([w + s["anchor"] for w in spread(x, g)] if strong >= s["least"] else [0.] * (len(x["ids"]) - x["from"]))
            return [[w / s["flight"] * 8 for w in v] for v in W]
        for g in opt.param_groups: g["lr"] = s["rate"] * min(1, (k + 1) / 4) * (1 - .9 * k / len(plan))
        _, a, b = home.step(net, add, pack, weigh, 1., old); taught = [e >= s["least"] for e in got]; size = 0.
        if any(taught): size = float(torch.nn.utils.clip_grad_norm_(params, 1.)); assert math.isfinite(size), "the training blew up"; opt.step()
        opt.zero_grad(set_to_none=True); done = k + 1; hist.append((sum(taught), len(pack), size, a, b)); n0 += sum(len(x["ids"]) for x in pack); per = (time.time() - t1) / (done - first)
        say(f"step {done} of {len(plan)}: {sum(taught)} of {len(pack)} thoughts had something to teach, nods {' '.join(f'{e:.2f}' for e in got)}, push {size:.3f}, {a:.0f} + {b:.0f} s; {n0 / (time.time() - t1):.0f} words a second")
        if time.time() - last > 60 * s["save"]: save(); last = time.time()
        if time.time() - t0 + 1.2 * per > 60 * s["minutes"]: say("stopped by the time limit"); break
    save(); after = look(net, add, old, held, s["flight"]); E = evidence(held, before, after, critic, O, s["lam"]); (home.melt_folder(s["model"], out / "model", add) if Path(s["model"]).is_dir() else home.melt(s["model"], out / "model.gguf", add)) if s["model"] else write(str(out / "add-on.gguf"), old, add); b = [float(p.detach().abs().mean()) for v in add.values() for _, p in v.values()]
    (out / "done.json").write_text(json.dumps(dict(steps=done, planned=len(plan), minutes=round((time.time() - t0) / 60, 1), taught=sum(h[0] for h in hist), thoughts=sum(h[1] for h in hist), critic=[round(x, 3) for x in critic.w.tolist()], b_numbers=mean(b), **E), indent=1), "utf-8")
    say(f"SCHOOL DONE: {done} steps, evidence on held-back problems {E['evidence']:+.4f} (t = {E['t']}, {E['positive']} of {E['problems']} problems), thoughts {E['drift']:+.5f} likelier per word, chance of the right answer on the way {E['chance'][0]:.3f} -> {E['chance'][1]:.3f}"); return E


if __name__ == "__main__": main(json.loads(Path(sys.argv[1]).read_text("utf-8")))
