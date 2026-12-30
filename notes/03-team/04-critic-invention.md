# Attack on the second proposal: "Muse builds its own examiner"

Critic, 25 December, 03:48. Written before any result of scripts 30 and 32 or notebook 08 existed.
Marks: [M] measured, [W] worked out, [S] source, [G] guess. Measured here means: on the processor, with the data set's own open solutions and planted slips. No program of Muse was run.

## Verdict: test only with these changes

The idea is worth the test, and the text is honest about its limits. But as planned, both tests can be "passed" without showing anything, for two reasons: the planted slips are so easy that the printed examples find them, and the marks ignore how rare wrong programs are.

| | Change, most important first | State at 03:48 |
|---|---|---|
| 1 | Judge by **slips that survive the printed examples** (`critic/quiet-slips.json`, 56 slips in 19 tasks) | done by the inventor at 03:45 |
| 2 | **"Only run the printed examples"** as a third way, it costs no words | done |
| 3 | Tasks whose examiner produced nothing count as guessing | done |
| 4 | The hand-written answer rules do not count for the examiner | done, 21 tasks with one allowed answer count |
| 5 | `rival.count`: the second slip of a task overwrites the first | done at 03:48, checked with invented data |
| 6 | **Muse's ordinary program as the judge** on the same inputs. The recorded programs are there, so it costs nothing on the chip | **open** |
| 7 | Print **how many alarms would be true** if 1 of 10 programs is wrong, and the share of right examiners **without the check on printed examples** | **open** |
| 8 | "Worth it" only if the lead is at least 10 points **and** the 95% interval lies above 0; otherwise "not decided", not "NOT worth it" | **open** |

Script 32 may run as it is now. Notebook 08 should wait for point 6 only, because Muse's programs run nowhere else. Points 7 and 8 are pure counting and can be done afterwards from its printout.

## 1. Is the comparison with the rival fair?

**No. The strongest rival is missing, and it is free.**
- The two or three examples printed in the statement already catch 248 of 309 real slips (80%). They accept all 21 sound solutions of the tasks with one allowed answer (26 of 30 over all tasks, if nobody writes extra rules). Average: 88 to 90%. [M]
- Script 32 would have used the first slip of each task. There the examples catch 24 of 27. [M]
- An examiner that just meets its marks (70% usable, 90% and 90%) reaches 78% by the counting of rival.py. [W] It could beat Muse's reading by 10 points and still lose clearly to the examples.
- The source that the proposal cites for slow versions shows the same: on LeetCode their verdict agreed with the official one in 74%, the printed examples alone in 69%. On hard contest tasks it was 95% against 57% [S, [2305.14591](https://arxiv.org/html/2305.14591)]. So the examiner is worth something on hard tasks, and we test it on easy ones.

**One more normal answer is a stronger rival than the text says.** The text rejects it because "if two answers differ, nobody knows which is right". The same is true for the examiner. By notebook 06 about 90% of Muse's programs are right (kind rule) [M]. An examiner that just meets its marks is right for 70% x 85% = 60% of the tasks [W]. So the ordinary program would be the better judge, unless the examiner does much better than its marks.

**Muse's reading may be crippled by the cut at 650 words.** In run 20 the thinking of 78 of 80 answers about sound modules was cut off [M, other kind of task]. If most readings are cut here too, the test measures the cut. The new version stores for every answer whether it was cut. Please print the result for the uncut ones apart.

What is fair: the same words for a single program, the same slips in the same order, the same layout for sound and flawed programs.

## 2. Do the marks decide it with 30 tasks?

Simulated with pretended results, 4,000 rounds each [W]:

| Test R, true quality | passed | open | dead |
|---|---|---|---|
| clearly good (85% usable, 95% right, 96% refused) | 87% | 13% | 0% |
| exactly on the marks | 13% | 76% | 11% |
| clearly too weak (60%, 75%, 85%) | 0% | 36% | 64% |

Test R separates good from bad well enough. "85% right" and "accepts 90% of the sound programs" are nearly the same question, so it is one mark less than it looks.

The rival test is much weaker. It now counts 15 tasks with one allowed answer and 26 quiet slips (`checks/rival_power.py`, 6,000 rounds):

| True lead of the examiner | 95% of the results | "worth it" is printed |
|---|---|---|
| 0 | -17 to +17 | 12% |
| +5 | -13 to +23 | 31% |
| +10 | -8 to +28 | 49% |
| +20 | +1 to +39 | 85% |

The stricter slips are the right choice, but they cost certainty: with the old, easy slips it was about 13 points to each side, now it is about 17. The new text in rival.py says "known to about 10 points", which is one standard error, not the 95% range. Only a lead of about 20 points can be seen reliably tonight. Everything below should be printed as "not decided".

**The most likely false success: all marks passed, and still useless for daily work.** Take an examiner exactly on its marks (refuses 90% of the wrong programs, accepts 90% of the right ones) [W]:

| Wrong programs among all | Alarms that are true |
|---|---|
| 10% (Muse on these tasks) | 50% |
| 30% | 79% |
| 70% (hard tasks) | 95% |

Where Muse is good, every second alarm would hit a right program. For 80% true alarms it must accept about 97.5% of the right programs. Thirty sound programs cannot show that: even 30 of 30 allow a true rate of 89%. So the examiner makes sense for hard tasks, but it is tested on easy ones. Script 34 (Muse decides one small case by hand) goes at exactly this problem and is therefore more important than it looks.

## 3. Do planted slips say anything about Muse's own mistakes?

**Little. They are about five times louder.** Share of the valid official tests that fail [M]:

| | Median | fail under 5% of the tests |
|---|---|---|
| 309 planted slips | 85% | 15 (5%) |
| 19 real mistakes of Muse (notebook 06, without the 8 doubtful ones) | 16% | 6 (32%) |

- 3 of the 19 are only too slow. No examiner with small inputs finds those.
- The text expects "about 10 recorded failures" in notebook 08. There are 6 real ones among the 30 tasks.
- The plan after Saturday counts on 25 failures. If Muse solves 90% of the 110 tasks, there are about 11, and the inventor's own rule then says "no verdict". How good Muse is at the newer tasks is not known.

**Smallest test:** examiners for the 13 other tasks with a real mistake (`critic/own-mistake-tasks.json`, about 6 minutes of chip [G]), judged in notebook 08 together with the 6. Proposed mark: at least 12 of the 19 refused, at least 5 more than the printed examples alone catch, and at most 10% of the right programs refused. 12 of 19 still means only "between 41 and 81%", but it is the first number about the real thing.

## 4. Shared misunderstanding, and tasks known by heart

**Known by heart: this test cannot exclude it, so in the worst case all of a good result could come from it.** The newest of the 2,869 tasks is from 30 March 2025. The start text used in the scripts names 28 February 2026 as the end of Muse's knowledge. So the "newer tasks" are not new for Muse either. This helps the examiner, the reading and the 90% alike. It hurts most where the proposal wants to go: tasks nobody has seen.

**Smallest test:** 10 to 12 statements with one changed rule ("at most" becomes "less than", smallest becomes largest), so that the answer known by heart is wrong. A planted slip that matches the new rule delivers the right solution; a person or a second program must check it. If the share of right examiners falls by more than 20 points, it was memory.

**Shared mistakes: the test is too small.** With about 20 usable examiners perhaps 3 are wrong. "0 of 3 share the mistake" would allow anything up to 56%. Please print it without a conclusion.

**The printed examples hide the problem.** An examiner that misreads the task is mostly thrown out by them. Everyday requests rarely contain examples with answers. The honest number for daily use is the share of right examiners among all that run, before that check.

## 5. Is the expected gain right?

| Claim | My verdict | Why |
|---|---|---|
| Hard tasks, 0 to +5 points by 10 January | **too high, and the lower end is wrong** | see below. I would write -4 to +3 [G] |
| Hard tasks, +5 to +15 by spring | **without basis** | a lower end of +5 promises a success nobody has shown |
| The weights alone, 0 to +2 by 10 January | **too high** | the cited training brought +0.4 (74.5 to 74.9) with 50 steps on 8 large cards. Expect 0; the exam with 110 programs could not see +2 anyway |
| Changed code | holds as "open" | this is the strongest part |

- The 14 to 23 points of S* [S, 2502.14382] come mostly from things the proposal does not have: given example tests, 16 tries and repair rounds. The part that matches the proposal is the choice by tests the model wrote itself: **-0.7 points** by the paper's average (+1.5 if I average its four rows; the two do not fit together). Only its more careful version, which compares two programs on one chosen input, brought +3.7.
- The same paper that the proposal cites for "a 4B model improved its tests from 51 to 87%" [S, 2506.03136] also shows what these better tests were worth **as a judge** over 16 tries: 80.0 before, 80.6 after. The text leaves this out and concludes that the gain is in repairing with a judge. That number speaks against the core of the training plan: far better tests, almost no better result.
- The proposal's own source [S, 2609.09133] has untrained examiners making a model worse by 4 points. That belongs in the range.
- The 9B model that rose from 23.3 to 30.5% "with only 1,527 tasks" had before that learned from 8,418 worked examples written by much larger models [S, [2609.34359](https://arxiv.org/html/2609.34359)]. The text does not say so.
- "Ten times more training pairs" compares with a guessed number (a fifth newly solved), so it is a guess too.

## 6. Faults in the code that would change the verdict

Found in the first version; the state is that of 03:48.

| Where | Fault | Effect | State |
|---|---|---|---|
| `rival.count` | flawed programs of tasks without a working examiner were left out | with invented data +3 points became +10, "not worth it" became "worth it" [M] | repaired |
| `judge_quick.same` | used the inventor's hand-written rules for several allowed answers (9 of 30 tasks) | too good for daily use | repaired |
| `rival.count`, new | results are stored under the name of the task, so the second slip overwrites the first | 15 instead of 26 slips count; in invented data the reading fell from 58% to 27% of the flawed ones [M] | repaired |
| `rival.count`, new | a task without any written examiner has no field "one_answer" | stops with an error | repaired in `judge_quick.one` (read, not run) |
| `self_check`, `second_differs` | running out of time (20 s and 60 s for all inputs together) counts as "noticed" and "differs". Slow solutions are slow on purpose | the two signs "that need no truth" can be wrong in both directions. Run the unchanged slow solution first and skip the check if it needs more than a third of the time | **open** |
| `build` | fewer than 20 different inputs means "unusable". A task with one small number (`count-all-valid-pickup-and-delivery-options`) hardly has 20 small inputs [W] | 1 or 2 good examiners of 30 may count as failures, against the proposal | **open** |
| test O | uses only inputs that the slow solution could answer, although it needs no slow solution | O looks worse than it is | **open** |
| test O | counts only slips that the official tests notice; 27 of 336 drop out, equal or just very quiet, nobody knows | O looks better than it is | cannot be repaired, say it |

One warning about the stricter marks: 11 of the 56 quiet slips fail on fewer than 5% of the official tests. 90% refused is therefore at the edge of what 120 random inputs can do. If the sound programs are accepted and 70 to 90% of the quiet slips refused, I would call that "open", not a failure.

## What holds

- "Muse does not judge, it writes the judge" is a clear idea with a clear way to die. I looked up six of the sources. Their numbers are quoted correctly; what is missing stands under 5.
- **The first row, "the old program is the judge", is the best part.** It has no shared misunderstanding, needs no solution, and fits the work the user wants (repairing and changing code). I would test and build this first, and separately from the rest.
- The arithmetic of a week is right as far as I recalculated it.
- The list of what died is honest.
- The inventor repaired five of the eight points within minutes and wrote into the files what was changed and when.

## How to check my numbers
`critic/checks/examples_as_judge.py` runs the open solutions with and without slips (15 minutes, at most 400 MB, no program of Muse). The simulations use pretended results only. `critic/checks/rival_count_dry.py` tries `rival.count` with invented data: it must report 26 flawed programs, and since 03:48 it does. `own-mistake-tasks.json`: 7 of its 13 tasks are not in `tests/own-tasks.jsonl` yet; their statements are in `questions.jsonl`.

**Verdict: test only with these changes.** No training of examiners before the test on Muse's own mistakes (section 3) and the test with changed rules (section 4) are in.
