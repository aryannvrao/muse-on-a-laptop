# The race of thoughts (28 December, loop round 5)

[M] = measured on Muse's own recorded tries, [S] = calculated from them, [O] = from outside work, [G] = my guess. Laptop speed passed on 28 December (four together 2.20 times as fast as one), not in the app.

**Warning (29 December):** 67.3 against 77.9% compares thoughts that nobody asked for an answer at the limit. The app does ask. So the gain in the app is unknown and probably smaller; only race_check.py on fresh problems, with the last call on both sides, decides.

**Fresh problems (30 December, last call on both sides, 3,000 words):** 29 problems: one thought 59.5%, first of two +3.7 (95% +0.3 to +7.8), first of four +2.6 (−3.4 to +8.6). The mark of +4 is not met. At 12,000 words not measured.

## What was wrong with the ideas so far
All rounds looked for better lessons. But the recorded tries already show something that needs no lesson: **46 of 56 failures are thoughts that never end [M].** Such a failure shows itself. So if several thoughts run for the same problem, nobody has to judge: the first one that ends is nearly always right.
We had thrown out relatives of this idea for good reasons: "voting among tries" and "a picking rule for repairs" are dead because a wrong repair looks like a right one. For long thinking that is not so, and there we had never looked.

## Result on the recorded practice (42 problems with four tries, no training) [M/S]
| | solved | time, one thought alone = 9.9 |
|---|---|---|
| one thought (today) | 67.3% | 9.9 |
| first of two | 74.5% | 11.6 |
| first of four | 77.9% (+10.6, 95% +5.2 to +17.1) | 13.3 |
| four, the others join after 3,000 words | 77.9% | 14.1 |
| rival: start again when a thought has not ended, up to 2 starts | 72.4% | 14.0 |

- **Measured on the laptop, 28 December 21:12 (engine v25, order 4-1-4-1, four different questions, 400 words each):** one thought 14.2 words a second, two together 19.6 (1.38 times), four together 31.2 (**2.20 times**): the mark of 1.8 is passed. The engine for four costs a single thought nothing (14.1). With these speeds the race solves the same 77.9% but takes 15.7 thousand words of time instead of 9.9 for one thought (+59%, about 18 instead of 12 minutes on such problems) [S]; 13.3 above was calculated with 2.6. Not measured: thoughts of 10,000 words, where all speeds are lower.
- The examples of a problem are assumed to catch 70% of the wrong programs [G]. Without any check four still reach 76.2%.
- Limit of 12,000 words instead of 16,000: 58.9 -> 68.3%.
- Exam problems (57, much harder), one try of Muse and one of its LongHorizon version: 18 and 20 solved alone, the first to end 21. Weak evidence, two different versions.

## Attack
1. **It costs time.** With the same clock for everybody four thoughts are worse (61% against 67%). It buys intelligence with 35 to 75% more minutes on hard problems.
2. **It is known.** First Finish Search, [2505.18149](https://arxiv.org/abs/2505.18149) [O]: on QwQ-32B with four thoughts 79.2 -> 81.2, 60.0 -> 59.9 and 69.2 -> 78.0 on three mathematics exams. So the gain is not certain everywhere.
3. 9 of 43 problems were never solved in four tries. The race does nothing for them.
4. 42 problems, and the idea came after seeing them. Needs fresh problems.
5. In tool work thoughts are short; there it will hardly ever start.

## What is ours
- The race is inside ONE step of a conversation: tools run only after there is a winner, no copies of folders.
- The others join only when the first thought gets long, so short work stays as fast as today. Two searches found no work that does this; that is no proof.
- A check may refuse an answer, then the race goes on. Thoughts ended by the limit wait in reserve.
- **For training:** with a race in the app the most valuable lessons are the problems Muse solves in 0 to 1 of 4 tries, not those it solves in 2 to 3 [G].

## Marks, fixed before any new data
1. **Fresh problems, free:** the first two tries of every problem in tonight's practice (race_check.py). HOLDS if +4 points or more and the interval leaves out 0.
2. Worth it if four together write at least 1.8 times as fast as one.
3. Both passed: ask the user whether it may go into the Muse app, as a switch.

## Built
muse-harness/race.py (not installed), tests/test_race.py (6 tests with a stand-in), training/ladder/race_check.py with a test. Data and calculation: training/ladder/race-of-28-december/.
