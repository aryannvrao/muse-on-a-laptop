# Let Muse's four tries vote first

**Test this first:** let Muse repair a program four times, run all four repairs, and keep the behaviour that most of them share. In tests by others, this raised seven models from 56.6% to 63.3% on 438 coding tasks ([SEP](https://arxiv.org/abs/2604.06485)). For Muse the check costs no extra graphics-card time once the 960 planned answers are saved (four tries for each of 240 tasks). Next come a throw-away guide for each task, short training during long tasks, and a "childhood" of free exploring. None of the four is proven to make a 30B model smarter at everything, and we have no result for Muse yet.

*Measured by others* means in a paper, on another model. *Our estimate* is calculated by us. A *guess* has no numbers behind it. From 50% to 55% is 5 "points".

## 1. Four tries beat one if we run them

**What it is.** A task has visible tests, which we may use, and hidden tests, which only the exam uses.

1. Drop every try that fails a visible test.
2. Run the others on extra inputs. Tries with the same outputs form a group. Take one from the largest group.
3. As an extra, build one repair from the edits that at least two tries share.

A normal program does all this. Muse writes nothing more.

**Measured by others**

| Method | Model and tasks | Compared with | Result |
|---|---|---|---|
| Groups (SEP) | 7 models, 4B to 20B, 438 tasks, 5 tries | one try | 56.6% → 63.3% (average: our calculation) |
| Groups, two strongest models | Qwen3-14B; gpt-oss-20b | one try | 82.7% → 84.5%; 82.7% → 87.9% |
| Shared edits ([PatchFusion](https://arxiv.org/abs/2607.01597)), whole method | one model, 371 Java bugs, 10 tries | blind pick | 47 → 87 bugs |
| Merging step alone | same | same method without merging | 78 → 87 bugs |
| Whole method | same | existing tests, then a vote | 84 → 87 bugs |

The last two rows matter most: merging is a small extra, and tests plus a vote come close. These repairs pass the stored tests; the authors say that does not prove them right.

**Why it may fail for Muse.** We have only four tries. Muse may make the same mistake four times, or rewrite whole programs, so that no small edits are shared. Our estimate, from the two strongest models: 2 to 5 points on code, nothing elsewhere.

**Smallest test**

1. Count the tasks with 0, 1, 2, 3 or 4 right tries. Picking can only help where 1 to 3 are right.
2. Choose the rule on 120 tasks. Judge it once on the other 120.
3. Make extra inputs by changing the visible ones.
4. Compare with one blind try and with visible tests alone.

Our project plan sets the pass mark: 8 points above one try, with the 95% range above zero. Given our estimate, that is ambitious. The rule should also beat visible tests alone: if 20 tasks change there, at least 15 must get better (our calculation). Run the programs on Kaggle.

## 2. A fresh guide per task, then the bin

**What it is.** We keep one short text on *how to write instructions*. For each task, Muse uses it to write instructions for that task only, follows them, checks the result and throws them away. The method is called GSO.

**Measured by others.** The model was Qwen3-Coder-480B. On 40 real bugs from two unseen projects it rose from 17.5% to 47.5% (7 to 19 tasks); the best other method reached 25.0%. On 40 spreadsheet tasks it rose from 27.5% to 60.0%; the best other reached 40.0% ([GSO](https://arxiv.org/abs/2609.39148)).

**Why it may fail for Muse.** Only GSO was allowed a second try, and the authors say they cannot tell which part causes the gain. On the bugs used for practice and selection, the gain was smaller: 30.0% → 42.5% and 35.0% → 50.0%. That model is about 16 times larger than Muse. Muse already thinks at length, so the guide may add nothing (guess).

**Smallest test.** Take 150 new tasks: 75 coding, 50 security repairs in our own code, 25 general. Both sides get a plan, a check, one retry and the same length limit. Only one side gets the GSO starting text, which the paper prints. Go on if that side solves at least 12 more tasks, wins more than twice as often as it loses, and luck is below 5%. Our estimate: 9 to 12 hours.

## 3. Short training against going in circles

**What it is.** During a long task, the model trains briefly on its own progress notes. The change sits in a small add-on beside the model and is deleted after the task. The method is called aTTT.

**Measured by others.** On 150 real repair tasks (SWE-bench Lite), three runs each, Qwen3.5-27B rose from 57.8% to 62.7%, about 7 tasks more. Qwen3.5-9B rose from 35.6% to 38.4% ([aTTT](https://arxiv.org/abs/2607.03441)). No other idea here was tested on a model so close to Muse in size.

**Why it may fail for Muse.** The authors say it mainly protects existing skills. On shorter tasks the 27B model gained little. Our laptop engine cannot train add-ons as it is set up. On the repair tasks, the paper shows no comparison with a simple fresh start.

**Smallest test.** First train nothing: run 20 long public repair tasks three times on the free cards. Stop unless failed runs repeat themselves clearly more than successful ones. Otherwise continue about 10 stuck runs in four ways: unchanged, fresh start with a summary, aTTT, training on unrelated text. Limit: 3 A100 hours. Go on only if aTTT beats the fresh start.

## 4. A childhood for Muse

**What it is.** Before the first task, Muse explores a project freely and writes notes. Later tasks may use them. This is probably the experiment you remembered; the paper we found is from MIT.

**Measured by others.** Thirteen agents (Claude Opus 4.7) spent 30 hours on a virtual island without a task. Then they got four surprise tasks, against 13 identical newcomers ([MIT](https://arxiv.org/abs/2610.07130)).

- More than two towers built: 8 of 13, against 2 of 13.
- Objects on the highest point: 10.3 against 3.5 on average.
- Tallest tower: no difference.

The model itself did not change. All learning sat in the notes, and false notes made agents worse.

**Why it may fail for Muse.** It ranks last because small models explored badly. In three text worlds, Qwen3-4B did the later tasks. After exploring by five small open models it did 0.7 to 2.2 points *worse*; after Claude Opus 4.5, 8.6 better. The small models saw 19 to 31% of the world, Opus 90%. Small models trained to explore did gain ([second paper](https://arxiv.org/abs/2605.16143)).

**Smallest test.** Our own untested addition: every note carries a command that proves it. A program reruns it in a fresh copy and deletes notes that fail. Invent 12 small projects with hidden house rules, 4 tasks each. Compare no notes, free notes and proved notes. Go on if proved notes solve at least 8 of 48 tasks more than no notes, and no fewer than free notes. Stop if Muse solves 80% without notes. Even then, 14 better and 6 worse would be luck in 12% of cases (our calculation).

## What does not work, so nobody tries it again

Measured by others; warnings, not proofs for Muse.

- **Asking a model to write one repair out of several.** DeepSeek-V4-Pro got 317 of 500 bugs, a blind pick 388 ([source](https://arxiv.org/abs/2607.01597)).
- **Trusting the try the model is surest of.** With thinking on, high certainty pointed to *wrong* answers, in maths and science questions ([source](https://arxiv.org/abs/2609.32035)).
- **Letting a weak model write its own tests.** Only 14.6% of a 7B model's first tests were correct ([source](https://arxiv.org/abs/2605.23491)).
- **One general book of lessons.** In 10 of 36 results it was worse than none ([source](https://arxiv.org/abs/2609.39148)). Exception: on Qwen3.8-27B one method gained 7.6 points in maths ([source](https://arxiv.org/abs/2610.26020)).
- **Random changes to the model's numbers.** In 22 of 28 cases a simpler trick with voting did equally well ([source](https://arxiv.org/abs/2610.40649)).

## What was checked at the source

| Finding | Result |
|---|---|
| PatchFusion, 47 → 87 of 371 | Numbers right, meaning corrected: 47 is a blind pick among the *different* repairs, not a normal single try. The best single set of tries got 62. |
| PatchFusion, repairs that no try contained | Shown in 8 cases, all from pools of six or seven systems. Not shown for one model alone. |
| aTTT and GSO | Numbers right; only GSO had a second try. |

The coordinating assistant, not I, read the two papers of idea 4. The entries on weak models' tests and random changes rest on our notes. Nothing was rerun.

## Order of work

Do idea 1 as soon as the answers are saved. Then give idea 2 one night. Idea 4 comes before any training for idea 3, because it needs none. Ideas 1, 2 and 4 do not change the model itself, so Muse stays as uncensored as it is now.

## Sources

- [PatchFusion, 2607.01597](https://arxiv.org/abs/2607.01597), July 2026
- [aTTT, 2607.03441](https://arxiv.org/abs/2607.03441), July 2026
- [GSO, 2609.39148](https://arxiv.org/abs/2609.39148), version of 7 October 2026
- [SEP, 2604.06485](https://arxiv.org/abs/2604.06485), version of 11 May 2026
- ["Is this machine playing?", 2610.07130](https://arxiv.org/abs/2610.07130), October 2026
- ["Look Before You Leap", 2605.16143](https://arxiv.org/abs/2605.16143), May 2026
- [Certainty and voting, 2609.32035](https://arxiv.org/abs/2609.32035), September 2026
- [Lessons on Qwen3.8-27B, 2610.26020](https://arxiv.org/abs/2610.26020), October 2026
- [CoSPlay, 2605.23491](https://arxiv.org/abs/2605.23491), May 2026
- [Random changes explained, 2610.40649](https://arxiv.org/abs/2610.40649), October 2026
- Our notes: `research_notes/Fresh ideas for smarter Muse/`; pass mark: `research_notes/Team of 24 December/training/plan.md`
