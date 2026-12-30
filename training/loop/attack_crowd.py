"""Attack on crowd.py. python attack_crowd.py
A: a strong rival (race: all ideas get a few runs, the better half goes on, ..., last one kept if its estimate is good; best threshold chosen for it afterwards). B: worse worlds. C: how much must a point gained improve the next ideas before growth speeds up?"""
import numpy as np
from crowd import SPREAD, live, show


def race(ideas, bar, rounds=26, n=600, seed=1, runs=1000, ceiling=40., harder=.05, clash=.3, mean=-1., sd=2., load=0.):
    r = np.random.default_rng(seed); out = np.zeros((n, rounds))
    for l in range(n):
        total, m_kept = 0., 0
        for t in range(rounds):
            m = mean - harder * m_kept; e = r.normal(m, sd, ideas); steps = max(1, int(np.log2(ideas))) if ideas > 1 else 1; alive, S, W = np.arange(ideas), np.zeros(ideas), np.zeros(ideas)
            for s in range(steps + (ideas > 1)):
                each = runs / (steps + (ideas > 1)) / len(alive); v = 4 * SPREAD ** 2 / each; y = e[alive] + r.normal(0, v ** .5, len(alive)); S[alive] += y / v; W[alive] += 1 / v
                if len(alive) > 1: p = (S[alive] + m / sd ** 2) / (W[alive] + 1 / sd ** 2); alive = alive[np.argsort(-p)[:max(1, len(alive) // 2)]]
            i = alive[0]; post, sp = (S[i] + m / sd ** 2) / (W[i] + 1 / sd ** 2), (W[i] + 1 / sd ** 2) ** -.5
            if post > bar * sp: total += e[i] + r.normal(0, clash * m_kept ** .5) - load; m_kept += 1
            out[l, t] = ceiling * (1 - np.exp(-total / ceiling)) if total > 0 else total
    return out


if __name__ == "__main__":
    print("A. the rival as strong as I can make it (gain after 8 and 26 rounds)")
    R = {(k, b): race(k, b, n=250) for k in (1, 2, 4, 8, 16) for b in (0., .4, .84)}; bk = max(R, key=lambda q: R[q][:, 7].mean()); print("   best race:", bk, "->", round(R[bk][:, 7].mean(), 2), round(R[bk][:, 25].mean(), 2))
    for s in (.5, .65, .8): x, c = live(16, True, n=250, sure=s); print(f"   crossed, 16 ideas, certainty {s:.0%}: {x[:, 7].mean():.2f} {x[:, 25].mean():.2f} | against the best race {x[:, 7].mean() / R[bk][:, 7].mean():.1f} times after 8 rounds")
    print("\nB. worse worlds (crossed, 16 ideas | best race with 2 to 16 ideas)")
    for name, w in (("as before", {}), ("ideas disturb each other 3 times as much", dict(clash=1.)), ("most ideas harm: N(-2, 2)", dict(mean=-2.)), ("small effects: N(-0.5, 1)", dict(mean=-.5, sd=1.)), ("bad and small: N(-1, 1)", dict(mean=-1., sd=1.)), ("good ideas run out fast", dict(harder=.3)), ("300 runs a round", dict(runs=300)), ("ceiling 10 points", dict(ceiling=10.))):
        x, c = live(16, True, n=250, **w); q = max((race(k, b, n=120, **w)[:, :8] for k in (2, 4, 16) for b in (0., .84)), key=lambda q: q[:, 7].mean()); print(f"   {name:42} {x[:, 7].mean():5.1f} | {q[:, 7].mean():5.1f}   below the start after 8 rounds {(x[:, 7] < 0).mean():.0%}")
    print("\nC. crossed, 16 ideas: every point gained lifts the average new idea by c points (no ceiling in the first lines)")
    for ceil in (1e6, 40.):
        for c in (0., .02, .05, .1, .2): x, _ = live(16, True, n=120, rounds=16, smarter=c, ceiling=ceil); m = np.median(x, 0); g = np.diff(np.r_[0, m[3::4]]); print(f"   ceiling {'none' if ceil > 1e5 else 40:>4} c {c:4}: gain in rounds 1-4, 5-8, 9-12, 13-16:", *[f"{v:6.1f}" for v in g])
