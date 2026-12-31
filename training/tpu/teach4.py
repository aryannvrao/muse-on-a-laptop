"""Lessons for Muse on the rented chip, with the pieces of school.py (nods, critic, marks). Flights hold texts of about the same length. What every thought was worth is read once, from the Muse that thought it; then only the learning passes are left."""
import collections, math, random, time
import torch, home, school, muse4 as M
mean = school.mean; size = lambda x: len(x["ids"]) + sum(len(w) for _, w in x["probes"]); key = lambda x: (x["id"], x["take"])


def flights(L, b, seed): S = sorted(L, key=size); F = [S[i:i + b] for i in range(0, len(S), b)]; random.Random(seed).shuffle(F); return F


def read(net, add, L, b=2, say=None):
    """-> {(problem, take): (chance of every word, chances of the probes)}"""
    out, t = {}, time.time()
    for k, F in enumerate(flights(L, b, 0)):
        out |= {key(x): y for x, y in zip(F, M.step(net, add, F, None)[0])}
        if say and time.time() - t > 60: t = time.time(); say(f"read {len(out)} of {len(L)}")
    return out


def worth(L, before, O, kind, lam=.7, critic=None):
    """One weight per word: marks = right or wrong, less how often the others were right, the same for the whole thought; nods = by how much each passage changed the expected end"""
    V = {key(x): school.values(x, before[key(x)][1]) for x in L}
    if kind == "nods" and critic is None: critic = school.Critic(); [critic.add(V[key(x)], O[key(x)], x["room"], x["right"]) for x in L]; critic.fit()
    f = lambda x: [x["right"] - O[key(x)]] * (len(x["probes"]) - 1) if kind == "marks" else school.nods(critic(V[key(x)], O[key(x)], x["room"], x["right"]), lam); return {key(x): school.spread(x, f(x)) for x in L}, critic


def teach(net, L, W, rate=2e-4, r=16, seed=1, b=2, gather=1, anchor=.05, least=.03, add=None, opt=None, say=print, until=None):
    """One pass over the thoughts -> the add-on, its optimizer and the size of every push. gather: so many flights make one push."""
    add = add or home.fresh_add_on(net.shape, r, "cpu", seed); P = [p for v in add.values() for q in v.values() for p in q]; opt = opt or torch.optim.AdamW(P, lr=rate, weight_decay=0.); L = [x for x in L if mean([w * w for w in W[key(x)]]) ** .5 >= least]; F = flights(L, b, seed); push, t0, n, last = [], time.time(), 0, time.time()
    for k, f in enumerate(F):
        M.step(net, add, f, [[(w + anchor) / 1000 / gather for w in W[key(x)]] for x in f]); n += sum(map(size, f))
        if (k + 1) % gather == 0 or k + 1 == len(F):
            for g in opt.param_groups: g["lr"] = rate * min(1, (k + 1) / (4 * gather)) * (1 - .9 * k / len(F))
            push.append(float(torch.nn.utils.clip_grad_norm_(P, 1.))); assert math.isfinite(push[-1]), "the training blew up"; opt.step(); opt.zero_grad(set_to_none=True)
        if time.time() - last > 60: last = time.time(); say(f"flight {k + 1} of {len(F)}, {n / (last - t0):.0f} words a second, push {mean(push[-8:]):.3f}", net.used())
        if until and time.time() > until: say("lesson stopped by the clock"); break
    return add, opt, push


def proof(L, before, after, O):
    """Held-back problems: by how much would the right answers go up, judged by which of Muse's own thoughts became likelier? (first order: (right - others) x change of the thought's chance, one word counts at most 2) -> per problem"""
    by, drift = collections.defaultdict(list), []
    for x in L: d = (after[key(x)][0] - before[key(x)][0]).clamp(-2, 2); by[x["id"]].append(float(d.sum()) * (x["right"] - O[key(x)])); drift.append(float(d.sum()))
    V = [mean([mean(school.values(x, s[key(x)][1])[1:]) for x in L]) for s in (before, after)]; return {i: mean(v) for i, v in by.items()}, mean(drift), V


def t(v): m = mean(v); sd = (sum((e - m) ** 2 for e in v) / max(1, len(v) - 1)) ** .5; return m, m / (sd / len(v) ** .5 + 1e-12)
