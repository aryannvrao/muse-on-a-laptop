"""Which keep-or-drop rule lets a loop without a human grow, on one Kaggle week (1,100 runs) and one training per round? python keep_rule.py
Invented world, not Muse: a training changes the log-odds of solving a job by N(m, 0.3). m comes from the meta-analysis 2612.14864 (+0.23, then +0.07, +0.03, +0.03 a round on fixed tasks) or is set to other cases.
A run tells 0.15 of a full unit of information about the log-odds (jobs of mixed difficulty). Old and new version practise side by side on the same NEW jobs, so practice runs are the test as well ("free test").
MARK, written before the first run (27 December, 21:36): after 12 weeks the free test is at least 0.3 better than the strict one in the steady world, and below the start in at most 5% of the lives in the world where training is worth nothing on average."""
import sys
import numpy as np

INFO, RUNS, S0 = .15, 1100, .3
WORLDS = {"steady +0.20": lambda r: .20, "as published, runs dry": lambda r: (.23, .07)[r] if r < 2 else .03, "worth nothing": lambda r: 0., "harmful -0.10": lambda r: -.10}


class Belief:
    """Gaussian belief about every version (0 = start) and the difficulty of the week's jobs (last place)."""
    def __init__(s, lives, versions):
        s.m, s.C, s.a = np.zeros((lives, versions + 1)), np.zeros((lives, versions + 1, versions + 1)), np.arange(lives)
    def child(s, new, parent, mean=.1, sd=.3):
        s.m[s.a, new] = s.m[s.a, parent] + mean; row = s.C[s.a, parent].copy()
        s.C[s.a, new] = row; s.C[s.a, :, new] = row; s.C[s.a, new, new] = row[s.a, parent] + sd ** 2
    def week(s): s.m[:, -1] = 0; s.C[:, -1] = 0; s.C[:, :, -1] = 0; s.C[:, -1, -1] = 25
    def see(s, v, y, var):
        h = s.C[s.a, v] + s.C[:, -1]; S = h[s.a, v] + h[:, -1] + var; k = h / S[:, None]
        s.m += k * (y - s.m[s.a, v] - s.m[:, -1])[:, None]; s.C -= k[:, :, None] * h[:, None, :]


def live(rule, drift, weeks=12, lives=2000, seed=1, bias=0.):
    """bias: the judge likes every new version by this much without it being better (a hole in the judge, or luck of a known job set)."""
    rnd, K = np.random.default_rng(seed), 2 * weeks + 3; B, true, a = Belief(lives, K), np.zeros((lives, K)), np.arange(lives); lead = np.zeros(lives, int); old = np.full(lives, -1); kids = []; seen = np.zeros((lives, K)); n = 0; path = []
    for w in range(weeks):
        if rule == "strict":                      # 400 of the week's runs only for the test, 95% needed
            n += 1; gain = rnd.normal(drift(w) * ((RUNS - 400) / RUNS) ** .5, S0, lives); d = gain + bias + rnd.normal(0, (2 / (200 * INFO)) ** .5, lives)
            true[:, n] = true[a, lead] + gain; lead = np.where(d > 1.96 * (2 / (200 * INFO)) ** .5, n, lead); path.append(true[a, lead].mean()); continue
        arms = [lead] + [np.full(lives, k) for k in kids] + ([np.where(old >= 0, old, lead)] if rule == "memory" else [])
        B.week(); easy = rnd.normal(0, .3, lives); var = len(arms) / (RUNS * INFO)
        for v in arms: B.see(v, true[a, v] + bias * (v > 0) + easy + rnd.normal(0, var ** .5, lives), var)
        if rule == "take all" and kids: lead = np.full(lives, kids[-1])
        elif kids:
            if rule == "careful":
                k = kids[0]; d = B.m[:, k] - B.m[a, lead]; sd = np.sqrt(np.maximum(B.C[:, k, k] + B.C[a, lead, lead] - 2 * B.C[a, lead, k], 1e-9)); lead = np.where(d > .84 * sd, k, lead)
            else:
                M = np.stack([B.m[a, v] for v in arms], 1); o = np.argsort(-M, 1); A = np.stack(arms, 1); lead2 = A[a, o[:, 0]]; second = A[a, o[:, 1]]
                sd = np.sqrt(np.maximum(B.C[a, lead2, lead2] + B.C[a, second, second] - 2 * B.C[a, lead2, second], 1e-9)); close = (M[a, o[:, 0]] - M[a, o[:, 1]] < .84 * sd) & (second != lead2); old = np.where(close, second, -1); lead = lead2
        path.append(true[a, lead].mean()); kids = []
        if w < weeks - 1:
            for _ in range(2 if rule == "two children" else 1): n += 1; true[:, n] = true[a, lead] + rnd.normal(drift(w), S0, lives); B.child(np.full(lives, n), lead); kids.append(n)
    end = true[a, lead]; return end.mean(), (end < -.02).mean(), np.quantile(end, .1), path


RULES = "take all", "strict", "careful", "free test", "memory", "two children"
if __name__ == "__main__":
    pts = lambda x: 100 / (1 + np.exp(-x)) - 50
    for bias in (0., .15):
        print(f"\njudge {'fair' if not bias else 'with a hole: every new version looks +0.15 better'} | gain in log-odds after 12 weeks (points if half the jobs were solved at the start), share of lives below the start, worst tenth")
        for name, d in WORLDS.items():
            print(name)
            for r in RULES: m, low, q, p = live(r, d, bias=bias); print(f"   {r:13} {m:+.2f} ({pts(m):+5.1f})  below start {low:4.0%}  worst tenth {q:+.2f}   after 4 / 8 weeks {p[3]:+.2f} / {p[7]:+.2f}")
