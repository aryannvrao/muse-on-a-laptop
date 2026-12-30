# 3. What to do with 20 TPU hours a week: the difference gym

25 December, 13:28; corrected: speeds, supply, help of a message. Marks: [M] measured here, [S] source with link, [W] worked out, [G] guess. Arithmetic: `gym_numbers.py`. Nothing of this has run.

**The idea in two sentences.** The narrow place on the TPU is writing the tries, not learning from them (training/tpu/plan.md). So let Muse practise things whose answer is SHORT and whose truth the processor can prove by running two programs: that gives about 7 to 10 times more proven yes/no answers per week than whole programs with thinking.

## Three exercises, one judge
The material is made by people: programs from Codeforces, 42,500 accepted and 18,100 wrong ones that pass at least one test ([open-r1/codeforces-submissions](https://huggingface.co/datasets/open-r1/codeforces-submissions), open licence) [S]. Real mistakes, not planted ones. The accepted program is the judge, together with the official tests.

| Exercise | Muse sees | Muse writes | Reward 1 if |
|---|---|---|---|
| A. Where do they differ? | two programs for the same task, not told which one is right; sometimes two that are both right | one input, or "none" (about 50 words) | running both proves the difference; "none" only counts where the official tests find none either |
| B. Repair with proof | the wrong program and one real failing input with both results | only the changed lines (about 100) | all official tests pass |
| C. Change without breaking | a working program and a wish: faster, checks its arguments, shorter | only the changed lines (about 150) | same results as before, and the wish is met, measured by a program |

Each uses something we found [M]: Muse compares better than it judges (A); a real message seems to help, +18 points on failed tasks, but the interval is -5 to +39 (B); the old program is a judge without a false alarm so far, 0 of 24 (C). Two independent programs of Muse make exactly the same mistake in only 4% of the cases (0 to 10, 16 tasks, notebook 13): when the human pairs run out, Muse's own programs on tasks with official tests can be the pairs in A. "None" is in A because false alarms are Muse's real weakness in reviews.
**Every question once.** Published training rose by 25 points on the tasks it repeated and by 4 on new ones [S, [2610.18613](https://arxiv.org/html/2610.18613v1)]. The supply lasts about 5 to 7 weeks if all languages count.
**Only quiet pairs.** Where the printed examples or varied inputs already show the difference, the processor needs no Muse; such pairs are left out of A. So the exercise gets the cases that a cheap tool misses. With planted slips the tool finds 82% (76 to 88) of the quiet ones [M, notebook 13]; notebook 15 counts it for real mistakes.

## Arithmetic of a week [W; corrected by training: every try is a text of its own, question included]
| | Writing 400 words/s: questions, tries | Writing 1,050 words/s: questions, tries |
|---|---|---|
| Whole programs with thinking (today's plan) | 1,120, 9,000 | 2,160, 17,300 |
| Whole programs without thinking | 4,170, 33,000 | 7,310, 58,000 |
| **A, B and C in equal shares** | **11,400, 91,000** | **14,200, 113,000** |
| Published run, for comparison | 6,400 drawn, 51,200 | |

400 is the team's cautious figure, 1,050 is speed's newer plan. Nothing has run on a TPU yet.

## Known or new
- **Known, with gains on new tasks:** reward from tests, +2.6 to +4.9 points (8B and 14B, no thinking) [S, 2610.18613]. Real messages inside the training: 10.5 to 16.0, without them only 10.9 (8B, but 12 million tries) [S, [2410.02089](https://arxiv.org/html/2410.02089)]. Short exercises proven by running code carry over to writing programs: 19.9 to 31.7 on LiveCodeBench (7B, no thinking) [S, [2505.03335](https://arxiv.org/html/2505.03335)]. A trained repairer and a trained tester together [S, [2604.05560](https://arxiv.org/html/2604.05560)]. The game "find the input where two programs differ" [S, [2505.03818](https://arxiv.org/html/2505.03818)], so far only with copied examples, not with rewards.
- **Not found in nine searches (no proof that it is new):** choosing exercises by proven answers per written word; human wrong and accepted programs as one chain of finding, repairing and changing, with a working program as the only judge.

## What to expect
[G] On new repair and find-the-difference questions +5 to +15 points after one or two weeks. On hard programming tasks with thinking, the way the user works, +1 to +4. Most large published gains come from weaker models that do not think. The best one I found for a thinking model: 53.0 to 60.6 on newer tasks, 14B, about 24,000 different tasks, all weights trained, with far more computing time than ours [S, [DeepCoder](https://huggingface.co/agentica-org/DeepCoder-14B-Preview)]. No promise.

## What kills it, cheapest first (marks fixed now)
1. **Free, notebook 15 (ready, waits for the coordinator):** fewer than 2,000 usable quiet pairs in Python, or more than half of them need a failing input longer than 60 words: A is dead.
2. **15 minutes of graphics time, notebook 16:** 60 new questions per exercise, no thinking. An exercise that Muse solves in fewer than 10% or more than 90% of the tries teaches nothing. Two of three outside: the idea is dead.
3. **Machine:** fewer than 800 positions learned or 200 words written per second: a week brings no more than Kaggle's cards.
4. **Tricks:** if a fixed list of 20 typical inputs finds as many differences as Muse, A teaches nothing. Unchanged programs never count in C.
5. **After the first week, on 300 questions from contests that were left out:** repair at least +5, whole programs with thinking at least +2 on hard tasks, nothing else worse by more than 2, no more false alarms on right programs. If only the exercises themselves got better, it is dead: then plain reward for whole programs is the better use.
