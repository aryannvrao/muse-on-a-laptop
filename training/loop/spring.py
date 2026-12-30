"""Where should the next week of the loop go? python spring.py
A loop is a set of wells (practice on given tasks, harder tasks of its own, its agent program, outside add-ons, a new base model). A round takes a share k of what is left in one well.
Every gain may refill the wells (a stronger Muse makes harder tasks and better changes): one unit gained brings R units of new water. Closed loop: everything it can ever gain = first water / (1 - R). R under 1 dries up, 1 = steady, over 1 = exponential.
Inflow from outside (new open models, faster cards, other people's add-ons) keeps it going for ever: gain per round = inflow / (1 - R).
Invented worlds, all numbers drawn by lot, not Muse. The judge errs by 0.15 log-odds (about 1,100 runs), a gain is kept at 80% certainty.
MARK, written before the first run (27 December, 21:46): the learning rule brings at least 20% more after 26 rounds than taking turns, on average over the worlds, and more than the simple rule "stay with a well while it gives". Otherwise the simplest good rule is used."""
import numpy as np
NOISE, LUCK, WELLS, REST = .15, .05, 5, 8


def worlds(n, rnd, R=None, inflow=.01, dry=0.):
    S = rnd.exponential(.4, (n, WELLS)); k = rnd.uniform(.2, .7, (n, WELLS)); M = rnd.exponential(1, (n, WELLS, WELLS)); r = rnd.uniform(0, 1, n) if R is None else np.full(n, R)
    if dry: S *= rnd.random((n, WELLS)) > dry          # wells that never held anything and never fill
    M *= (S > 0)[:, :, None]
    M *= (r / np.maximum(M.sum(1).mean(1), 1e-9))[:, None, None]; return S, k, M, rnd.exponential(inflow, (n, WELLS)) * (S > 0) if inflow else np.zeros((n, WELLS))


def live(rule, rounds=26, n=4000, seed=3, mean=True, **w):
    rnd = np.random.default_rng(seed); S, k, M, I = worlds(n, rnd, **w); S = S.copy(); a, got, path = np.arange(n), np.zeros(n), []; m, v = np.full((n, WELLS), .12), np.full((n, WELLS), .12 ** 2); now, idle, rest = np.zeros(n, int), np.zeros((n, WELLS), int), np.zeros((n, WELLS), int); rnd = np.random.default_rng(seed + 1)
    for t in range(rounds):
        if rule == "one well only": j = np.zeros(n, int)
        elif rule == "taking turns": j = np.full(n, t % WELLS)
        elif rule == "stay while it gives": j = now
        elif rule == "turns, empty ones rest":      # after two empty rounds in a row a well sits out the next REST turns
            order = (now[:, None] + np.arange(WELLS)) % WELLS; free = rest[a[:, None], order] <= 0; j = order[a, np.where(free.any(1), free.argmax(1), 0)]
        elif rule == "learning": j = (m + np.sqrt(v) * rnd.normal(size=m.shape)).argmax(1)
        elif rule == "best guess": j = m.argmax(1)
        else: j = (k * S).argmax(1)              # knows everything: the upper limit
        x = k[a, j] * S[a, j] + rnd.normal(0, LUCK, n); y = x + rnd.normal(0, NOISE, n); keep = y > .84 * NOISE if rule != "knows all" else x > 0
        got += keep * x; take = keep * np.maximum(x, 0); S[a, j] -= take; S = np.maximum(S + M[a, :, j] * take[:, None], 0) + I
        g = v[a, j] / (v[a, j] + NOISE ** 2); m[a, j] += g * (y - m[a, j]); v[a, j] *= 1 - g; m[a, j] *= np.where(keep, .7, 1); v += .03 ** 2       # a well that gave holds less; every well may have changed meanwhile
        if rule == "turns, empty ones rest": rest -= 1; idle[a, j] = np.where(keep, 0, idle[a, j] + 1); out = idle[a, j] >= 2; rest[a, j] = np.where(out, REST, rest[a, j]); idle[a, j] = np.where(out, 1, idle[a, j]); now = (j + 1) % WELLS
        else: now = np.where(keep, now, (now + 1) % WELLS)
        path.append(got.mean() if mean else np.median(got))
    return got, path


RULES = "one well only", "taking turns", "turns, empty ones rest", "stay while it gives", "best guess", "learning", "knows all"
if __name__ == "__main__":
    for name, w in (("worlds drawn by lot (R 0 to 1, small inflow)", {}), ("the same, 4 of 10 wells dry for ever", dict(dry=.4)), ("closed, R = 0", dict(R=0., inflow=0)), ("closed, R = 0.5", dict(R=.5, inflow=0)), ("R = 0, with inflow", dict(R=0.)), ("R = 0.5, with inflow", dict(R=.5))):
        base, _ = live("taking turns", **w); print("\n" + name)
        for r in RULES: g, p = live(r, **w); print(f"   {r:22} after 4 / 13 / 26 rounds {p[3]:5.2f} {p[12]:5.2f} {p[25]:5.2f} | against taking turns {100 * (g.mean() / base.mean() - 1):+4.0f}% | better in {(g > base).mean():.0%}")
    print("\ntwo years, 104 rounds, taking turns: gain of the MIDDLE world in each half year (the average is ruled by a few exploding worlds)")
    for w in (dict(R=0., inflow=0), dict(R=.5, inflow=0), dict(R=.9, inflow=0), dict(R=0.), dict(R=.5), dict(R=.9)): p = live("taking turns", rounds=104, n=2000, mean=False, **w)[1]; print("  ", w, [round(float(p[i + 25] - (p[i - 1] if i else 0)), 2) for i in range(0, 104, 26)])
