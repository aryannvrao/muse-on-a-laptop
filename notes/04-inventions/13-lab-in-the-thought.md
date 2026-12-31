# The lab inside the thought (28 December, loop round 6)

[M] = measured on Muse's own recorded tries, [O] = from outside work, [G] = my guess. Not run with Muse yet; only with a stand-in.

## Where it comes from: the problems Muse never solves
9 of 43 practice problems were never solved in four tries. Their unfinished thoughts are not empty. Muse plays small cases by hand, for thousands of words:
- 808/E: it wants a random brute force to check its idea, then writes "We cannot run here?" and does it in its head.
- 1198/D: a simple method is on the table in the first percent of the thought. At the end it still looks for a counterexample "via brute mental search for small grids".
- 1404/B: it notes that it can't run a program and plays the game on paper trees.

In numbers [M]: such wishes for a machine stand in 36 of 46 unfinished thoughts (and in 91 of 115 solved ones: it is a habit, not a sign of failure). The third test by hand comes after about 4,400 words in unfinished thoughts and leaves 11,600 words. The bell defined below rings in 33 of 46 unfinished thoughts and on 21 of the 22 problems that Muse failed at least once.

## Why our old workbench died, and why that says little
bench.py (28 December, 07:01, dead by its mark: 67.5 against 68.1%) had a flaw in the design: before every experiment Muse had to end its thought, and the next round saw only 200 words of notes. So an experiment cost the whole thought, and Muse made 0.5 per problem. That is not how one works with a machine.

## The idea
The thought is only paused. At the third test by hand one sentence and an open program are written into the thought. Muse writes the program, the machine runs it (10 seconds, no network, user without rights), what it prints goes into the thought, and Muse thinks on with everything it knew. It may run up to four programs.

## Test: lab.py, first part of notebook 45
Both arms start from the same place of the same thought and have the same words left: once Muse simply thinks on, once with the machine. The old end of the thought is not used, so luck is not mistaken for an effect.

**Marks, fixed before any run**
- WORKS: at least 60% of the first programs run and print something.
- ALIVE: at least 8 points more solved, and more in 90% of the draws, on problems failed at least once. Needs 20 problems.
- HARM: more than 5 points fewer on problems that were always solved.

## Attacked in round 7 (28 December, 20:55), before any run
- **Waiting for the wrong card.** The first test stood behind the big training and wanted 80 GB. It needs neither: the small Muse file (16.2 GiB) and fresh thoughts are enough. New: `lab_live.py`, notebook 46, for an A100 with 40 GB or an L4.
- **Problems chosen by the same tries that are compared** would flatter one arm. Now: the 22 problems that failed in this morning's practice, all thoughts new.
- **The end of the time favours short thoughts.** Now a pair starts only if it can end; above 5% cut-off pairs the verdict is UNSURE.
- **Muse's programs could have read the tests** (same machine). The folder is closed to them now.
- **How sure can it be?** [simulated] With 22 problems and 6 to 8 rounds (A100): a true gain of 15 points passes in 73 to 83%, 10 points in about 60%, no gain passes in 7 to 9%. With 2 rounds (L4): 46%, 34%, 7%. So an L4 run mostly shows whether the lab works at all, and a pass must be repeated once before anything goes into the app.
- **Still open:** a gain could come from the interruption alone. If it passes, the repeat gets a third arm: the same sentence, but no machine.

## If it is alive
1. **App:** Muse already has a machine there. The engine can already end a thought with a sentence of our choice, so the bell should need no new engine (read in engine.py, not tried).
2. **Lessons:** the same beginning, once solved with the machine and once not without it: right/wrong pairs on problems that so far taught nothing. They teach WHEN to stop brooding and try. This works in all tool work, not only in contests [G].
3. **With the race of thoughts:** the race helps on problems that Muse sometimes solves, the lab on those it never does [G].

## Outside
- **Not new (found on 30 December):** START ([2503.04625](https://arxiv.org/abs/2503.04625)) does the same with a hint in the thought: 50.0 -> 56.7 on AIME 24 without training, 66.7 with training. CoRT ([2510.20342](https://arxiv.org/abs/2510.20342)): +4.3 points on average and 30% fewer words with 800 examples. A simpler form for the app is tested in training/home/machine.py.
- OpenAI on o3 ([2502.06807](https://arxiv.org/abs/2502.06807)) [O]: trained with a machine, the model by itself wrote simple brute-force programs to check its fast ones.
- One search found no test of a forced experiment at the moment of doubt. That is no proof that there is none.

## Against it
- An experiment costs 300 to 1,000 words and may answer the wrong question.
- Muse was never trained on this exact form. Its own tools have another format, which may work better.
- A small case that fits is no proof; Muse may trust it too much. That would show as wrong programs.
- Exams without a machine (part of the index) gain nothing directly.
