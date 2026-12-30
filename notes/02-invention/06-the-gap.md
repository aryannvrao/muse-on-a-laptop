# 1. The gap that predicts a training gain: what our recorded answers already say

25 December, 13:28; all own numbers corrected with notebook 06e, the repeat of 06b. Marks: [M] measured here, [S] source with link, [W] worked out, [G] guess. Arithmetic: `gap_numbers.py`.

**Short answer**
1. **The rule most likely predicts gains on tasks that were trained, not on new ones.** It was measured with the program code and the test of SDPO (LiveCodeBench). A later paper found that this setup trains and tests on the SAME tasks. On new tasks the same training brought nothing or did harm (table below).
2. Our own gap with real error messages is small anyway: **about +1 to +2 points over all tasks** (interval -0.5 to +5.5, so zero is possible), because Muse solves 87 to 93% of our tasks at once.
3. A message probably helps Muse on the task in front of it: +18 on failed tasks, but the interval is now -5 to +39 (12 tasks); the first count of +23 did not hold as certain. If it is true, it is a reason for repair rounds in the app, not for this kind of training.

| After 200 steps [S, [2610.18613](https://arxiv.org/html/2610.18613v1)] | Tasks that were trained | New tasks |
|---|---|---|
| Qwen3-8B, self-distillation with messages (SDPO) | 25.8 -> 48.9 | **32.3 -> 29.8** |
| Qwen3-8B, plain reward from tests (GRPO) | 25.1 -> 50.9 | **30.6 -> 34.3** |
| Qwen3-14B, SDPO / GRPO | 29.4 -> 51.9 / 29.0 -> 54.1 | 32.8 -> 32.3 / **33.6 -> 38.5** |
| Olmo-3-7B, SDPO / GRPO | 28.9 -> 47.2 / 28.0 -> 43.7 | **30.9 -> 21.0** / 31.5 -> 34.1 |

The plan for index 66 already knew this paper (PLAN-66.md, line 100). The gap paper itself does not say whether its training and test tasks differ; it names one test for both and uses SDPO's code [S, page read twice]. So "same tasks" is very likely for it, but not proven.

## The rule
[2605.30070](https://arxiv.org/html/2605.30070): Muse as its own teacher sees something extra, and the untaught Muse learns to answer as if it had seen it. Gap = share right with the extra minus share right without, over ALL tasks, before training. Gain after 50 steps = 1.49 x gap (Qwen3-8B, six kinds of extra) or 0.66 x gap (Olmo-3-7B).

## Our numbers
- [M, run 22, notebook 06e, `second/06e-output.txt`] 12 really failed tasks, two new tries each: 38% right without help, 56% with the real error message (+18, 95% interval -5 to +39), 47% with message and failed program (+9, -5 to +25). All 53 tasks of run 22: 69%, 78% (+8, -2 to +18), 72% (+3, -4 to +10). The first count (06b, 15 tasks) had said +23 (+4 to +41).
- [M, run 14, 06e] programs that fail: 28 of 419 (7%); 59 of 450 (13%) if "wrong only beyond a printed limit" counts as wrong.
- A teacher with an error message knows something extra only where the first try failed. So gap over all tasks = share failed x help on failed tasks.

| Extra [W] | Share failed | Gap over all tasks, points | Gain by the rule: 0.66 | 1.49 |
|---|---|---|---|---|
| message only | 7% | **1.2** (-0.3 to 3.0) | 1.2 (0.2 to 2.4) | 1.5 (-0.7 to 4.2) |
| message only | 13% | 2.3 (-0.5 to 5.5) | 2.0 (0.1 to 4.1) | 3.2 (-1.1 to 8.0) |
| message and failed program | 7% | 0.6 (-0.4 to 1.8) | 0.8 | 0.6 |
| message and failed program | 13% | 1.2 (-0.8 to 3.3) | 1.2 | 1.5 |

A second way of counting (90 of 371 tasks failed by the old judge, message +8 there) gives 1.9 (-0.5 to 4.5). Both ways agree: small, and zero is not excluded.

**Ceiling.** Muse solves 87 to 93% at once. Even a teacher that is always right has a gap of only 7 to 13 points on these tasks. The tests of the paper start at about 28%.

**Not known, no recorded answers:** the gap with a right solution, with more examples, with a general lesson.

## How far the rule can be trusted
- **Checked with other numbers, same model** ([SDPO, 2601.20802](https://arxiv.org/html/2601.20802), table 6; I take 27.9% as the start from its table 5, perhaps not the same measurement): message only gap 4.6, gain 12.0; own right solution 14.5 and 14.7; both 14.6 and 20.4; both with the failed try in view 11.4 and 16.6. The rule misses by 4.3 points on average, not by 1.6 as in its own paper. The order is not right either: message only gained far more than the rule says, the solution alone far less.
- **A useful detail there:** showing the failed try made the teacher worse (42.5 to 39.3) and the student too (48.3 to 44.5). Ours points the same way (+9 instead of +18), not significant.

## Where our case differs, most important first
0. **We need gains on NEW tasks**, see the table at the top. Everything below is second to that.
1. **Muse thinks; the rule was measured without thinking.** For thinking models the rule fails, even in direction: a teacher that had seen the full solution made all five of them WORSE, by 1 to 17% of their score (Qwen3-8B 63.5 to 57.8, OLMo-7B 61.2 to 60.4) [S, [2607.05184](https://arxiv.org/html/2607.05184), mathematics]. The student learns to stop doubting; its texts shrink to 0.8 times the length. Showing little (only the final answer) did little harm. So for Muse a full solution is the most dangerous extra, a short message the safest. Nobody has published it for a thinking model with error messages; I found no such paper.
2. **Easy tasks.** Muse seems to use a message well: +18 on failed tasks (not certain). For Qwen3-8B the same division gives about +6 (4.6 points on 72% failed tasks) [W]. If Muse kept even half of its +18 on tasks where it fails every second time, the gap would be about 4.5 points, two to four times today's.
3. **4 bits.** On Kaggle's cards teacher and student would both be 4-bit versions. Nothing published on that; the add-on Concise shows that an add-on trained elsewhere works on our 4-bit file [M, notebook 01, 7 questions].
4. **Amount.** The paper used 50 steps x 32 tasks x 8 tries = 12,800 tries. With thinking (about 3,000 words each) our two T4 cards would write for about 135 hours; without thinking (about 500 words) 23 hours, plus the training itself [W].
