"""Attack on keep_rule.py: its spread of 0.3 is the spread BETWEEN published studies, not the luck of one training in one loop. Growth from picking lucky trainings is then an illusion.
Same lives with a spread of 0.1 and 0.05; the rule still believes 0.3 (wrong) or knows the truth. Also: only 300 runs a week instead of 1,100."""
import numpy as np, keep_rule as k
pts = lambda x: 100 / (1 + np.exp(-x)) - 50
real = k.Belief.child
for runs in (1100, 300):
    k.RUNS = runs if runs > 400 else 700; strict_ok = runs > 400
    k.RUNS = runs
    for s in (.1, .05):
        k.S0 = s
        for prior in (.3, s):
            k.Belief.child = lambda self, new, parent, mean=.1, sd=.3, p=prior: real(self, new, parent, .05 if p < .3 else .1, p)
            print(f"\n{runs} runs a week, true spread {s}, rule believes {prior}")
            for name, d in k.WORLDS.items():
                out = []
                for r in ("take all", "strict", "careful", "free test", "memory", "two children"):
                    if r == "strict" and not strict_ok: continue
                    m, low, q, p = k.live(r, d, lives=1500); out.append(f"{r} {m:+.2f} ({pts(m):+.0f}; {low:.0%})")
                print(f"  {name:22}", " | ".join(out))
