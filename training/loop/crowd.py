"""The crowd test: every practice run tries many ideas at once, each switched on by lot in half of the runs. python crowd.py
Why: a loop grows like an epidemic when every success brings more than one further success. Successes per success = ideas we can afford to test per success x chance that one works.
One after the other, every idea needs its own runs. Crossed, all ideas share all runs: the error of each is the same whether 1 or 30 are tested (single effects explained 92% of all 32 combinations of five agent parts, 2605.05716).
Invented world, all in points of solved tasks. A new idea helps by N(-1, 2): most do nothing or harm. A child of a kept idea: half its parent + N(-1, 1.5). Ideas disturb each other in pairs by N(0, 0.3). There is a ceiling. 1,000 runs a round, 38 points spread per run within a task.
MARKS, written before the first run (27 December, 22:00): (1) after 8 rounds at least twice the true gain of the best one-after-the-other plan with the same runs; (2) COMPOUNDING: rounds 5 to 8 bring at least as much as rounds 1 to 4 with a ceiling of 40 points and no help from a smarter Muse. Missed (2) = no exponential growth from this alone."""
import numpy as np
RUNS, SPREAD = 1000, 38.


def live(ideas, crossed, rounds=26, n=600, seed=1, runs=RUNS, ceiling=40., harder=.05, smarter=0., children=.5, clash=.3, mean=-1., sd=2., sure=.8, back=0.):
    """ideas tried per round; harder: every kept idea lowers the mean of new ones; smarter: every point gained raises it; children: share of the ideas that vary a kept one. -> true gain after each round [lives, rounds], kept ideas, successes per kept idea"""
    from statistics import NormalDist
    r, z = np.random.default_rng(seed), NormalDist().inv_cdf(sure); out, kids = np.zeros((n, rounds)), []; many = 0
    for l in range(n):
        E, J, got = np.zeros(0), np.zeros((0, 0)), 0.
        for t in range(rounds):
            m = mean - harder * len(E) + smarter * got; k = ideas; new = r.normal(m, sd, k)
            if len(E): c = r.random(k) < children; new = np.where(c, .5 * E[r.integers(len(E), size=k)] + r.normal(mean, .75 * sd, k), new)
            old = r.normal(0, clash, (k, len(E))); own = np.triu(r.normal(0, clash, (k, k)), 1); own = own + own.T
            seen = new + old.sum(1) + (.5 * own.sum(1) if crossed else 0)                       # what the test measures: the effect beside all kept ones and half of the others
            e = 2 * SPREAD / (runs / (1 if crossed else k)) ** .5; e = (e * e + (4 / runs * (new ** 2 / 4).sum() if crossed else 0)) ** .5
            y = seen + r.normal(0, e, k); w, w0 = 1 / e ** 2, 1 / sd ** 2; post, s = (y * w + m * w0) / (w + w0), (w + w0) ** -.5; keep = post > z * s
            if keep.any():
                a = np.flatnonzero(keep); J = np.block([[J, old[a].T], [old[a], own[np.ix_(a, a)]]]); E = np.concatenate([E, new[a]])
            total = E.sum() + J.sum() / 2; got = ceiling * (1 - np.exp(-total / ceiling)) if total > 0 else total; out[l, t] = got
        many += len(E)
    return out, many / n


def show(name, x, kept): m = x.mean(0); print(f"   {name:34} after 4 / 8 / 16 / 26 rounds {m[3]:5.1f} {m[7]:5.1f} {m[15]:5.1f} {m[25]:5.1f} | rounds 1-4 {m[3]:4.1f}, 5-8 {m[7] - m[3]:4.1f}, 9-12 {m[11] - m[7]:4.1f} | below the start {(x[:, -1] < 0).mean():.0%} | kept {kept:.0f}")


if __name__ == "__main__":
    print(f"error of one idea with {RUNS} runs: crossed {2 * SPREAD / RUNS ** .5:.1f} points, 16 one after the other {2 * SPREAD / (RUNS / 16) ** .5:.1f}")
    best = None
    for k in (1, 2, 4, 8, 16): x, c = live(k, False); show(f"one after the other, {k} ideas", x, c); best = x if best is None or x[:, 7].mean() > best[:, 7].mean() else best
    for k in (4, 8, 16, 32):
        x, c = live(k, True); show(f"CROSSED, {k} ideas", x, c); m = x.mean(0)
        if k == 16: print(f"   >>> mark 1: {m[7] / best[:, 7].mean():.1f} times the best other plan ({'met' if m[7] >= 2 * best[:, 7].mean() else 'MISSED'}); mark 2: {m[7] - m[3]:.1f} against {m[3]:.1f} ({'met' if m[7] - m[3] >= m[3] else 'MISSED'})")
