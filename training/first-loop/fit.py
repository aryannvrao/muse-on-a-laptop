"""Training as one command: python fit.py SETTINGS.json      settings in, add-on (LoRA) out. No model is named here.
Every step: the right try becomes likelier, and likelier than the other try COMPARED WITH THE MODEL BEFORE THE TRAINING (the reference). So whatever both tries share is left alone.
Settings: model, revision, loader (unsloth | plain), bits (16 | 4), start (add-on to go on from, or null), pairs, out, r, alpha, rate, passes, pack, scale (for the average of a long try; a pair may bring its own), plain_weight, pull (0 = learn from the right tries alone), longest, minutes, seed, attention, half (bf16; f16 for cards before 2020, such as the T4)
lead > 0: how far the right try of a pair NOT YET learned from shall be ahead at the end of the first pass. Every pair is measured before its own first step anyway, so this costs nothing; the rate doubles while the lead is less than half as far as it should be by then, halves when it is twice as far, and never passes "top". (43d helped with held-back pairs 1.3 to 1.7 ahead; for Muse nobody knows which rate gives that.)
Ends by itself: time, all steps done, or the right tries of held-back problems become unlikelier (settings: "worse")."""
import json, math, os, random, shutil, sys, time
from pathlib import Path
FIXED = dict(revision=None, loader="unsloth", bits=16, start=None, r=16, alpha=16, rate=1e-5, passes=2, pack=4, scale=200., plain_weight=.1, pull=1., longest=16384, minutes=60, seed=1, worse=.02, attention="sdpa", look=12, half="bf16", lead=0., top=1e-4)      # look: held-back pairs of every sort that are looked at
say = lambda *a: print(">>", *a, flush=True); mean = lambda x: sum(x) / max(1, len(x))


def pull(good, bad, good0, bad0, scale):
    """Average losses now and before -> (pair loss, how hard to pull at the pair 0..1). The lead of the right try has to grow; the longer it has grown, the weaker the pull."""
    x = scale * ((good0 - good) - (bad0 - bad)); return (math.log1p(math.exp(-x)) if x > -30 else -x), 1 / (1 + math.exp(min(x, 60)))


def cost(p):      # words the card has to read, forwards and back; a forward pass alone counts a quarter
    a, g, b = (len(p[k]) for k in ("ask", "good", "bad")); return a + 2 if p["kind"] in ("stop", "go") else (a + g) + 1.25 * (a + b)


def steer(boost, have, want, most, least=.25):
    """The next factor for the rate."""
    return min(max(boost * (2. if have < want / 2 else .5 if have > 2 * want else 1.), least), most)


def order(n, pack, passes, seed):
    out = []
    for k in range(passes): v = list(range(n)); random.Random(f"{seed} {k}").shuffle(v); out += [v[i:i + pack] for i in range(0, n, pack)]
    return out


def load(s):
    import torch
    HALF = dict(bf16=torch.bfloat16, f16=torch.float16)
    if s["loader"] == "unsloth":
        os.environ["UNSLOTH_RETURN_LOGITS"] = "1"; from unsloth import FastModel
        model, _ = FastModel.from_pretrained(model_name=s["start"] or s["model"], revision=None if s["start"] else s["revision"], max_seq_length=s["longest"], dtype=HALF[s["half"]], load_in_4bit=s["bits"] == 4, load_in_8bit=False, attn_implementation=s["attention"], device_map={"": 0})
        if not s["start"]: model = FastModel.get_peft_model(model, finetune_vision_layers=False, finetune_language_layers=True, finetune_attention_modules=True, finetune_mlp_modules=True, r=s["r"], lora_alpha=s["alpha"], lora_dropout=0, bias="none", use_gradient_checkpointing="unsloth", random_state=s["seed"])
        else: FastModel.for_training(model)
    else:
        from peft import LoraConfig, PeftModel, get_peft_model; from transformers import AutoModelForCausalLM
        model = AutoModelForCausalLM.from_pretrained(s["model"], revision=s["revision"], dtype=torch.float32 if not torch.cuda.is_available() else HALF[s["half"]], attn_implementation=s["attention"]); model.enable_input_require_grads(); model.gradient_checkpointing_enable(gradient_checkpointing_kwargs=dict(use_reentrant=False)); model.config.use_cache = False
        model = PeftModel.from_pretrained(model, s["start"], is_trainable=True) if s["start"] else get_peft_model(model, LoraConfig(r=s["r"], lora_alpha=s["alpha"], target_modules="all-linear", task_type="CAUSAL_LM"))
        if torch.cuda.is_available(): model.cuda()
    return model


def balance(kinds):
    """Two stops for one go would also teach "stop, whatever stands there" (29 Dec, test 43d: held-back stops +4.8, all three held-back goes -1.5). Each side gets the same total weight; the sum stays."""
    n = {k: kinds.count(k) for k in ("stop", "go")}; return {k: round((n["stop"] + n["go"]) / (2 * v), 4) for k, v in n.items()} if all(n.values()) else {}


def main(s):
    import torch
    from torch.utils.checkpoint import checkpoint
    s = FIXED | s; torch.manual_seed(s["seed"]); D = json.loads(Path(s["pairs"]).read_text("utf-8")); fork = lambda p: p["kind"] in ("stop", "go"); learn, back = D["learn"], [p for f in (False, True) for p in [q for q in D["held"] if fork(q) == f][:s["look"]]]; assert learn, "nothing to learn from"; t0 = time.time(); model = load(s); dev = next(model.parameters()).device; kind = dev.type; old = s["half"] == "f16" and kind == "cuda"; half = torch.float16 if old else torch.bfloat16; scaler = torch.amp.GradScaler(init_scale=2.**14, enabled=old)      # small numbers would vanish in f16, so they are enlarged for the way back
    params = {n: p for n, p in model.named_parameters() if p.requires_grad}; assert params and all("lora_" in n for n in params) and not any("vision" in n for n in params), "something other than the add-on would be trained"
    sorts = {str(p.dtype) for p in params.values()}; [setattr(p, "data", p.data.float()) for p in params.values()]; first = {n: p.detach().cpu().clone() for n, p in params.items()}; assert not s["start"] or all(p.count_nonzero() for p in first.values()), "the add-on to go on from was not loaded: its places have other names here"; say("the add-on came as", sorts, "and learns in full precision (a step is far smaller than the last digit of bf16)")
    say(f"model ready in {(time.time() - t0) / 60:.1f} minutes, {sum(p.numel() for p in params.values()):,} trained numbers in {len(params) // 2} places")
    HEAD, kept, catch, C = model.get_output_embeddings(), [], [False], getattr(model.config, "text_config", model.config); times, soft = getattr(C, "output_multiplier", None) or 1., getattr(C, "final_logit_softcapping", None)

    def only_first(module, args):      # the word table is built for the wanted places only, in slices
        if catch[0]: kept.append(args[0]); return (args[0][:, :1],)
    HEAD.register_forward_pre_hook(only_first)

    def part(h, want):
        t = torch.nn.functional.linear(h.to(HEAD.weight.dtype), HEAD.weight, HEAD.bias).float() * times; t = soft * torch.tanh(t / soft) if soft else t; return torch.nn.functional.cross_entropy(t, want, reduction="none")

    def forward(ask, said, grad, use):
        x = torch.tensor([ask + said], device=dev); a, n = len(ask) - 1, len(said)
        with torch.set_grad_enabled(grad), torch.autocast(kind, dtype=half, enabled=kind == "cuda"):
            kept.clear(); catch[0] = True
            try: model(input_ids=x, attention_mask=torch.ones_like(x))
            finally: catch[0] = False
            assert kept and all(k.shape == kept[0].shape for k in kept), f"the word table was used {len(kept)} times, on {[tuple(k.shape) for k in kept]}"      # Unsloth asks it twice for the same words
            h = kept[-1][0][a:a + n]; kept.clear(); return use(h)

    def loss_of(ask, said, grad=False):      # average loss of the words the model wrote; the question is not trained on
        want = torch.tensor(said, device=dev); return forward(ask, said, grad, lambda h: torch.cat([checkpoint(part, u, v, use_reentrant=False) if grad else part(u, v) for u, v in zip(h.split(256), want.split(256))]).mean())

    def fork_of(p, grad=False):      # stop or go: one pass gives both, as sums -> (good, bad)
        stop, go = (p["good"], p["bad"]) if p["kind"] == "stop" else (p["bad"], p["good"]); assert len(go) == 1 and go[0] != stop[0]
        a, b = forward(p["ask"], stop, grad, lambda h: (part(h, torch.tensor(stop, device=dev)).sum(), part(h[:1], torch.tensor(go, device=dev)).sum())); return (a, b) if p["kind"] == "stop" else (b, a)

    def now(p): a, b = fork_of(p) if fork(p) else (loss_of(p["ask"], p["good"]), loss_of(p["ask"], p["bad"])); return a.item(), b.item()

    def learn_from(p, was, much=1., weight=None):      # one pair -> its gradient is added; (right, other, pair loss)
        if fork(p): good, b = fork_of(p, True); bad = b.item()
        else:
            good = loss_of(p["ask"], p["good"], True)
            with torch.no_grad(): bad = loss_of(p["ask"], p["bad"]).item()
        l, w = pull(good.item(), bad, *was, p.get("scale", s["scale"])); w = (w if weight is None else weight) * s["pull"]; g = good.item()
        if fork(p): scaler.scale((good * (s["plain_weight"] + w) - b * w) * much).backward(); return g, bad, l
        scaler.scale(good * (s["plain_weight"] + w) * much).backward(); del good
        if w > 1e-3: b = loss_of(p["ask"], p["bad"], True); scaler.scale(-b * w * much).backward()
        return g, bad, l

    model.eval(); p = min(learn, key=lambda p: (fork(p), len(p["ask"]) + len(p["good"]))); x = torch.tensor([p["ask"] + p["good"]], device=dev)
    with torch.no_grad(), torch.autocast(kind, dtype=half, enabled=kind == "cuda"): own = model(input_ids=x, attention_mask=torch.ones_like(x), labels=torch.tensor([[-100] * len(p["ask"]) + p["good"]], device=dev)).loss.item()
    mine = loss_of(p["ask"], p["good"]).item(); say(f"loss of one try {mine:.4f}, by the model itself {own:.4f}"); assert abs(mine - own) < .01 * max(1, own), "my loss is not the model's loss"
    t1 = time.time(); before = [now(p) for p in learn]; start = [now(p) for p in back]; say(f"reference: {len(before)} pairs in {(time.time() - t1) / 60:.1f} minutes, right tries {mean([a for a, _ in before]):.4f}, others {mean([b for _, b in before]):.4f}")

    def look():
        """Held-back problems. worse: how much unlikelier the long right tries became. lead: evidence for the right way, mean over all; every sort is printed by itself."""
        if not back: return 0., 0., {}
        model.eval(); L = [(p, *now(p), *o) for p, o in zip(back, start)]; model.train(); X = lambda v: [p.get("scale", s["scale"]) * ((g0 - g) - (b0 - b)) for p, g, b, g0, b0 in v]; sorts = {}; worse = mean([g - g0 for p, g, _, g0, _ in L if not fork(p)])
        for name, v in (("right/wrong", [x for x in L if not fork(x[0])]), ("stop", [x for x in L if x[0]["kind"] == "stop"]), ("go", [x for x in L if x[0]["kind"] == "go"])):
            if v: x = X(v); sorts[name] = round(mean(x), 3), sum(e > 0 for e in x), len(x)
        say(f"   held back: long right tries {worse:+.4f}, evidence for the right way (mean, grown in, of) {sorts}"); return worse, mean(X(L)), sorts
    plan = order(len(learn), s["pack"], s["passes"], s["seed"]); opt = torch.optim.AdamW(params.values(), lr=s["rate"], weight_decay=.0); model.train(); t1, seen, ended, every, steps = time.time(), [], "all steps done", max(1, len(plan) // 4), 0; lost = 0; result = (0., 0., {}); much, looked = {True: 1., False: 1.}, 0.
    even = balance([p["kind"] for p in learn]); say(f"stop and go push equally hard: {even}") if even else None
    if len({fork(p) for p in learn}) == 2:      # a decision is one word, a try thousands: unweighed, one sort would drown the other
        def push(p, was, m=1.):      # how hard one pair pushes. An old card's numbers end at 65,504: a pair that runs over is made smaller until it fits (29 Dec: it gave nan, and the weight silently stayed 1)
            while True:
                learn_from(p, was, m, .5); g = sum(float(q.grad.float().pow(2).sum()) for q in params.values() if q.grad is not None) ** .5 / m; opt.zero_grad(set_to_none=True)
                if g < float("inf") or m < 1e-5: return g
                m /= 8
        size = {}
        for f in (True, False):
            v = sorted(g for i in [i for i, p in enumerate(learn) if fork(p) == f][:4] for g in [push(learn[i], before[i])] if 0 < g < float("inf")); assert v, "the two sorts of lessons cannot be weighed against each other"; size[f] = v[len(v) // 2]
        much[True] = size[False] / size[True]
        say(f"one decision pushes {size[True] / max(size[False], 1e-30):.1f} times as hard as one long pair, so it counts {much[True]:.4f}")
    t1 = time.time(); boost, fresh, met, first_pass = 1., [], set(), max(1, len(plan) // s["passes"])
    for k, pack in enumerate(plan):
        for g in opt.param_groups: g["lr"] = s["rate"] * boost * min(1, (k + 1) / max(1, round(.1 * len(plan)))) * (1 - .9 * k / len(plan))
        for i in pack:
            seen.append(learn_from(learn[i], before[i], much[fork(learn[i])] * even.get(learn[i]["kind"], 1.) / len(pack)))
            if i not in met and not fork(learn[i]): fresh.append(learn[i].get("scale", s["scale"]) * ((before[i][0] - seen[-1][0]) - (before[i][1] - seen[-1][1])))
            met.add(i)
        if s["lead"] and k % 3 == 2 and k < first_pass and len(fresh) > 3:
            have, want, was = mean(fresh[-6:]), s["lead"] * (k + 1) / first_pass, boost; boost = steer(boost, have, want, s["top"] / s["rate"]); say(f"   pairs met for the first time are {have:+.3f} ahead, wanted by now {want:.3f}: rate {s['rate'] * boost:.1e}" + (" (changed)" if boost != was else ""))
        scaler.unscale_(opt); size = torch.nn.utils.clip_grad_norm_(params.values(), 1.); assert old or torch.isfinite(size), "the training blew up"; lost += not torch.isfinite(size).item(); scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True); steps += 1; per = (time.time() - t1) / steps
        say(f"step {steps} of {len(plan)}: right {mean([a for a, _, _ in seen[-16:]]):.4f}, other {mean([b for _, b, _ in seen[-16:]]):.4f}, pair loss {mean([c for *_, c in seen[-16:]]):.3f}, {per:.0f} s per step")
        if steps % every == 0 or steps == len(plan):
            t2 = time.time(); result = look(); looked += time.time() - t2
            if result[0] > s["worse"]: ended = "stopped: right tries of other problems became unlikelier"; break
        if time.time() - t1 + per > s["minutes"] * 60: ended = "stopped by the time limit"; result = look(); break
    spent = time.time() - t1 - looked; assert lost <= .2 * steps + 1, f"{lost} of {steps} steps were lost"; assert all(torch.isfinite(q).all() for q in params.values()) and any(q.count_nonzero() for n, q in params.items() if "lora_B" in n), "the add-on is empty or broken"
    own = lambda e: sum(float(first[n].pow(2).sum()) for n in params if f"lora_{e}" in n); moved = {e: (sum(float((q.detach().cpu() - first[n]).pow(2).sum()) for n, q in params.items() if f"lora_{e}" in n) / (own(e) or 1.)) ** .5 for e in "AB"}; say("the add-on moved, as a share of its own size:", {k: f"{v:.3f}" for k, v in moved.items()}); assert moved["A"] > 0 and moved["B"] > 0, "nothing was learned"
    [setattr(q, "data", q.data.to(half)) for q in params.values() if s["start"] and kind == "cuda" and not old]; shutil.rmtree(s["out"], ignore_errors=True); model.save_pretrained(s["out"]); names = lambda d: sorted(safe_open(Path(d, "adapter_model.safetensors"), "pt").keys()); from safetensors import safe_open; assert not s["start"] or names(s["out"]) == names(s["start"]), "the new add-on names its places differently"; done = dict(settings=s, steps=steps, planned=len(plan), ended=ended, minutes=round((time.time() - t1) / 60, 1), pair_loss=[mean([c for *_, c in seen[:8]]), mean([c for *_, c in seen[-8:]])], held_right=result[0], held_lead=result[1], held_sorts=result[2], speed=sum(cost(learn[i]) for pack in plan[:steps] for i in pack) / max(1., spent), moved=moved, weight_of_a_decision=much[True], boost=boost, fresh_lead=mean(fresh[-6:]), memory=torch.cuda.max_memory_reserved() / 2**30 if kind == "cuda" else 0)
    Path(s["out"], "done.json").write_text(json.dumps(done, indent=1), "utf-8"); say(f"FIT DONE: {steps} steps, {ended}, {done['minutes']} minutes, pair loss {done['pair_loss'][0]:.3f} -> {done['pair_loss'][1]:.3f}, evidence on held-back problems {result[1]:+.3f}, memory {done['memory']:.0f} GiB"); return done


if __name__ == "__main__": main(json.loads(Path(sys.argv[1]).read_text("utf-8")))
