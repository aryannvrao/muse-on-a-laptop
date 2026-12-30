# Second proposal: let the processor compare instead of letting Muse judge

> **Changed on 25 December, 13:28, the text below is older.** (1) A real message on really failed tasks: 38% to 56%, +18, interval -5 to +39 (12 tasks, notebook 06e); wherever "+23" or "38 to 62%" stands, read this. (2) A second ordinary program of Muse as judge with free inputs is DEAD: false alarm on 42% of the right programs (29 to 54). With valid inputs only it would be 9%, 96% caught. (3) Free varied inputs notice 82% (76 to 88) of the quiet slips in changed code: mark 90 missed, not dead. (4) Three tries and the most common behaviour: +2.9 (0 to 7.2), 23 tasks, open. (5) Two programs of Muse make the same mistake in 4% of the cases. Source: `second/13-output.txt`. State and next steps: `third/handover.md`.

Version of 25 December, 08:55, with the results of notebook 08 and after the critic's attack (`research_notes/Team of 24 December/critic/invention-2.md`, verdict: test only with changes; all of them are taken over).
Places marked **[open]** get their numbers from tests that are waiting. Marks: [M] measured here, [S] source with link, [W] worked out, [G] guess.

## In short

- **Question:** how can a night on the laptop or a week on Kaggle become ability that stays? It takes three things: many different tries, a judge outside Muse's own opinion, and a way to keep the winnings. The judge is the weakest part, because most real work comes without tests.
- **Recommendation:** never ask Muse whether a program is right. Run two programs on the same inputs and look at the differences.
  1. **Changed code comes first.** The old program is the judge of the new one. Inputs come from Muse or, better, from a small program that varies recorded calls and costs no word of Muse. No shared misunderstanding is possible, no training is needed, and it fits the user's work (changing and repairing code). With inputs written by Muse it found every one of 49 planted mistakes that the printed examples overlook, without one false alarm in 24 [M, notebook 08].
  2. **New code with a clear rule, only where Muse often fails.** A second ordinary program of Muse, written independently, is the judge. Where both differ, the smallest such input is the best question to Muse or to the user.
  3. What cannot be shown this way is marked as opinion.
- **Dropped:** the slow, simple version as judge, the heart of my first version. A second ordinary program does the same work for fewer failures, see "What died".
- **Keeping:** store every proven program at once. Training only for the step "message seen, program repaired", and only after two small tests.
- **Known or new:** every part is known. This is no scientific breakthrough.
- **Not proven for Muse yet:** how often it changes a behaviour by accident when it rewrites a function (notebook 12), whether inputs without a word of Muse are good enough on ten times as many tasks, and how often two programs of Muse share the same mistake (both notebook 13).

## What the proposal rests on

Each assumption can be attacked alone. Changed code only needs 1, 1b and 6.

| | Assumption | Test | Result |
|---|---|---|---|
| 1 | Inputs written by Muse notice when a changed program behaves differently | test O in notebook 08, 21 tasks with one allowed answer | **Passed by the first reading [M]:** enough inputs for 20 of 21 tasks, quiet planted mistakes 49 of 49, false alarms 0 of 24, Muse's own quiet wrong programs 2 of 2. It also showed a real difference for 6 of 18 planted mistakes that the official tests overlook. By the strict reading (cut texts count as nothing) only 13 of 21 have inputs: not passed |
| 1a | Inputs that cost no word of Muse do the same | test F1 in notebook 13, up to 425 tasks | [open] |
| 1b | Muse really does change behaviour by accident when it rewrites working code, and this gets noticed | script 39, notebook 12 | [open]. 40 functions, 3 kinds of rewrite (tidier, faster, argument checks) |
| 2 | A second ordinary program is a good judge of new code | notebook 08 (21 tasks), test F2 in notebook 13 (recorded programs) | notebook 08 [M]: usable in 15 of 17 tasks and right in all 15; quiet planted mistakes 30 of 30, no right program refused. For Muse's own mistakes [open] |
| 3 | Two programs of Muse rarely share the same mistake | notebook 13 | [open]. This number limits every way in which Muse votes or checks itself |
| 4 | The comparison beats Muse's own reading | Saturday's exam: Muse reads about 240 programs at its highest thinking level | [open]. The laptop script for it (32) stopped at 15 of 51 opinions and is not worth more chip time |
| 5 | The most common behaviour among several tries is right more often than one try | test F3 in notebook 13, three recorded tries | [open] |
| 6 | The user's work contains enough tasks of this kind | the user asked for coding and defensive security, that is finding and repairing flaws (coordinator, 03:34) | holds as far as we know; how often is not known |

**What speaks against the good result of 1:** Muse saw the statement when it wrote the inputs; in daily work there is often only the old code. The 24 right "rewrites" were independent programs for the same task, not rewrites. Planted mistakes are louder than real ones. All tasks are old. Script 39 repairs the first two points. **Where several answers are allowed the comparison is useless:** 5 of 10 right programs raised an alarm [M].

What is known already:

- **How often Muse is right at once on older LeetCode tasks.** By the strict rule, run 14 [M, notebook 06c]: of 508 finished programs 376 are right, 37 are really wrong, 95 have no clear verdict (29 fail only beyond a printed limit, 45 have too few tests, 18 were refused by our own filter, 3 are unclear). That is **91%** of the 413 with a clear verdict, or **85%** of 442 if "beyond a limit" counts as wrong. Answers that ran out of words are not in it. In notebook 07 the first try was right on 88% of 150 fully understood tasks, and half of the other 18 had been refused by our filter [M, coordinator].
- All these tasks are older than Muse's knowledge, so it may know many of them by heart. For new tasks there is no number.
- **What a right judge would be worth for repairing:** on 15 really failed tasks a real error message raised the next try from 38 to 62% (+23 points, 95% interval +4 to +41) [M, notebook 06c]. Up to 4 of the 15 may be false cases; notebook 06e repeats the count.
- For other models judging lags far behind solving: strong models solve an estimated 44 to 49% of a set of contest problems, but show a failing input for at most 9% of the wrong submissions [S, [2502.19414](https://arxiv.org/html/2502.19414)]. Three well-known models recognised correct code as correct in only 52 to 80%, and asking for reasons and repairs mostly made it worse [S, [2508.12358](https://arxiv.org/html/2508.12358)].

## Where the truth comes from, without tests

| Kind of work | Who knows the truth | What Muse writes | Can Muse and its judge share a misunderstanding? |
|---|---|---|---|
| Change existing code: tidy up, speed up, translate | the old program | inputs, perhaps nothing | No. The old behaviour is the standard |
| Repair a bug | the input that fails | that input; for everything else as above | Hardly. The failure must be seen first |
| There and back: save and load, encode and decode | the original | inputs | Only if both directions have the same mistake |
| New function with a clear rule and one allowed answer | a second program and the examples in the request | inputs, a second ordinary program | **Yes**, see below |
| Calculations, tables | a second way to calculate | the second way | Yes |
| Facts | a sentence in a source | the quotation | Depends on the source |
| Unclear wishes, texts, advice, taste | only the user | two readings and one example where they differ | It becomes a question to the user |

**The first row is where the user gains first.** Two open models of Muse's size changed the behaviour in 22% of their rewrites, and over all models a fifth of these errors passed the existing tests [S, [2602.15761](https://arxiv.org/html/2602.15761)]. Nobody has measured this for Muse; script 39 and notebook 12 do it. Muse needs no opinion here, only good inputs.

**Perhaps not even Muse's inputs.** The user's program can record a few real calls, and a small program (`second/vary.py`, no language model) varies them and keeps what they had in common, such as sorted lists or a number that is always the length of a list. On 225 functions that are not part of the test, 90% of its calls stayed inside the promises of the statement [M, inputs read only]. Guessing likely promises from recorded values and varying inputs are both old ideas. If this does as well as Muse's inputs, the tool costs no word of Muse at all. `second/compare_versions.py` is such a tool, finished but not built in.

When a change is meant to alter something, the old program cannot say whether the difference is right. Then Muse shows the inputs that now give another result, and the user or the request decides. In real projects such a comparison showed differences in 78% of the changes, for about 31,000 words per change with a small strong model [S, [2607.16024](https://arxiv.org/html/2607.16024v1)]. For Muse on the laptop only single functions are affordable.

**What does not work this way:** screens, network, whole apps, anything where no small random input can be made. It also needs a place where programs may run.

## What if both programs share the same mistake?

Then the comparison accepts a wrong program, and that is worse than no judge, because it looks proven. For changed code this cannot happen, for new code it will.

- **Other models:** programs from the same model fail together. A vote among three to five of them brings only about a quarter of what independent programs would bring, with different models 44%. Other wording in the prompt hardly helps [S, [2607.02808](https://arxiv.org/html/2607.02808)].
- **Muse:** [open], notebook 13 counts it on the recorded programs of runs 14 and 22: next to a really wrong program, how often does an independent second one behave exactly the same?
- **In real projects:** 8 to 17% of the tests that models wrote for changed code demanded wrong behaviour [S, [2610.11835](https://arxiv.org/abs/2610.11835)]. Reviewers with official tests became nearly perfect; with tests written by models they still refused two thirds of the good changes [S, [2610.01023](https://arxiv.org/abs/2610.01023)].
- **First hint for Muse:** I read 13 really wrong programs of run 14. In 11 the method was wrong, 2 were too slow, none misread the task [M, reading]. All 13 come from clearly worded tasks, so this says nothing about everyday requests.
- **What Muse must therefore say:** not "tested", but "two independent versions agree on 120 small inputs, for example these three". The user can see a misunderstanding in three examples within seconds.
- **Two readings:** if two versions differ on an input, that input is the best question to the user. Known: [ClarifyGPT](https://arxiv.org/abs/2310.10996) and [TiCoder](https://arxiv.org/abs/2404.10100), where up to five answers of an idealised user raised the first try by 46 points.

## The rivals: the same words spent differently

21 tasks with one allowed answer. "Quiet" means that the printed examples do not catch the mistake. The average counts mistakes and right programs equally and treats a judge that cannot be used as guessing.

| Way | Words [M] | Usable | Quiet mistakes noticed | Right solutions accepted | Average |
|---|---|---|---|---|---|
| The two or three examples printed in the task | 0 | 21 of 21 | 0 by definition (they catch 76% of all planted mistakes) | 21 of 21 | 50% |
| **Changed code: old program, inputs by Muse** | about 840 for the inputs | 20 of 21 | 49 of 49 | 24 of 24 other right programs | - |
| Changed code: old program, varied recorded calls | 0 | [open] | [open] | [open], notebooks 12 and 13 | |
| Inputs and a second ordinary program, recorded | about 840 and 420 | 18 of 21 | 45 of 45 | 16 of 18 | 89% |
| Inputs and a second ordinary program, fresh | the same | 15 of 17 | 30 of 30 | 15 of 15 | 83% |
| Inputs and slow version | 1,090, and 11 of 30 not finished at 1,300 | 12 of 21 | 29 of 29 | 11 of 12 | 76% |
| Muse reads the program and thinks | 720 per program (9 answers) | | | [open], Saturday's exam | |

**The inputs do the work.** With the same inputs every usable second program noticed every quiet mistake. The judges differ only in how often they can be used and how often they are wrong themselves. Slow version against the fresh second program: -6 points, 95% interval -21 to +9, so not decided, but far from the +10 that my mark demanded.

**When an alarm is worth anything.** Take a judge that refuses 90% of the wrong and accepts 90% of the right programs [W, critic]:

| Wrong programs among all | Alarms that are true |
|---|---|
| 1 of 10 (Muse on easy, known tasks) | 50% |
| 3 of 10 | 79% |
| 7 of 10 (hard tasks) | 95% |

So a judge belongs to hard tasks, and to changed code, where an alarm shows a real difference and not an opinion.

**When tries are worth it at all.** Let p be the chance that one try is right and f the chance that the judge accepts a wrong one. A night of tries only helps if f is smaller than p. Example: p = 2% and f = 5% mean that only 28 of 100 accepted programs are right [W; known, [2507.12399](https://arxiv.org/abs/2507.12399)]. So the strength of the judge must be known before the night starts. One sign needs no truth: where two independent programs agreed everywhere, they were right in 9 of 9 tasks [M, notebook 08], too few for a conclusion.

## How the winnings are kept

**At once, without training.** The harness stores every proven program with its inputs and finds it again for similar work. In the best published case, a game with ever the same kind of puzzle, GPT-4o rose from 10 to 99% that way; on hard science questions the AI assistant gained 9% [S, [2504.07952](https://arxiv.org/abs/2504.07952)]. It helps where work repeats. Nothing is known for models of Muse's size.

**In the weights: training Muse to write tests is not worth it now.** The truth would be free (a program known to be right, and the same with planted mistakes). The use is doubtful:

| Paper | For | Against |
|---|---|---|
| [2506.03136](https://arxiv.org/html/2506.03136v2), thinking model with 4B, five test sets | choosing among 16 tries by tests it wrote itself: 63.4 to 69.0, already **before** any training | training made its tests far better (52 to 79% right), but the choice only rose to 70.8 and the single answer to 64.9. On one set 80.0 to 80.6; my first version had left that out |
| the same paper, 7B and 14B models that do not think | the choice rose by 9 points through training | they started far below Muse |
| [2609.09133](https://arxiv.org/abs/2609.09133), Muse's size, repairing real bugs | 61.2% without tests, 72.6% after test writing **and** repairing were trained | 57.3% with its own untrained tests: untrained examiners can do harm |
| [2609.34359](https://arxiv.org/html/2609.34359), 9B, hard real repairs | 23.3 to 30.5% with 1,527 tasks | before that it had learned from 8,418 worked examples by much larger models; the project allows none |
| [2612.08326](https://arxiv.org/html/2612.08326), 3B and 8B, everyday requests with conditions, written as a program that checks itself | +4.7 and +5.3 points after training | the same method without training: 41 down to 5 to 21. The training data came from a much larger model |
| [2611.15779](https://arxiv.org/html/2611.15779) | | a reward for saying "correct" teaches bluffing; "flawed" may only count with an input that shows it |

What I conclude: for a model that already thinks, choosing among tries pays, and better tests add little to it. The gain from training lies in repairing with a judge's message. Our own number points the same way (38 to 62% with a real message). So if anything is trained, then the step "message seen, program repaired", and only after the two small tests. None of these papers trained on hardware as small as ours.

## Arithmetic of a week [W]

Measured on the laptop with 8 texts at once: about 28 words per second for programs without thinking (run 37), 16 to 20 with thinking (run 32). In both runs the graphics memory was nearly full and the engine may have crawled at times; a healthy stretch of two minutes showed 35 to 39. I calculate with the lower figures. A night of 8 hours gives about 0.8 million words without thinking or 0.5 million with it. Kaggle: 30 graphics hours per week, 79 words per second when writing; for training I assume 60, which nobody has measured (6.5 million words a week if all 30 hours went into it). Running and comparing programs on Kaggle's processors is free.

| One night on the laptop buys | Amount |
|---|---|
| Changed code, varied recorded calls | no word of Muse, a few seconds of processor per function |
| Changed code, inputs by Muse, 840 words | about 950 functions; a single one takes about a minute |
| New hard tasks: inputs and 8 short tries, 4,200 words | about 190 tasks |
| New hard tasks: inputs and 8 tries with thinking of about 3,000 words | about 20 tasks |

- **Lessons per training hour:** a repair lesson without thinking (task, wrong program, message, repaired program) has about 1,350 words, so one graphics hour takes about 160.
- **Where repair lessons would come from:** Muse's own certain failures so far are 14, far too few. Mistakes planted into sound programs are unlimited, but in the middle five times louder than real ones [M, critic]. This is the unsolved part. Notebook 12 may add real ones: rewrites by Muse that change the behaviour, each with an input that shows it.
- **Side by side is cheap here:** eight tries at once run at 28 words per second, one alone at about 14. Eight tries therefore take about four times as long as one, not eight times.

## The other two candidates

**Short lessons (known, cheap).** Cut the thinking out of recorded answers and train only on question and short answer. That gives 5 to 10 times more lessons per training hour [W]. Training without thinking also raised the thinking mode in one paper, more than direct training [S, [2509.26226](https://arxiv.org/html/2509.26226v3)], but with 1,800 to 3,500 hours on much faster chips, and other papers warn that thinking can suffer. Any lesson from the recommendation would be short in this sense, so this candidate is contained in it.

**The world's corrections as judge (known, for spring).** A review is good if it makes the correction that people really made later more likely. That needs no tests. I thought it was new; it is not: [2506.04464](https://arxiv.org/pdf/2506.04464) and [2412.20340](https://arxiv.org/pdf/2412.20340) do it. It would suit reviews, but needs a data set of real corrections and much more training time than we have before 10 January.

## What gain is realistic

| | By 10 January | By spring | Rests on |
|---|---|---|---|
| Changed code that silently behaves differently | in single functions with ordinary inputs and one allowed answer **probably most of it is shown before the user gets it**, without any training; so far this rests on planted mistakes. How often that happens at all with Muse is [open] (notebook 12) | the same, more with recorded calls of the user's own programs | 49 of 49 planted mistakes in 21 tasks [M]; 22% wrong rewrites by similar models [S] |
| Hard programming tasks with clear rules, 2 to 4 times the time per task | **-4 to +3 points** (critic's figure; mine was 0 to +5) | **no figure.** My "+5 to +15" had no basis | up: a thinking model gained 3 to 5 points by choosing the most common behaviour among 18 answers [S, [2605.20473](https://arxiv.org/html/2605.20473)] and 5.6 by its own tests among 16 [S, 2506.03136]; we can afford 4 to 8 tries, not 16. Down: untrained tests cost 4 points in 2609.09133 |
| Muse without tools and extra time (the weights alone) | **about 0** (mine was 0 to +2) | no figure | +1.5 for a thinking model after 50 steps on 8 large cards [S, 2506.03136]; our exam could not see such a small gain |
| Everyday questions, texts, advice | nothing | no figure | the only published way needs training data from a much larger model, which the project does not allow |

I agree with the critic's figures. In one point I would be more hopeful, and I cannot prove it: on tasks where Muse fails often and a real failing input can be shown, a repair round may bring more than +3. The number behind it is 15 tasks. Tests F2 and F3 in notebook 13 will show from recorded answers whether the second row can be more than zero for tasks of this kind.

The 14 to 23 points of [S*](https://arxiv.org/html/2502.14382) were a wrong comparison: they come mostly from given example tests, 16 tries and repair rounds. Its choice by self-written tests alone brought -0.7 by the paper's average, +1.5 by the average of its four rows; its careful version, which decides one chosen input, brought +3.7. Script 34 would have measured that version for Muse; without the slow version it has lost its basis.

This makes Muse more reliable where something can be checked. It does not make it extremely intelligent, and I found no method that does this for a model of this size with 30 graphics hours a week.

## Tests, cheapest first

All marks were written before any run and stand at the top of the named files.

1. **Done, notebook 08** (`second/judge_quick.py`, output `second/08-output.txt`): O passed by the first reading; the slow version (R) and the comparison with an ordinary program (N) neither passed nor died, but came out behind. I chose the first reading of O (use the whole parts of cut texts) after seeing the cuts and before any program ran.
2. **Waiting, changed code for real** (script 39, 160 texts of Muse, then notebook 12, `second/judge_change.py`): Muse rewrites 40 working functions in three ways. V1: at least 3% of the finished rewrites really behave differently, otherwise there is nothing to win for functions of this size. V2: the better way of making inputs notices at least 90% of the quiet planted mistakes and 80% of Muse's own quiet changes, with at most 15% false alarms from inputs outside the promises. V3: Muse's inputs are only worth their words if they notice at least 5 points more than varied recorded calls.
3. **Waiting, judging for free** (notebook 13, `second/free_judge.py`, processors only, no word of Muse): F1, inputs without a word of Muse on up to 425 tasks: 90% of the quiet planted mistakes, below 70% dead. F2, a second program of Muse as judge: alarm for 80% of the really wrong and at most 15% of the right programs. F3, the most common behaviour of three tries: at least 2 points more right than one try, interval above 0.
4. **With Saturday's exam, no extra hours:** Muse judges about 240 programs by reading at its highest thinking level. That is the number that running two programs has to beat.
5. **At most 1 graphics hour, later:** repair lessons with a message, only if notebook 06e confirms the effect (38 to 62%) and enough real failures exist. Before that a small test with one changed rule per statement: if the share of right programs falls by more than 20 points, it was memory.

**Taken off the list, about 3 hours of chip time saved:** script 38 (longer slow versions), 33 (examiners for the exam tasks), the rest of 32 (Muse's opinions, 15 of 51 written), 34 (one case decided by hand).

**Known weakness of all tests with planted mistakes:** they are louder than real ones. In the middle they fail 85% of the official tests, Muse's own real mistakes 16% [M, critic]. On hard contest tasks random inputs found only 8 to 15% of the wrong submissions, even with a correct solution at hand; those had passed 17 tests before failing [S, 2502.19414]. Programs that are right but too slow are not noticed at all.

## What died on the way

| Idea | Number |
|---|---|
| "83 tasks that Muse failed" as hunting ground | strict rule, 90 tasks: 28 right, 10 right if broken promises are excused, 21 called really wrong, the rest unclear. Of those 21 I consider 14 certain, 3 were only stopped (too slow or a limit of Python), 4 rest on tests that break a promise [M, reading] |
| 18 programs in 9 tasks as Muse's failures | never ran: our own filter refuses every "import sys" |
| Showing the error message doubles the repairs (18 to 37%) | the size was mostly adaptation to doubtful tests. **The effect itself is alive:** 38 to 62% on 15 really failed tasks, interval +4 to +41 [M] |
| **The slow, simple version as judge**, core of my first version | usable for 12 of 21 tasks, 76% on average against 89% and 83% for a second ordinary program with the same inputs [M, notebook 08] |
| Training examiners as the core of the plan | for a thinking model far better tests brought almost no better result, see above |
| "+5 to +15 points by spring" | no basis |
| An examiner costs about 700 words | 1,090 on average, and 11 of 30 were not finished at 1,300 [M, run 30] |
| Comparing answers where several are allowed | 5 of 10 right programs raise an alarm [M, notebook 08] |
| Repairing by one word | 0 of 25 [M] |
| Reading silently with a second look (first proposal) | .96 against .95 for a plain question [M] |
| Quick tries without thinking on failed tasks | withdrawn: 14 certain tasks are too few, one more normal answer already solves 38% of them |
| Right and wrong programs of older LeetCode tasks as training pairs | nearly used up, about 90% right [M] |
| My claim that 1,153 tasks have wrong tests | withdrawn, they only lie outside the printed limits |
| My comparison "solves 90%, judges 63%" | withdrawn, two different kinds of work |
| Searching for ideas first, for a model that thinks | o1-mini at 200 tries: 91.3% with ideas, 90.8% without; the test was nearly used up by then [S, [2409.03733](https://arxiv.org/html/2409.03733)] |
| The world's corrections as a new idea | published, see above |

## What others have to decide

- The user, through the coordinator: comparing old and new program means running programs that Muse wrote on the laptop. In this project they run only on Kaggle. In daily use the harness would have to ask each time, or the user allows it once for a closed folder without network.
- The coordinator: harder tasks for later tests. One open set with checked tests is [CodeContests+](https://huggingface.co/datasets/ByteDance-Seed/Code-Contests-Plus) (CC-BY-4.0); only a part would be loaded, on Kaggle.
