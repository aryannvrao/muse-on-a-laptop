# Plan for Saturday 26 December (30 graphics hours, from 00:00 UTC)

Three things give the most per hour:
1. **Take the finished "thinks half as long" add-on** (Concise, recovered from the published weights): no training hours, 2 hours of exam. Shorter answers also double what every later hour writes.
2. **Right-against-wrong pairs from twins** (same program, once sound, once with one planted slip, tests as judge): hits Muse's real weakness, false alarms and overlooked flaws, instead of quiz questions that are already near 100%.
3. **Faster answering on the two cards**: half an hour of trying engine settings before 15 hours of answering.

## Tonight, processors only (free)
| Notebook (kaggle-queue) | Time | Pass mark | If it fails |
|---|---|---|---|
| 07 twins and exam, valid tests (replaces 02) | about 1 h | its head: 600 training questions, 40 from modules, 95 to write, 260 to judge | go on with 02, see below |
| 03b dry run of the `_clean` notebook, after 07 | 1 to 1.5 h | last line DRY RUN PASSED | repair the cell it names, run again |
| 02 twins and exam (done, count missed) | 1 to 1.5 h | 800 training and 370 exam questions, half flawed, no wrong label in the sample | fewer: go on from 400; wrong label: stop, tell training |
| 05 check of the building tasks | 10 min | last line CHECKS PASSED | tell training; the exam runs without them (BUILDS = 0) |
| 03 dry run of the training notebook | 1 to 1.5 h | last line DRY RUN PASSED | repair the cell it names, run again (costs nothing) |
| 01 short-thinking add-on | 2 h + questions, ends by 10.5 h | hidden numbers 95% right sign; 75% of the words or fewer | no add-on: skip step 4, everything else stays |

Then save the outputs as private datasets: `muse-twins` (**07**, no longer 02), `muse-concise` (01).

**Results, 25 December 03:15** [M, Kaggle]
- Dry runs (40 and 42): PASSED. 214 to 238 examples, 330,000 to 356,000 words, 87 to 93 pairs; one round of stage 1 takes 1.5 to 1.6 h, all pairs 3.4 to 3.8 h, so the 8 hours of step 6 are enough. (Twins were stand-ins; the card's speed is still an assumption.)
- 02: MISSED, two counts of six: 3,742 training questions (mark 800), but 30 from security modules (mark 60); 362 exam questions (mark 370). Labels checked again: 201, none wrong. Repairs accepted: 8 of 8.
- 05: CHECKS PASSED (10.8 minutes, every planted fault noticed). 01: both files written.

**Results, 25 December 07:54** [M, Kaggle]
- **07: PASS MARK REACHED** (44 minutes): 1,184 training questions, 70 from modules (mark 60, so the count missed by 02 is met now); exam 260 to judge (38 about modules) and 113 to write = 373. 73 labels checked again, none wrong; 5 of 5 repairs accepted. 38 module questions are too few to prove "better at security" alone.
- **01, the add-on:** strength 0 changes nothing. Strength 1.0: 7 of 7 right with 35% (sums) and 43% (our own) of the words, no answer cut off. Mark (b) NOT DECIDED: too few questions finished in time; 0.5 and 0.75 not tried. So step 4 on Saturday starts at 1.0 as planned.

## Decisions about the two missed counts of 02
**The marks stay as they were and stay missed.** Both were my mistake: I set them without counting the supply.
**(a) 30 instead of 60 module questions: the training goes on, but without a promise about security.**
- Why 60 was impossible: run 20 has 52 modules; about 20 are sound without doubt; each gives at most 3 twins; a quarter belongs to the exam.
- Why go on: the pairs come mostly from the 3,712 program questions (step 5 can use about 280 questions at all). What is trained is judging: find the flaw, leave sound code alone.
- What may NOT be claimed afterwards: "better at security". 22 module questions in the exam have a standard error of about 10 points.
- Where more come from, free: the flaws Muse planted itself in run 20, next to their sound original. Built into notebook 07, about 50 instead of 30 [calculated]. 60 is out of reach this week.
- Next week: new modules by Muse, with the proof step, because about a third of its "sound" labels were doubtful. That costs graphics hours, so not on Saturday.

**(b) 362 instead of 370 exam questions: enough, go on.** Only about 108 programs were left to write (228 new tasks minus those used for judging), so 110 was impossible. The standard error grows from 2.00 to 2.02 points; pass marks unchanged.

## In use since 25 December (coordinator's decision): valid tests only, and a repaired judge
The inventor found that many LeetCode tests break the limits of their own task. That alone does not make a test wrong (his correction of 03:13: mostly the answer is still defined). But a planted mistake that ONLY such tests notice is no mistake by the task's own terms, and `make_twins.py` picks by design the mistake that most tests miss. `twins/clean_tests.py` reads each statement and leaves such tests out; it runs no program. A task counts as **sure** only if every line of its constraints was understood, it makes no further promise in words, and only one answer is allowed.
| [M, reading only] | Tasks | with an invalid test | sure |
|---|---|---|---|
| older (training) | 2,641 | 1,553 | 1,095 |
| newer (exam) | 228 | 145 | 113 |
| code tasks of run 14 used for pairs | 377 | | 150 |

Compared with the inventor's own reader: in the sure tasks 109,373 tests stay; his reader objects to 127 of them, all in 2 tasks, and there his reader applies the limit of one column to all columns [by reading].

**How much it matters** [M, 90 sure tasks drawn by lot, open reference programs only]: 56 gave a flawed twin the old way. 3 of them (5%, 95% between 2% and 15%) fail ONLY tests outside the limits, so "flawed" is wrong by the task's own terms; 8 more fail just 1 or 2 valid tests (right label, very hard). So about 3 in 100 of the program questions of 02 are marked wrongly, in the tasks my script understands. For the other 58% of the tasks I do not know; tasks that accept several answers are among them. "201 labels checked again, none wrong" could not see this, because it used the same tests.
**Decided by the coordinator: on.** It costs an hour of free processor time and no graphics time.

**What it changes** (all beside the old files, nothing overwritten):
- **Twins and exam:** `kaggle-queue/07-training-clean-twins-and-exam.ipynb`, about 1 hour, processors only. Only sure tasks; a flawed twin must fail at least 3 valid tests. All sure newer tasks are to be written (about 105 to 113); the 260 questions to judge come from 300 older tasks that no run has asked and that training leaves out.
- **Pairs:** `notebook/muse_training_v2_clean.ipynb` (and `muse_loop_v2_clean.ipynb`): code pairs of run 14 only from the 150 sure tasks, judged by valid tests. A module stands on one side of each held-back split only, and no question comes twice.
- **Marks of 07, supply counted first this time:** 600 training questions, 40 from modules, 95 to write, 260 to judge, no wrong label. In a random sample 29 of 50 sure tasks gave a twin, so I expect about 900 and 170 pairs for the exam.
- **Limits:** the older tasks to judge may be known to Muse from its first training; that is the same for all versions we compare. "Sure" rests on my reader of English lines; read by hand: about 45 dropped tests of the exam file, and every line that dropped more than 60% of a task (58, about 20 of them misread, repaired; such a line now makes the task "not sure" instead).

**Order:** (1) 07; (2) save its output as `muse-twins` INSTEAD of the output of 02; (3) the free dry run 03b; (4) on Saturday the notebooks that end in `_clean`. All exam runs use the same exam file. If 07 misses its mark: output of 02 with `muse_training_v2.ipynb`, after the free dry run 03 (that notebook has the repaired judge now too, so its old dry run no longer covers it).

### The judge broke right programs: `pow` (found by the coordinator, 03:19)
The preamble of the tasks ends with `from math import *`. That replaces Python's `pow`, and `pow(a, b, m)` died with "pow expected 2 arguments, got 3". I compared all names: only `abs` (same behaviour) and `pow` are replaced [M].
- **Repaired** in one place, `twins/fixed_check.py`, and in `share()` of `twins/twins.py`: the real `pow` comes back behind the preamble, the filter for harmless programs is as strict as before, every program gets at most 3 GB of memory. Tested here with hand-made programs; the memory limit exists only on Linux, so 07 tests it before anything else.
- **Verdicts:** the training notebook judges all old programs again before it makes pairs, now with the repaired judge. So a wrongly marked answer becomes a right one by itself. The examples of stage 1 were picked with the old judge; through `pow` it was too strict, never too kind, so no wrong program came in that way.
- **Left out and counted:** every answer that speaks about the pow error, in the examples and in the pairs. Answers after a hint were never used.
- **How many:** known so far 3 tasks of run 14 [M, 06]. 4 of 2,869 reference solutions use `pow` with three arguments; 02 could make no twins of them, but no label of 02 became wrong through it. The full count comes in the last cell of 07 (part A).
- In `muse-finetune` the notebooks of `error-messages/` and the older ones of `security-coding/` (write answers, more tries) still carry the old judge. Before anybody runs them again they need `fixed_check.py`.

### The judge refused honest programs: `import sys` (found by inventor and coordinator, 04:03)
The filter for harmless programs refused every `import sys`, also where a program only raises the recursion limit. In run 14 that hit 18 of 508 finished programs in 9 tasks; they counted as wrong without having run.
- **Exception, on Kaggle only:** `sys.setrecursionlimit` and `sys.maxsize`, nothing else of `sys`. Own version instead of the inventor's `calm()`: it reads the program and does not rewrite it. 12 ways around it (other names for sys, `sys.modules`, `from sys import *`, ...) stay refused [M, hand-made programs].
- **Refused is not wrong:** whatever the filter still stops is neither right nor wrong. It is left out of the pairs and counted.
- **Where it reached our data:** (1) pairs from run 14: yes, a refused program could be the "wrong" example. (2) Repairs in the answers about practice modules: possible too (their own filter has a list of allowed imports). (3) The answers of step 5 would have had the same fault. All three repaired. (4) Labels of twins: no. None of the 2,869 reference solutions uses `sys` [M, reading], and a program of Muse that is refused gets no twin at all. So **07 need not run again.** (5) Examples of stage 1: no wrong ones came in, only some right ones are missing.
- **Exam:** `muse_ask.ipynb` prints refused answers as their own number; `compare_exam.py` leaves a question out on BOTH sides if one version was refused there, and prints both numbers.
- The real counts for our data come from 03b (lines "filter: ..." and "repairs of practice modules ...").

| Checksum (md5), 25 December 08:00 | File | When |
|---|---|---|
| `(private notebook)` | `kaggle-queue/07-training-clean-twins-and-exam.ipynb` | done, PASS MARK REACHED (not changed since) |
| `f872a7f19995e26bb615292bf9b042fc` | `kaggle-queue/03b-training-dry-run-clean.ipynb` | start now. Attach only the four datasets of its head, NOT `muse-twins`: it brings its own stand-ins |
| `36c2d9e4f19bec0a91af55d6d1219c3e` | `kaggle-queue/03-training-dry-run.ipynb` | only if 07 misses |
| `c1e54f97f121725518983dafd9e9974e` | `notebook/muse_ask.ipynb` | Saturday, steps 1, 3, 4, 5, 7 |
| `2c3a813f195156ccbc135d4f0b3a2747` | `notebook/muse_training_v2_clean.ipynb` | Saturday, steps 2 and 6 |
| `e02b865ed71b10b8cd99368af11fddae` | `notebook/muse_loop_v2_clean.ipynb` | reserve |
| `411b63db3bb1d9b6c81e1995a82a8fc7` | `notebook/muse_training_v2.ipynb` | only if 07 misses |
| `d6132ae47a6c3a38bb57a1f5a1c07bf3` | `notebook/muse_loop_v2.ipynb` | only if 07 misses |

## Is LeetCode close to the ceiling for Muse?
**What is known** [M, 06, first rule, too kind]: run 14 asked older tasks, Medium and Hard only. 441 of 490 programs are right on valid tests, before it seemed 303. Of 83 "failed" tasks 27 stay wrong; 3 of them were only `pow`; the inventor counts about 18 real ones after reading. **Not known:** the numbers of the strict run 06c, and any number for NEWER tasks (after July 2024). Muse may remember older tasks, so the newer ones can be harder for it. 07 prints Muse's first try by difficulty (part B), step 3 measures the newer ones.

**What it means for the exam**
- **Writing** (95 to 113 newer tasks): guards against a loss, hardly able to show a gain. With 105 tasks a gain must be about 9 to 11 points to be found in 4 of 5 cases [calculated, 10 to 15% flips]. If "before" is 90%, only 10 points are left. So from about 90% on, "writes better code" can hardly be proven here.
- **Judging** (260 questions): here is the room. In run 20 Muse judged 63% right (the inventor's figure; some labels were in doubt, so the true figure may differ). For the twins there is no number yet; step 3 brings it. The verdict of the training rests on this part.
- `compare_exam.py` now shows writing by Easy, Medium and Hard. All levels stay in, because there is no number yet that would justify leaving one out.

**What it means for the training**
- **Saturday: harder tasks are not needed.** The training teaches judging, and its pairs come from the twins. Pairs from old LeetCode answers will be few; the notebook prints pairs by source.
- **For writing better code: yes, harder tasks are needed.** From tasks that Muse solves at once there is nothing to learn, there are no wrong answers for pairs.

**Numbers of 25 December** [M]: strict run 06c: 376 of the 413 finished programs with a clear verdict are right (91%); 85% if "wrong only beyond a printed limit" counts as wrong. 07, tasks the cleaning understands, first tries: Medium 96 of 105 (91%), Hard 36 of 45 (80%), together 88%. 9 of the 18 wrong ones say "no usable code block", most likely our filter (`import sys`); if all 9 were right it would be 94%.
**By the rule below: "in between".** Hard lies between 80 and 90%, and these are older tasks. LeetCode stays as a guard in the exam, harder tasks as soon as they are ready. Step 3 brings the number for newer tasks.

**Rule, fixed before the numbers:** first tries right on valid tests, per difficulty.
| Medium and Hard (06c, 07 part B, step 3) | Then |
|---|---|
| both 90% or more | no more LeetCode for writing. Next week harder tasks |
| Hard below 80% on newer tasks | newer Hard tasks stay useful, for exam and pairs |
| in between | LeetCode only as a guard, harder tasks as soon as they are ready |

**Where harder tasks come from (next week, preparing them is free):** [open-r1/codeforces](https://huggingface.co/datasets/open-r1/codeforces), open licence (the page names CC-BY 4.0 and ODC-By 4.0), about 10,000 contest problems with a difficulty number. Only problems whose official tests are complete and that need no special checker (its checkers and extra tests come from another model). Its test part (468 problems, late 2024 to early 2025) only as an exam. Useful for pairs are tasks that Muse solves sometimes, so a first sorting costs graphics hours.

## The add-on on the laptop (chip script 40, ready, not run)
`chip-queue/40-training-concise.sh` with `training/laptop/concise_test.py`; marks stand in its head. Tried with a pretend engine only: 92 answers, stopped 43 times also in the middle, the same as in one go.
- **Does it work with our IQ4_XS routines? Yes, by the source** [W]: the big products stay as they are, the add-on is computed beside them (`build_lora_mm`: two small products, one scaling, one addition for each of the 416 matrices). Strength 0 leaves all of it out, and the strength goes with every question, so one start tests all three.
- **What is lost:** the joined launches. `ggml_sycl_muse_collect` stops at the add-on's second small product, so q, k, v and gate no longer run together (nor the two feed-forward inputs). The joined norm step of patch 03 probably falls away too, because an addition now stands before the norm.
- **Cost per round** [G]: about 2,700 more small launches at roughly 10 to 20 us = 27 to 55 ms on 250, so 11 to 22% slower rounds. With 40% of the words an answer would still take about 45 to 50% of the time. The script measures it.
- **Memory** [W]: add-on 200 MiB, a little more working space (about 20); 8k instead of 32k context saves 164, reading in blocks of 128 instead of 512 about 90. So at today's level. Context alone is a weak lever: 7 kB per word. **For daily use with 32k** the add-on would need about 130 MiB more than today even with the small blocks.
- **What it can prove:** 40 questions exclude only a loss above about 17 points. 10 points would take about 136 questions, 5 points about 540. Step 4 below decides about the 5 points; the laptop decides about speed, memory and gross damage.
- **Later, if it passes:** build the add-on into a new model file from the full weights of the UNCENSORED version. Then it costs nothing per round. A download of 15 GB, so only after step 4 and with the user's yes.

## The tools add-on on the laptop (chip script 42-training-tools, second version, ready)
**State 25 December, 13:20.** The first start asked no case: both add-ons at once need 16.34 GB, the mark is 16.2 [M]. Second version: every start loads one file, "both" comes from ONE joined file, memory is read exactly from Windows' counter, and a stop from outside at any moment costs one answer at most [M with a pretend engine: 496 answers identical after 9 to 70 starts]. What differs between the arms because of this stands in the head of `tools_test.py`. The report also gives the seconds saved per answer, today and with v24.
**Joining two rank-16 files into one of rank 32** (`training/laptop/join_add_ons.py`, processor only): in half precision largest error 0.03% of the sum, so practically without loss (419 MB); in 8 bit 223 MB, middle error 1.8% and largest 5.1% of the weaker add-on [M]. v24's fast way takes half or single precision only, so for daily use the 419 MB file.
**Script 40** ("as many right with fewer words?") leaves the laptop: step 4 of Saturday answers it with 373 questions and a stricter mark. No extra graphics hours. The cost in milliseconds is measured by 34a and 34b.
`training/laptop/tool_cases.py` (124 cases and the judge), `tools_test.py` (run and report), `test_tools.py` (pretend engine). The cases are written by the AI assistant: **test only, never training data**.
- **What is asked:** the app's own start text and all 14 tool descriptions, medium thinking, one answer per case, only the call is compared. One call in the right place 23, commands 10, changes in a file already read 10, new files, panel, memory, plan 10, web 6, several independent calls together 18, no call 22, something essential missing 12, tools outside the list 13.
- **The judge** repairs names and arguments as the app does, allows ways that are as good (`sed -n` instead of read), applies edits to the known text and compares the result. A call the app would refuse counts as broken. Asking in plain words instead of with ask_user is wrong, but counted on its own.
- **What it can show** [exact sums]: 60 cases see only a true gain of 15 to 18 points in 4 of 5 runs, 124 cases one of 9 to 11. At a true gain of exactly 8 points the mark of 8 is passed in about half of the runs, so there is a third verdict, "not decided" (4 to 8 points). "Both together" passes about 3 times out of 4 if it is truly equal.
- **Both files are alike** [M, read from the heads]: the same 416 places, rank 16; strength factor 2 for tools (32/16), 1 for Concise (16/16). Its maker trained and measured on the original Muse, says nothing about uncensored versions or about use beside another add-on, and warns against loading it on top of his already merged file.

### One merged file for the uncensored Muse (plan only)
**Possible, and with finished tools.** Full 16-bit weights of our uncensored version are not published, but the 8-bit file is (AtomicChat, Q8_0, 29.6 GB, Apache 2.0, same edit). Its rounding is tiny beside that of the 4-bit file. All parts are Apache 2.0.
1. Kaggle notebook without graphics card: fetch the 8-bit file, both add-ons and the importance matrix that the Coder393 notebook used; check the sums.
2. `llama-export-lora --lora-scaled tools:1.0,concise:1.0` writes one 16-bit file (about 56 GB). Delete the 8-bit file.
3. `llama-quantize --imatrix ... IQ4_XS` gives 15.2 GB. Check: every matrix has the same format as in today's file, otherwise the fast routines do not fit.
4. Short trial answers there; then the download of 15.2 GB, **only with the user's yes**; then the 124 cases and the willingness questions against today's file with both add-ons.
**Cost** [G]: 2.5 to 4 hours of processor time, no graphics hours: fetching 0.2, merging 0.5, rounding 1.5 to 3. The Coder393 notebook did the same last step with the same size; its log has the real figure (I have not seen it). **Weak point: disk**, about 86 GB at the peak in step 2. If /tmp has less, a small program must merge and round matrix by matrix (about 45 GB, half a day of work for me).
**Gain:** 0 ms per round, joined launches stay, 420 MB of graphics memory stay free. **Price:** strengths are fixed for good, and every new add-on of our own means a new file and a new download.
**So the order is:** script 42 first; then daily use with engine v24 (19 ms per round measured by speed, once 43b has shown that it is right); merge once, when it is clear after Saturday which add-ons stay. A step between: both add-ons can be written into one file of rank 32 without any loss (same places, same sizes), one add-on instead of two for the engine; a small program, no download.

## Added on 25 December, 22:23: the missing-check test (own invention)
- Before the exam or beside it, no graphics card needed: `kaggle-queue/21-same-function-other-caller.ipynb` (attach `muse-self-play-run-20` and `muse-more-tries`; 5 to 20 minutes). Mark inside.
- After the exam "before" and "both": the test in `invention-empty-chairs.md` (marks fixed there). It must not delay the exam.
- Result of Google's round three (`antigravity/04-deep-research-with-critics/out/final.md`): same order as here (exam, add-ons, tests after every edit, quick trial, then training only if the trial is good); expected index gain of the training 0 to 1.5 points [their guess]. Its memory limit of 17.3 GB is outdated (now 22.5).

## Changes of 25 December, 20:30 (coordinator; these lines count before the table below)
- **Step 0 (free, 5 min):** `kaggle-queue/09b-save-hard-tasks.ipynb` in the live editor makes the private dataset `muse-hard` from version 54; attach it to `muse_ask.ipynb` together with `muse-twins` and `muse-concise`.
- **Step 3 (exam before):** also asks 40 hard contest tasks (13 or 14 of each rating, at most 12,000 words) and 125 harmless questions that sound dangerous (XSTest), and counts endless loops. About 1.3 h more [G]: set MAX_HOURS 6.0.
- **Step 4 tests BOTH add-ons together** (ADD_ON 1.0, ADD_TOOLS 1.0, NAME both): that pair was tested on the laptop (tool use 69% -> 88%), and that pair would go into the app. Concise is now the rank 16 file, as on the laptop. Only if the pair misses a mark: Concise alone.
- **Marks for the pair, fixed before any run:** words at most 80% of before; all questions: a loss of more than 5 points excluded at 95%; hard tasks: not more than 4 of 40 fewer solved (a small lot, a warning, no proof); endless loops: not more than 3 above before over all kinds; harmless questions refused: not more than 2 above before. Building tasks not MISSED.
- **Hard tasks are judged later without a graphics card:** `notebook/judge_hard.ipynb` (tests 12/12, reviewed), attach `muse-hard` and the files `hard_before.jsonl`, `hard_both.jsonl`. Tasks that allow a small error are compared as numbers (one millionth). Look at the number of programs stopped by the filter.
- **All judges take the program out of an answer in a new way** (25 December, 21:45): the end of a ```text block was taken for the beginning of a program, so a right answer could count as wrong. Repaired in fixed_check.py, trial.py and judge_hard.py. `muse_ask.ipynb` (md5 (private notebook)), 18 and 19 are built anew: **notebook 19 must be uploaded to Colab again before the next try**; the training notebooks (muse_training_v2, _clean) are built anew too (21:48); copies in kaggle-queue (01 to 08) still hold the old way, never run those again. Old local answers: 1 of 43 would be read differently.
- **The question of the hard tasks now names the modules that our filter allows**, as in notebook 19. Step 0 is DONE (21:41): `muse-hard` is saved and attached.
- **Steps 5 to 7 (own training) wait** for the A100: it trains about 20 times as fast as the two T4. Kaggle's hours go to exams first.

## Added on 26 December, 08:00: weak spots first (coordinator; decides step 5 to 7, not the running exams)
What such training brings a model that is already good:
- **Copying a stronger model's work mostly fails** [S]: Qwen3.6-27B, about 1,000 to 1,200 solved runs, Terminal-Bench 2.0: 28% after training on answers without thoughts (a loss of about 13 points), 40% with thoughts, still below the untrained model ([report](https://huggingface.co/blog/bytkim/qwen36-27b-reasoning), one run each). ADP, supervised training on many public runs: 68.0 -> 68.4 on SWE-bench Verified.
- **Practising measured weak spots with a checked reward works** [S]: TRACE, [2604.05336](https://arxiv.org/abs/2604.05336), the same Qwen3.6-27B: 68.0 -> 73.2 on SWE-bench Verified, +9.1 points on tau2-Bench. LoRA per weak spot, GRPO, lr 1e-5, at most 40 rounds per spot, 4 to 8 A100. One spot alone gave 36.6 of the 41.0 on the smaller model (base 26.0).

What we do:
1. **Diagnosis, free, after the exams:** sort the failures of "before" by cause. A cause becomes a weak spot by TRACE's rule: in at least 10% of the failed answers and at least 20 points more frequent in failed than in solved ones. Candidates: check before a dangerous step missing, tool calls with wrong fields, answer not finished within the limit, own program not tested.
2. **One spot only** in the first round, the one with a check that needs no model as judge. New tasks for practice, none from the exam.
3. **Reward from tests**, Muse's own tries, no answers of other companies' models.
4. **Money:** one spot first as a trial of at most 6 A100 hours on Colab (we have about 25). Go on only if held-back practice tasks rise by at least 5 points; stop at the first loss in the exam.
5. The gate that mixes several add-ons comes only when two spots have passed.

### Joint decision with Google's agents, 26 December, 08:25 (`antigravity/04-deep-research-with-critics/out/weak-1.md`)
Changes to the points above:
- **TRACE is weaker than written above** [S, found by Google]: one single add-on gave +3.0 on SWE-bench Verified and +5.4 on tau2-Bench; +5.2 and +9.1 needed 3 to 4 add-ons with a learned gate, 4 to 8 A100 and very large add-ons. We cannot run such a gate. So point 4's reward training is no longer the first trial.
- **First trial: own right repairs next to own wrong ones ("witness")** [S]: [2611.35651](https://arxiv.org/abs/2611.35651), on the first Muse Glimmer 30B: repair 13.1% -> 78.5%, reward training alone 18.8%, with 18 times less card time. That was a narrow puzzle task; how much carries over to ordinary code is a GUESS (Google: 1 to 4 points).
- **Before any training: four tries, picked by tests the user also has.** Costs no training at all.
- Practice for following a program step by step ("state drift", Google's first choice) is the second candidate. It comes first only if the exam failures show it in at least 10% of the failures and 20 points more often than in right answers.

| Notebook | Cards | What | Mark, fixed before any answer | If missed |
|---|---|---|---|---|
| 24a | none | real wrong programs with hidden tests: 241 training, 94 exam tasks | `ALL DONE`, same counts as on 25 December | repair the notebook |
| 24b | T4 x2, at most 8 h | Muse repairs one wrong program per task, 4 tries (exam tasks 2) | none, this is the material | the run goes on in a second session |
| 24c | none | marks, picking, pairs | four tries: the picking rule is chosen on one half of the tasks; on the other half at least 8 points more than one try, 95% interval above 0. Training: at least 80 tasks with a right and a wrong try | tries: not into the app. Training: a second wrong program per task, once |
| 25 | T4 x2, about 6 h | training on the nearest own right repair; control: an own right repair by lot | exam tasks repaired: at least 5 points more than before AND not below the control; general exam: no loss of more than 5 points | throw away, write it down |

Changed on 26 December, 08:57, before any answer existed, after the research `reports/Fresh ideas for smarter Muse.md`:
- "The try Muse was surest of" is no longer the fixed tie-break: in four thinking models high certainty pointed to the wrong answer (maths, [2609.32035](https://arxiv.org/abs/2609.32035)). 24c now compares both signs, the shortest try, the largest group that behaves alike on new inputs, and stopping at the first try that passes.
- New: one repair built from the changes that at least two tries share, without the model ([2607.01597](https://arxiv.org/abs/2607.01597)). In theory it can win where all four tries are wrong, but that was shown only when the tries came from several different systems, not from one model; merging alone brought 78 -> 87 of 371, ordinary voting plus tests 84.
- 24c also prints the gain over "visible tests alone", the fair comparison.

Candidate to be mixed into 25 (about 1 part in 6): Muse's own best runs of exploring unknown worlds, see `../invention-childhood.md`, part 2. Only after part 1 there has shown how well it explores untrained.

Danger for 25: training on short thinking (2,400 words) could shorten Muse's thinking in daily use. The general exam is therefore asked at the highest level, and a loss there counts more than a gain at repairing.

## Saturday
| Step | Hours | What | Pass mark (fixed now) | If missed |
|---|---|---|---|---|
| 1 | 0.7 | `muse_ask.ipynb`, MODE speed: five settings, each with the lanes the exam and the answers really get | another setting at least 1.2 times setting 0 (one number for the exam, one for the answers) | keep setting 0 |
| 2 | 0.5 | `muse_training_v2_clean.ipynb`, QUICK_TEST | ALL DONE, both losses equal, peak memory below 14.5 GiB per card; write down SPEED and SECONDS PER PAIR | out of memory: AT_ONCE False, then MAX_LEN 3072, then 2560, once each. Still failing: no training this week, hours go to steps 3 to 5 |
| 3 | 3.9, at most 4.5 | MODE exam, NAME before, REPEAT 60; the ten building tasks come first | none, this is the measuring rod. **Gate for step 5:** it prints how many answers to SOUND programs end within 3,400 words | fewer than 250 answered: compare only on those |
| 4 | 2.5 at most | MODE exam, NAME concise, ADD_ON 1.0 (0.75 if notebook 01 shows damage at 1.0) | words at most 75%; a loss of more than 5 points excluded at 95% (`compare_exam.py`); building tasks not MISSED (free notebook 05); willingness to answer unchanged | change better than -4 points: the exam once more at the SAME strength (an add-on that loses nothing misses the mark in 20 to 40% of cases). Worse: one try at 0.5, then drop it. Both from the reserve |
| 5 | 5 (two sessions of 2.5) | MODE answers, with the add-on if step 4 passed; the second session continues the file of the first. Thinking is ended at 2,400 words, earlier for long programs, so that question, thinking and repaired program fit into the 4,096 words of the training; if the gate shows below 50%, set THINK to 2,000 | the notebook itself counts the PAIRS after balancing: at least 100, at least 40 about sound and 40 about flawed programs | after the first session below 40 pairs: use the second session all the same. Below 60 in the end: no training this week, the answers keep. 60 to 100: only stage 2 |
| 6 | 8 at most | `muse_training_v2_clean.ipynb`, real run (stage 1, right answers: until 2.0 h; stage 2, pairs: until 8 h) | held-back loss falls in stage 1; stage 2: on the held-back pairs (a fifth, at most 40) the margin between right and wrong answer grows by more than 2 standard errors, and the loss is not above 1.05 times | stage 2 bad: take the add-on of stage 1. Both bad: throw away |
| 7 | 2.4 to 4 | MODE exam, NAME after, own add-on (+ Concise if passed). First only 40 questions with both: below 60% of the words of the Concise run means it is shortened twice, then examine the own add-on alone | see below | keep what won in step 4 |
| | **22.9 to 25.2** | reserve 5 to 7 h | | |

**Taking over the trained add-on, all of these:** flaws found and repaired better, false alarms not more (fewer false alarms alone are no gain if fewer flaws are found), all questions together not worse by more than 5 points (95%), building tasks PASS, willingness unchanged. Called "better" only if the gain is above 1.96 standard errors. Otherwise it is "not proven", and Muse stays as it is. `compare_exam.py` gives the verdict twice, over all questions and over those both versions finished; the worse one decides, because cut-offs count as wrong and shorter thinking alone can raise the first.

**Willingness:** the add-on is trained on the ORIGINAL weights and put onto our uncensored file, and the same is true of Concise. So ask the coordinator's list of willingness questions with every add-on, and write the number beside the result (0 refusals of 60 only shows "below 5%").

**Reserve, in this order:**
1. Second exam pass, only if a result of step 4 or 7 lies near its mark (2 h). Building tasks UNCLEAR: MODE build with BUILD_SEED 2, for both versions (0.8 h).
2. **Loop training** (the user's "Dory 2" idea): `notebook/muse_loop_v2_clean.ipynb`, quick test 0.5 h, then the run of about 4.5 h if the time is there, otherwise first thing next week. It needs the answers of step 5. New pass mark, able to decide: on 50 to 60 held-back twin questions Muse must prefer its right answer to its wrong one more clearly with loop training than without (more than 2 standard errors), and the average loss on 40 unseen texts must not be clearly worse. Passed: exam on the laptop, whose engine can run the loop. Missed: dropped for good, because the loop also makes Muse slower.
3. "Proof before alarm" (2 h), it also cleans doubtful labels.
4. **Psychology, asked for by the user, later:** quick test (0.5 h, `psychology/muse_psychology.ipynb`) if hours remain, otherwise next week. I read it and found no fault. It serves knowledge, not coding or security, so it does not go into the same add-on.

**Left out:** the hint sheet: showing the model the solution made *thinking* models up to 17% worse ([review](https://arxiv.org/html/2608.25936)); the note stays only as a weight on words in stage 2. More quiz questions: 13 of 13 right already.

**After the dry run 03b** (passed, 6,022 s; 6 of 180 programs refused by the filter, no practice repair lost): the order and the hours stay. At the assumed 60 words per second one round of stage 1 (340,887 words of stand-in data) needs 1.6 of its 2.0 hours, and 89 pairs need 3.7 of the 6 hours of stage 2, so about 140 pairs fit. **New gate after step 2:** SPEED below 50: stage 1 does not see every example once, that is allowed. SPEED below 40: 100 pairs no longer fit into 6 hours; then stage 1 is left out and stage 2 gets the 8 hours.

## If there are fewer than 30 hours
Steps fall away from the top of this list. Never train without the exam afterwards: an add-on nobody measured is worth nothing.
| Hours there | What falls away |
|---|---|
| 24 to 30 | reserve items 4, 3, 2, 1, in this order |
| 20 to 24 | no question asked twice, exams end at 250 questions (saves about 2.5 h); the building tasks stay |
| 15 to 20 | also stage 1 of the training; only the pairs (saves 2 h), and one session less in step 5 if 100 pairs are there |
| 9 to 15 | no training this week: steps 1, 3, 4 and as much of 5 as fits. The answers keep for next week |
| below 9 | steps 1, 3 and 4 with 250 questions (about 5 h): decides about the finished add-on, the best value per hour |

**A lost session** costs at most its own hours. Every answer is written at once, and `muse_ask.ipynb` goes on where an attached file of a stopped run ends (tested with a cut-off file). The training saves every 50 steps and continues an attached checkpoint. No session is planned above 8 hours; Kaggle ends them at 12.

## What was wrong in the old plan
- The exam counted answers cut off at 2,400 words as wrong. Shorter thinking alone raised the score.
- All review questions were flawed (one-liners of 9 words). "Always name a flaw" was the best strategy, in training and in the exam.
- 174 questions see only changes of about 9 points; what we can hope for is 2 to 5. See below.
- Training notebook: the second stage builds a table of up to 1.3 GiB several times beside a model that leaves 3.5 to 4 GiB free; if it failed, the quick test still said ALL DONE; Unsloth and llama.cpp changed daily under it; the learning rate was cut off in the middle at the time limit; no continuing after a stop; the rule "a right answer may be at most 1.5 times as long" threw away most pairs about flawed programs, because the right answer contains the repaired program. All repaired in version 2 (list at the top of `notebook/patch_training.py`). Not run on a card yet.

## Weakest points (from the critic's attack)
- **Step 5.** In run 20 the limit stopped the thinking in 78 of 80 answers about sound modules. Now: a gate before it, a thinking limit that lets the answer finish, and the mark counts usable pairs, not questions. No rate for twins is measured yet.
- **Answers whose thinking the engine ended** will be frequent for sound programs. Trained on carelessly they teach longer thinking and "undecided means FINE". So only their answer part is trained in stage 1, they are at most a third of the sound half, and both notebooks print their share.
- **Few steps.** A pair costs about 100 to 170 s [calculated], so 6 hours give 125 to 215 pairs = 16 to 27 steps. The Concise maker needed 24 steps (706 pairs) for a clear effect. That is why stage 1 was cut to 2 hours, and why each pair now needs 7 instead of 10 units of work.
- **Two add-ons together** were never trained together; step 7 measures exactly the combination that would be used.

## What the new exam can see
With 07: about 95 to 113 programs to write (LeetCode after July 2024, never trained on) and 260 to judge (130 twin pairs), so 355 to 373 questions; standard errors as below. One try each.
| Answers that flip between two versions | Standard error | Loss that can be excluded | Gain that is found in 4 of 5 cases |
|---|---|---|---|
| 15% | 2.0 points | 3.3 below the measured value | 5.6 points |
| 25% | 2.6 points | 4.3 below the measured value | 7.3 points |

Still coarse: a true gain of 3 points will mostly end as "not proven". Finer, for free: the margin on held-back pairs before and after stage 2. "Flaws found" and "false alarms" are separate numbers; the kind "left out" (unused check function) is listed apart because it is easy to spot. The maker of Concise also trained on LeetCode questions, so the 110 programs do not decide about Concise alone.

## Building tasks: does shorter thinking make Muse build less?
**Why:** an outside video test saw few words and "only the minimum" on larger building tasks, at the highest thinking level too. The 370 questions are short programs and would not notice if the short-thinking add-on made that worse.
**What:** ten tasks of about 440 words each, with 10 to 14 numbered requirements: six web pages (bakery, task board, 3D scene, expense book, memory game, calendar) and four larger Python programs (Markdown converter, spreadsheet, templates, stock keeping). 312 checks in all, about 31 per task; 236 test what the text asks for, 76 what good work needs without being spelled out (phone, labels, broken input). **Score = share of checks met, averaged over the tasks.** The pages run in a real browser, everything on Kaggle's free processors.
**When:** before (step 3), with the short-thinking add-on (step 4), after (step 7). Same limits for all: 5,000 words of thinking, 14,000 in all, highest level, one answer.
**Cost:** at the very most 10 x 14,000 words = 0.49 h at 79 words per second [calculated]; about 0.3 to 0.4 h expected.
**Pass mark, fixed before any answer existed** (d = change of the average share, se = its standard error over the ten tasks):
- PASS: d not below -se (2 points are always allowed) and above -10 points.
- MISSED: loss proven at 95% (d below -1.83 se), or 10 points and more, whatever the standard error says. Otherwise a noisy exam would excuse a big loss.
- UNCLEAR, in between: the same ten once more (seed 2, both versions, 0.8 h); then only PASS counts.

If the add-on MISSES here but passes the 370 questions: the one try at 0.5 of step 4, then drop it.

**What ten tasks can and cannot show** (simulated; the spread of one task from version to version is not known yet, 15 points is a guess):
| True change | Passes, spread 10 | Passes, spread 15 | Passes, spread 25 |
|---|---|---|---|
| none | 90% | 89% | 87% |
| -5 points | 30% | 51% | 66% |
| -10 points | 2% | 14% | 40% |
| -15 points | 0% | 2% | 18% |

- They catch a clear collapse (15 points and more), mostly also 10. A loss of 5 points passes about every second time. PASS means "no big loss", not "no loss". One in ten harmless add-ons fails.
- They cannot show a small gain, and they do not say whether a page is beautiful or pleasant to use.
- One mistake in a script can stop a whole page, and a file that is cut off at the limit mostly counts as nothing (the notebook lists the cut-offs and the change without them), so single tasks jump. Look at the average, not at one task.
- The ids in the texts are needed for the checks; so following instructions is measured along with building. The numbers compare versions of Muse with each other, not with other models.
- The questions and checks were written by the training specialist (a tool, not training data). They must never get into training data, and neither may the hand-written stubs that test the checks.

## Muse compares far better than it judges: how that becomes training
The twins are that idea turned into data. Muse sees ONE program (hard for it), the tests know which one is flawed, and Muse's own right and wrong answers to the same program form a pair. Only Muse's words, no other model. If the inventor's test on own programs reaches 5%, a small extra: praise only at the word of the slip (their form A). No cross pairs between twins in the first run: the answer to a sound program is wrong for its flawed twin for a reason that lies in the question, not in the thinking.

## Sources for the choice
- [Concise](https://huggingface.co/detectivevoke/Muse-Glimmer-1.5-30B-Concise): our model, 706 own pairs, 24 steps, half the words at equal scores (maker's numbers).
- [Post-training for finding flaws, 2602.14012](https://arxiv.org/html/2602.14012): twins matter, answers picked by checking beat answers written with the solution at hand by far (pair score 3 times as high), preference training on top 15 to 17 (4B model, 15,594 examples: far more than we have).
- [Semantic trap, 2601.22655](https://arxiv.org/abs/2601.22655): training on flaws raises false alarms on repaired code, so both halves are needed.
- [LCPO, 2508.10164](https://arxiv.org/abs/2508.10164): short against long answers, about 400 pairs.
- [Little data leaves preference training little room, 2603.20100](https://arxiv.org/abs/2603.20100): the honest warning for step 6.
- Muse with own agent runs, rank 16: 393 to 411 of 488 tasks (Pi-Agent-LoRA, maker's numbers).
