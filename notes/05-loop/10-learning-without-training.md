# Learning without training: better instructions, playbooks and skills for a 30B model

26 December 2026. [R] = read in the paper. [T] = read through a page-reading tool, not rechecked. [S] = search result only. "Unseen" = tasks not used while improving.

**Verdict:** do not spend a night on a general playbook. Gains on unseen tasks are real but narrow, and often reverse. First test a skill written fresh for each task (end of notes).

## 1. Which methods worked on 8B to 40B models?

### Takeaway
Two papers fit our size. The one closest to our setup shows a clear gain, a zero and a loss.

### Cited Findings
- **Qwen3.8-27B, 8-bit, LM Studio, thinking on** (19 Oct 2026) [R]. Compared with a one-line instruction — [2610.26020](https://arxiv.org/pdf/2610.26020)

| Unseen tasks | GEPA | SkillOpt | Written by hand |
|---|---|---|---|
| MATH-500, 250 tasks, start 82.8% | **+7.6** (p=.0002) | +3.6 (fails correction for multiple tests) | +4.0 |
| HotpotQA, 500 tasks, start 82.15 F1 | 0.0 (kept the start text) | **-3.2** (p=.0004) | -2.4 |

- **Qwen3.6-35B-A3B** (May 2026, SkillOpt's own authors, lessons written by GPT-5.5) [R]. Change against no skill on SearchQA / Spreadsheet / OfficeQA / DocVQA / LiveMath / ALFWorld — [2605.23904](https://arxiv.org/pdf/2605.23904)
  - SkillOpt: +7.6 / +9.3 / +1.2 / +3.8 / +10.4 / +22.4
  - GEPA: +3.1 / +7.2 / -2.3 / +0.4 / 0.0 / +14.2
  - Skill written once by a model: -0.1 / +4.7 / +0.6 / +0.8 / -6.4 / +0.7
- ACE: +10.6% on agent tasks; its open model is DeepSeek-V3.1, far larger than ours [S] — [2510.04618](https://arxiv.org/abs/2510.04618)
- ReasoningBank: 34.2 to 38.8 on SWE-bench Verified, Gemini-2.5-Flash [S] — [2509.25140](https://arxiv.org/abs/2509.25140)

### Gaps
- Nothing found for ACE at 8B to 40B, nor for security repair. Other DSPy optimizers not checked.

## 2. Do gains hold on unseen tasks?

### Takeaway
Often only partly.

### Cited Findings
- Six methods, one model (Qwen3-Coder-480B), 20 to 40 unseen tasks per benchmark where I saw counts (7 Oct 2026) [R] — [2609.39148](https://arxiv.org/pdf/2609.39148)
  - 10 of 36 unseen scores are **below** no skill.
  - Of 21 skills that improved in practice, 5 kept the whole gain, 13 part, 3 none.
  - GEPA: Spreadsheet 27.5 to 20.0; SWE-bench 17.5 to 20.0.
  - Typical fault: one fix becomes a rule for every task.
- On the 27B model, SkillOpt's practice score rose 15.6 points while unseen tasks fell 3.2 [R] — [2610.26020](https://arxiv.org/pdf/2610.26020)
- With an already hand-tuned start text, GEPA (1,290 calls, 9h58) returned that text unchanged and SkillOpt rejected all 20 edits [R, same source].
- "Smarter" may mean "better formatted": of 18 MATH answers GEPA repaired on DeepSeek V4 Flash, 12 had hit the 4,096-token limit and 6 were format mismatches [R, same source].
- **Lessons may act like a placebo.** In ReasoningBank on WebArena, removing the lessons hurt, but replacing them with unrelated or meaningless text did little harm. Same trend on Qwen3-14B and 32B; distraction is "especially common for smaller models" (June 2026) [R] — [2601.22436](https://arxiv.org/pdf/2601.22436)
- Positive case: GEPA on a GPT-5.4 research agent, 500 tasks on unseen topics, 0.702 to 0.781, positive in all three repeats (Oct 2026) [R] — [2610.12601](https://arxiv.org/pdf/2610.12601)
- Memories carried across coding benchmarks: +3.7 (GPT-5-mini), +2.6 (DeepSeek V3.2), +1.8 points (Qwen3-Coder-480B) (Apr 2026) [T] — [2604.14004](https://arxiv.org/html/2604.14004)

### Inferences
- Our instructions are, I assume, already hand-tuned, so zero gain is the likelier outcome.
- First count Muse's cut-off or badly formatted answers. That fix needs no optimizer.

## 3. Cost, number of tasks, and who writes the lessons

### Takeaway
The MATH gain took 250 tasks and 430 answers. A stronger writer helps clearly.

### Cited Findings
- 27B study: 150 practice + 100 check tasks. GEPA took 430 answers (12h48) on MATH and 1,220 (13h25) on HotpotQA. SkillOpt took 25h54 and 40h23. The writer was Claude Opus 4.8 [R] — [2610.26020](https://arxiv.org/pdf/2610.26020)
- SkillOpt used 20.8M to 213.8M training tokens per benchmark (GPT-5.5). The model as its own writer kept **56 to 74%** of the gain from a GPT-5.5 writer (GPT-5.4-mini and nano, two benchmarks) [R] — [2605.23904](https://arxiv.org/pdf/2605.23904)
- Feedback must say *what* failed. Detailed feedback gave +0.075 on unseen tasks, a bare score -0.021 (GPT-5.4, 120 tasks, two repeats) [R] — [2610.12601](https://arxiv.org/pdf/2610.12601)
- Self-written skills averaged -1.3 points in SkillsBench (Feb 2026) [S] — [2602.12670](https://arxiv.org/abs/2602.12670)

### Inferences (my arithmetic)
- Assuming 36 to 49 tokens/s is the total over four lanes, an 8-hour night gives 1.0M to 1.4M tokens.
- 430 MATH-type answers (about 1,220 tokens each) take 3 to 4 hours; at 5,000 tokens each, 12 to 17 hours.

### Gaps
- No test found of a 30B model writing its own lessons.

## 4. How long may the learned text be?

### Takeaway
Useful texts had about 400 to 2,000 tokens. I found no measured limit for a 30B model.

### Cited Findings
- SkillOpt's final texts (GPT-5.5): 379 to 1,995 tokens, median about 920, from 1 to 4 accepted edits [R] — [2605.23904](https://arxiv.org/pdf/2605.23904)
- On the 27B model, GEPA raised MATH input from about 163 to 1,414 tokens and total tokens by 63%, yet answers came 31% faster [R] — [2610.26020](https://arxiv.org/pdf/2610.26020)
- **Sources conflict on the form of memory.** One finds full past examples matter and summaries are mostly ignored [R] — [2601.22436](https://arxiv.org/pdf/2601.22436). The other, fetching three entries per task, finds short insights best (0.560) and full examples weakest (0.534), against 0.523 without memory (GPT-5-mini) [T] — [2604.14004](https://arxiv.org/html/2604.14004)

### Inferences
- Keep fixed text under about 1,000 tokens; fetch at most three entries.

### Gaps
- No comparison of fixed against fetched text on a 30B model found.

## 5. Most interesting finding, why it could fail, smallest honest test

### Takeaway
**Do not store lessons. Keep one short guide on how to write a skill, write a fresh skill for each task, then throw it away.**

### Cited Findings
- This method (GSO) had the best unseen score on all six benchmarks. SWE-bench Verified, two repositories not used in practice, 40 tasks: **17.5% to 47.5%**; best other method 25.0%. Spreadsheet, 40 tasks: 27.5% to 60.0%; best other 40.0% (7 Oct 2026) [R] — [2609.39148](https://arxiv.org/pdf/2609.39148)
- The same model did every step, with no stronger writer. People wrote the starting guide; the appendix prints it. An edit stays only if it repairs more than twice as many tasks as it breaks [R, same source].

### Why it could fail for us
- GSO also checks its output and may **retry once; the other methods do not**. Part of the gain may be the retry.
- The model has 480B weights, and 40 tasks are few. By my calculation 19 against 7 solved is unlikely to be chance (p=.008); 19 against 10 is unsettled (p=.06).
- Muse already thinks at length, so a written skill may add nothing.
- I found no result for the starting guide alone, before improvement.

### Smallest test (my proposal)
1. **Tasks:** 150 never used for tuning: 75 coding, 50 security repair in our own code, 25 general, scored by tests or fixed answers.
2. **Control arm:** today's instructions + "write a short plan" + own check + one retry.
3. **Test arm:** the same, but the plan step uses the GSO starting guide. Both arms get equal token limits and alternate task by task.
4. **Pass mark, all three:** at least 12 more tasks solved (+8 points); wins more than twice the losses; paired sign test p<.05.
5. **Power (simulated, sign test only):** if the method truly wins 10% and loses 2% of tasks, 150 tasks detect it about 80% of the time; 60 tasks only 27%.
6. **Cost:** 300 runs at an assumed 5,000 tokens = 1.5M tokens, about 9 to 12 hours. Time 10 tasks first; agent runs may be longer.
7. **If it passes:** spend the next night improving the guide with the two-to-one rule. **If it fails:** drop this direction, except for output-format rules.
