# Getting more out of 2 to 8 parallel tries

Marks: [S] = I read the paper's results; [R] = source read through a page reader; [W] = search result only. "Points" = percentage points.

## 1. Telling tries apart by running them

### Takeaway
Best-supported step without extra model words: drop tries that fail the public tests, run the rest on generated inputs, take the largest group that behaves alike.

### Cited Findings
- SEP (Apr 2026) [S]: LiveCodeBench, 438 tasks, **5 tries**, 7 models of 4B-20B. One try 56.6% on average, SEP 63.3%, model as judge 56.9%, any-of-5 67.5% (averages computed by me). gpt-oss-20b 82.7→87.9; Qwen3-14B 82.7→84.5. With 10 tries 56.5→64.7, of which 4.0 points are lost without the public-test filter. — [2604.06485](https://arxiv.org/pdf/2604.06485)
- DiffCodeGen (May 2026) [S]: no tests at all, fuzzed inputs, LiveCodeBench v2: 47.4% (1 try) → 51.9 (4) → 53.8 (8) → 54.4 (18); apparently GPT-4.1-nano. Qwen2.5-Coder-14B gained only 3.1, with 18. — [2605.20473](https://arxiv.org/pdf/2605.20473)
- SemanticVote (May 2026) [S]: the inputs matter more than the voting rule; random or example-only inputs lose up to 11.3 points against model-written ones (HumanEval+, 100 tries). — [2605.08680](https://arxiv.org/pdf/2605.08680)
- Self-written tests fail with weak models. CoSPlay (May 2026) [S], Qwen2.5-7B: 14.6% of its first tests were correct; picking by them gave 26.5 / 24.8 / 27.2 / 22.5% with 16 / 64 / 128 / 256 tries. — [2605.23491](https://arxiv.org/pdf/2605.23491)

### Inferences
- Ask Muse for inputs only, never for expected outputs.
- For repair: a try that behaves like the broken program on every input fixed nothing visible. No paper found on this.

### Gaps
- I did not find whether SEP's rivals also used the public tests, so its gain over "public tests alone" is unknown.

## 2. Combining instead of picking

### Takeaway
Untrained "read your tries and write a new answer" gives little on code. Training helps. For repairs, mechanical merging beat model-written merging.

### Cited Findings
- PatchFusion (Jul 2026) [S]: keeps edits that at least 2 candidates share, drops the rest; no tests, no model, 3 ms per bug. Defects4J, 371 bugs, **one model's 10 tries**: random pick 47.3, best single sample 62, most central patch 73, PatchFusion **87** plausible repairs. The merging step alone: 78→87, no losses. SWE-bench Verified (500 bugs, candidates from 6 leaderboard entries): 426, against 388 random. **DeepSeek-V4-Pro writing a fused patch: 317, worse than random.** — [2607.01597](https://arxiv.org/pdf/2607.01597)
- Self-aggregation (v2, Feb 2026) [S], Qwen3-4B-Instruct, LiveCodeBench v6, 1,055 tasks: 49.6% → 51.9 after one round over 4 tries; 56.7 needs 16 tries × 10 rounds. During rounds, any-try-right on code *falls* 6-8%: right programs get lost. — [2509.26626](https://arxiv.org/pdf/2509.26626v2)
- PaCoRe (Jan 2026) [R], 8B, **trained** for this, 4 tries + synthesis: LiveCodeBench 70.6→75.8 (34k→188k tokens), HMMT 75.4→88.1; voting over 4 gave 82.3. The untrained start model could not use the extra tries [W]. — [2601.05593](https://arxiv.org/html/2601.05593v1)
- AggLM (Sep 2025) [S], 8 tries of Qwen3-8B, combined by a 1.7B model, against voting: untrained −1.7 / −2.0 / +4.0 / +1.3 points on four maths sets; trained +0.8 / +1.0 / +8.4 / +4.3. — [2509.06870](https://arxiv.org/pdf/2509.06870)
- Agent coding (Meta, Apr 2026) [S], frontier models, 100 SWE-bench tasks: a new run that reads **4 short summaries** succeeds in 2-2.5% of cases if 0 of 4 were right, 47-50% if 1 of 4, 66-80% if 2 of 4. Gemini 3.1 Pro: 72.7→76.9 with 4 summaries, 73.8 with one. — [2604.16529](https://arxiv.org/pdf/2604.16529)

### Inferences
- There, synthesis doubled the odds of a blind pick when 1 of 4 was right, but hardly ever rescued 0 of 4. Use it only when tests and behaviour groups leave a tie.

### Gaps
- No untrained 30B result with 4 tries on code repair found.

## 3. Signals from inside the model

### Takeaway
**Warning for our tie-break:** in thinking mode, higher answer probability can point to the *wrong* answer.

### Cited Findings
- Sep 2026, preprint, one author [S]: 74,944 samples, 8 models (7B-32B), 5 maths/science sets. In a fitted six-signal selector, answer log-probability has a **negative** weight in all four thinking models (Qwen3-8B −0.18, Qwen3-32B −0.38, Olmo-3 7B −0.10, 32B −0.25). With thinking off, Qwen3-8B turns positive (+0.13). 280 combinations of confidence weighting, none beats plain voting after correction. Shorter is better: AUROC 0.84-0.93 on MATH-500, but 0.08-0.22 lower on other sets. Spread of the answers: 0.83-0.88 on average. — [2609.32035](https://arxiv.org/pdf/2609.32035)
- Probability-based picking barely changes when the logic between steps is destroyed (Jun 2026) [abstract]. — [2601.13735](https://arxiv.org/pdf/2601.13735)

### Inferences
- That paper measured the final answer's words on maths, not a program's average, so our case is open. Its AUROCs mix easy and hard tasks: judge only pairs of tries of the *same* task.
- Safer tie-break until measured: behaviour group, then the shorter thinking.

### Gaps
- No within-task numbers for code from a 30B thinking model found.

## 4. Stopping early

### Takeaway
Papers claim 20-30% savings; a rival's test shows real accuracy losses. For code, stop on tests, not on confidence.

### Cited Findings
- Parallel-Probe (Feb 2026) [S]: about 25% fewer tokens at nearly equal accuracy, but with 64 tries and models up to 8B. — [2602.03845](https://arxiv.org/pdf/2602.03845)
- Tested by a rival method's authors (ParaTempo, Aug 2026) [S], Qwen3.5-35B-A3B, 16 tries, AIME 2026: voting 87.5%; Parallel-Probe 76.7 (−29% tokens); DeepConf-low 65.0; ParaTempo itself 83.3 (−30%). On HMMT25 ParaTempo gains (69.2→73.3), but with gpt-oss-20b it loses on both (90.0→86.7; 68.3→63.3). — [2608.16425](https://arxiv.org/pdf/2608.16425)

### Inferences
- All need a short final answer to compare; programs have none until written.

### Gaps
- Nothing found for 4 tries or code.

## 5. Different starts

### Takeaway
Same prompt four times, at normal temperature, is the better default.

### Cited Findings
- DiffCodeGen [S]: 18 identical prompts did at least as well as 18 varied ones in 7 of 9 comparisons. — [2605.20473](https://arxiv.org/pdf/2605.20473)
- AIMO-3 study (Apr 2026) [S], 50 problems, 8 tries, gpt-oss-120b: mixing strategies lowered the score; nothing helped Qwen3.5-35B-A3B either (10 problems). — [2603.27844](https://arxiv.org/pdf/2603.27844)
- Opposite: varied prompts gave +9.5% any-right on code, but at 100 tries [W]. — [2502.11027](https://arxiv.org/html/2502.11027v4)

### Gaps
- Mixed thinking efforts: nothing found.

## 6. Smallest honest test on the 960 saved answers

### Takeaway
All of this is free: processor time only, no new words. Run the programs on Kaggle, not on the laptop.

### Inferences (my design)
1. Count tasks with 0, 1, 2, 3, 4 right. Only 1-3 can show a picking gain; report blind pick (exact average) and any-of-4 as floor and ceiling.
2. Baseline is **public tests, then average over the survivors**, not one try.
3. Fix rules on 120 tasks, judge once on the other 120. Compare: probability (both signs), shortest, behaviour group, most central patch, shared-edit merge.
4. Replay stopping: end all lanes when the first try passes the public tests. Count words saved and hidden failures.
5. Paired exact test: with 20 tasks changing, 15:5 is needed (p = 0.04); with 10, 9:1.

## 7. Closing

- **Most interesting:** a repair can be assembled from edits that several tries share, even if no try is right, without the model (PatchFusion; 8 of its 20 extra corrections were patches no candidate contained).
- **Why it could fail for us:** 4 tries, not 10; merging alone added only 9 of 371; Muse may rewrite whole programs, leaving no shared small edits; "plausible" there means passing tests, not proven right.
- **Smallest test:** on the 240 tasks, compare each try with the broken program, keep edits found in at least 2 tries, run hidden tests. Look first at tasks with 0 of 4 right: no picker can win those.
