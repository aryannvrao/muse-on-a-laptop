# The self-improvement loop (27 December, 12:56)
**State:** built and tested with a made-up model (9 tests); never run with Muse. Files: `muse-harness/lab/evolve.py` (round, ledger, meter), `selfwork.py` (Muse changes its own harness), `loop.py`, `replay.py`, `gate.py`, `tape.py`.
**One round (one Kaggle night):** failures of the best harness -> Muse proposes changes -> dry play -> old and new from the same forks -> winner and best on NEW jobs -> keep or not -> ledger. From round 2 on, two improvers work on the same start: Muse in the first harness and Muse in the best one. That shows directly whether the improving itself improves.
**Locked:** safety.py, engine, exams, judge, recorder; changed lines may not touch protection or start programs in another way; at most 60 lines; no job names; tests as before. Runs only on Kaggle. Nothing enters the Muse app without a look at the difference and the user's yes.

## Can it be exponential?
Toy calculation [scratchpad grow/sim.py; its numbers are assumptions], gain per round in log-odds, rounds 1 / 10 / 30:
| Loop | 1 | 10 | 30 |
|---|---|---|---|
| only the program, fixed tasks | 0.30 | 0.07 | 0.00 |
| + much better proposals | 0.30 | 0.00 | 0.00 |
| + new hard tasks | 0.30 | 0.30 | 0.30 |
| + new hard tasks + better proposals | 0.30 | 0.47 | 0.30 |
So better proposals alone only use up the same pool sooner. Steady gains need a refill: harder tasks and training of the weights. Growing gains need a refill that grows, too: a better base, more graphics hours, or cheaper tests.
**Papers read:** AIDE2 2609.26457: 8 days on its own, seven improvements kept, gains carry over to four outside tests and to other models (Gemini 3 Flash in the improved agent 1858 against Fable 5 in the first one 1796 on ALE-Bench, same budget); whether the improved agent is the better improver stayed open (3 seeds). Recurva 2612.29132: 28.47 -> 42.87 on CyberGym where a program gives feedback, nothing on Harvey LAB; gains limited by headroom; keep-or-not decisions lay within the noise. 2609.15802: speeding up depends on the product of the feedback strengths. **None of them shows a growing rate.**
**Meter** (evolve.growth): gain per GPU hour on new jobs, factor r per round. Simulated with first gain 4 points and spread 5 points: true r = 1.15 is recognised after 12 rounds in 85%, after 20 in 100%; r = 0.7 only in 15% after 20, wrong calls at most 3%. 12 rounds of 8 h = about 96 h = 2 to 3 weeks of Kaggle.
**Order:** 28b -> 29a (do recordings repeat? mark 80%) -> round 1 by hand -> evolve.py on Kaggle -> refill with terminal practice (30a, 30b) -> right/wrong pairs of the rounds into the training.
