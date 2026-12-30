# From 31 towards 66

Score per test for Muse Glimmer 1.5 (xhigh) and its weight in the Artificial Analysis index v5.1, read on 23 Dec 2026.
"Open points" is what a perfect score would add to the index.

| Test | Weight | Muse | Open points | What it needs |
|---|---|---|---|---|
| Terminal-Bench-Science | 15% | 18.1% | 12.3 | long tool use in a terminal |
| FrontierCode-AA 2.0 | 15% | 26.2% | 11.1 | larger coding tasks |
| FrontierPhysics | 10% | 1.5% | 9.9 | out of reach (best model: 35%) |
| AA-Omniscience, accuracy | 10% | 20.9% | 7.9 | knowledge a 30B model has no room for |
| HLE-Diamond | 10% | 24.7% | 7.5 | expert knowledge and long reasoning |
| AA-Briefcase | 15% | about 53% (worked out from the total) | about 7 | office work with files |
| Terminal-Bench 4.1 | 10% | 34.8% | 6.5 | tool use in a terminal |
| GDP.pdf | 5% | 44.4% | 2.8 | reading documents |
| AutomationBench-AA | 5% | 54.7% | 2.3 | tool use |
| AA-Omniscience, not making things up | 5% | 66.1% | 1.7 | saying "I don't know" |

## Order of work (largest expected gain first)
1. ~~Better-trained weights (Coder393-EfficientThink)~~: dropped. It is not known to be uncensored, and measured on 2026-12-24 it is not better: 27 of 40 tasks at medium and 22 at low, our Muse 28 and 27. Any swap must be uncensored, or be made so later with Heretic.
2. **Software around the model**: a tool loop with a completion check, a loop breaker (nudge after 5 identical calls, block after 8), an early first version
   of the output, a dependency check, and long outputs cut to their end. Reported: 23.8% -> 38.1% on held-out Terminal-Bench 2.0 tasks for a 35B model without training
   (arXiv 2606.09498). Mingbird (arXiv 2610.02001, Apache-2.0) is a ready-made example for small models.
   The index is run in the testers' own setup, so this helps in daily use but may not show in the official number.
3. **Train on tool use**: reported 3.4% -> 27.4% for a 32B model, but with about 490,000 examples (arXiv 2602.21193). Failed attempts were worth keeping there.
   Our budget is 30 free GPU hours a week, so a few thousand short examples at most: expect far less.
   Found on 2026-12-23: Hindsight Hint Distillation (arXiv 2605.11556) gained about 8 points from a model's own successes after hints, against about 2 without; SERA (arXiv 2601.20789)
   got a 32B model to 33% with 400 runs and 47% with 16,000, on 32,000-token texts and full training. The free GPUs manage about 4,000 tokens, so short coding and security answers come first.
   If long runs are cut for training, keep the early steps (43.0% against 37.5% for a random part) and always keep the thinking (41% against 23% without).
4. **Several attempts**: voting helps maths (+4 to +15 points for 8B to 32B models, with 512 attempts, arXiv 2508.15260) and hardly code (+1 to +3, arXiv 2602.02143). For code, run the tests instead.
5. **Trained loop add-on**. ~~Helper trained on Muse's own answers~~: dropped on 2026-12-24. UBTree had exactly that with 882 million words and gave only about 3% more words per round than Meta's helper with the tree of guesses.

## Speed ideas checked on 2026-12-23
- **Basalt** (github.com/jesdga95/basalt, MIT): supports Muse Glimmer 1.5, but only on NVIDIA Blackwell cards (RTX 50). Worth copying: its STQ weight packs. Measured by its authors against the original:
  3.59 bits 11.93 GiB KLD 0.035, 3.09 bits 10.47 GiB KLD 0.064, NVFP4 14.59 GiB KLD 0.049. Our file is 15.2 GB, so the 3.59-bit size would be at most about 1.2 times and the 3.09-bit size about 1.35 times as fast,
  and 96k context would fit. Needed: a quantizer run on the uncensored original (none published for it) and an own unpacking routine for the Arc chip. Large job, after training.
- **Loading parts from the SSD** (Magnitude, llama.cpp): only for mixture-of-experts models, which use a few parts per word. Muse uses all of its weights for every word.
- **Requesting weights ahead** (Alex Ziskind's engine, 184 to 241 tokens/s on his card): already in our routine.
- **Stopping the helper's guesses early** (`--spec-draft-p-min`): no gain. 0: 11.3, 0.2: 11.2, 0.35: 11.1, 0.5: 9.8, 0.65: 9.2 tokens/s. Four guesses instead of seven: 10.1.
- **Better guesses**: only 17-45% of the guesses are kept. A helper trained on this Muse's own answers (step 5) attacks exactly this and can use the answers from the Kaggle run.
- **Where the laptop's limit is** (measured): the graphics chip can read 93-97 GB/s at most; our weight routine reaches 83 with one word and 80 with eight, so checking eight costs almost nothing extra.
  Graphics chip and processor together: 114 GB/s at most, so splitting the work could give 17% before its own costs. Not worth building. What is left: fewer bytes per word (smaller weights) and better guesses (helper training).

## Looping and layer surgery, measured on this Muse on 2026-12-23
Puzzles with one-word answers and thinking switched off, so this shows a direction, not a final verdict. "Score" is the average chance given to the right answer.
- **Best loop found**: layers 3-8, 18 and 20 a second time with their own memory. 300 unseen questions: 85 instead of 62 right. Maths .391 -> .513, dates .366 -> .437, code .284 -> .279 (no gain).
  At strength 0.7: +0.048 +- 0.021 on 40 questions. Ordinary text becomes 21% more surprising at full strength, so it belongs behind a switch for hard maths and logic.
- **Second pass on the first pass's memory** (cheaper): no gain (0.000 +- 0.027). Looping all of layers 16-35 or 28-45 lightly: worse.
- **Which layers matter** (each left out once): 0 most (-0.21), then 18, 21 (-0.10), 31, 32 (-0.09), 20, 39 (-0.08). Hardly missed: 2, 11, 22, 25, 35.
- **Leaving out 2, 11, 25 and 35 together**: puzzles unchanged (+0.001 +- 0.024), about 8% less work, but ordinary text 31% more surprising and the same next word only 86% of the time. Not worth it.
- **Copies of strong layers in the place of weak ones**: worse (-0.02 to -0.04).
- NVIDIA's Dory2.0 4B gains from looping because it was *trained* to loop. Training that into a 30B model takes billions of words; the free GPUs manage a few million a week.

## Training sets in preparation
- `security-coding/`: 1,259 coding and defensive security questions; Muse wrote the answers on Kaggle, tests and answer keys picked 455 good ones (185 quiz, 168 code, 102 review).
- `self-play/`: Muse plants flaws in its own small modules and learns to find and repair them; tests decide.
  Since 2026-12-24: a flaw that two reviewers find at once is hidden better (up to twice), sound modules are rewritten to look risky, and reviewers think at high and highest level. The first quick test gave only 1 case from 32 tasks; now a failed module gets one repair.
- Second training stage since 2026-12-24 (`security-coding/pairs.py`): two answers to one question, the shorter right one is preferred. Answers that needed a hint are left out. Reasons and further ideas: `reports/Smarter and faster training ideas.md`.
- `own-fixes/`: turns conversations of the app that ended well into examples (first mistake -> the step that worked). Runs only on this laptop, only when started.
- `psychology/`: Muse writes questions from 192 Wikipedia articles (CC BY-SA), checks them with the text open, then trains on what it did not know without it.
  OpenStax Psychology is not used: its pages forbid training language models with it. MMLU stays a test only.
- Knowledge about office work is not trained (decided on 2026-12-23); the thrifty browser covers it.

## Added on 2026-12-24
- **Learning from the error message** (`error-messages/`): Muse sees what the test printed for its own failed program. First a test without training: does it then solve clearly more? Only if yes, a third training stage. The notebook is built and its logic checked here, it has not run on Kaggle yet.
- **Skill vectors**: train only a small added vector per layer (well under 1 MB). Tried in papers for maths, not for code.
- **Predict the gain first**: the gap before training tells how much training can bring, so weak ideas cost minutes and not GPU hours.
- **3-bit Muse** on the own engine: about 3% less time per round than 4-bit. No reason to switch.

## Training from books (2026-12-24)
`books/book.py` (run on the laptop when no other engine is running) cuts a book into passages; Muse words its own programming exercises, exam questions and module ideas for the bug-hunting practice from them. The book stays on the laptop; only these tasks go to Kaggle, and anything that shares ten words in a row with the book is dropped.
Kaggle then solves every task with the book closed: tests decide on code and repaired modules, the key decides on exam questions. Tasks Muse sometimes gets right teach the most; a tenth is kept aside as the exam before and after.
Tested with a pretend engine only. Still open: feeding `upload/questions.jsonl` and `upload/flaws.jsonl` to the two Kaggle notebooks (answers: one dataset; self-play: extend `TASKS`), and a first real book.

Until then: freely licensed texts, noncommercial and private: The Debugging Book and The Fuzzing Book (CC BY-NC-SA 4.0, code MIT), OWASP cheat sheets (CC BY-SA 4.0), Open Data Structures (CC BY 2.5 CA), example code of Fluent Python (MIT).

**Error messages (Kaggle run 22, finished, 57 tasks that failed before, 2 tries each, log 387322720):** solved 18% without help, 34% with the error message (+16 +- 5), 37% with message and failed code (+18 +- 6).

**Self-play (run 20, 6 hours):** 52 cases, 117 of 187 answers right, 12 examples for the first stage; all cases serve the second stage. Weakest: sound modules called flawed (38 of 80 right), no limit on attempts 0 of 4, command injection 3 of 8, weak random values 3 of 8. Strong: SQL injection, deserialization, signatures, redirects, resource limits (all right).

**Reading earlier runs on Kaggle:** only as private datasets, `muse-answers-run-14` and `muse-self-play-run-20`. A notebook attached to itself silently turns into its newest finished run in saved runs, even if the editor shows version 20. More datasets: run `kagglehub.dataset_upload("ACCOUNT/NAME", folder)` in the live editor (it creates them as private).

## Word-level blame and proof before alarm (2026-12-24, afternoon)

**Second training stage, new version** (`security-coding/pairs.py`, `build_notebook.py`):
- A wrong answer is still pushed down and a right one up, but not all words equally. Muse reads the answer a second time with the note about what went wrong (test message, right choice, or "the module is fine"). Words the note makes unlikely get up to 4 times more blame. Source: [RLSD](https://arxiv.org/abs/2604.03128), which found that learning *only* from the note-reading model leaks the note and gets worse after early gains; using it only for the size of each step avoids that. This replaces the plan to build [SDPO](https://arxiv.org/abs/2601.20802) as a third stage.
- Pairs on sound and on flawed code stay within a factor of 1.5, so Muse cannot win by always saying "fine". [TrapEval](https://arxiv.org/abs/2601.22655) reports that training on security code without this care gives good scores and many false alarms on repaired code.
- Up to two pairs per question; the check questions are never trained on; a save every 80 pairs.
- Not proven yet: whether this beats the plain version for Muse. The papers used other models and far more data. The log shows "good answer preferred" before and after, separately for sound and flawed code, and the most blamed words.

**Proof before alarm** (`proof/`, ready, not run yet): Muse must back up each reported flaw with a small regression test that the module really fails; otherwise the report is dropped. [OpenAnt](https://arxiv.org/html/2606.19149) kept 144 of 376 reports that way. Needs at most 2 GPU hours. As a comparison the same reports get a second look that can only drop a report, never add one (the protection check of [VulRef](https://arxiv.org/abs/2612.23103), which told 96 instead of 88 of 435 pairs apart; C code and a much larger model, so unproven for Muse). If at least half of the false alarms go and at least 80% of the real flaws stay, it goes into the app's review.

**Too few pairs (found 2026-12-24 with a count on the real answers, log 387377619):** the second stage would have had 3 pairs and needs at least 100. Run 14 stopped asking once a question was solved, so only 56 of 1,137 questions have a right and a wrong answer, and 78 of 80 answers about sound modules had their thinking stopped by the limit, which the old rule threw out. Changes:
- `pairs.py`: right answers stopped by the limit count against a wrong answer; the engine's sentence "That is enough..." stays in the text, but neither it nor the end-of-thinking sign after it is trained on (both stages).
- `build_more_tries.py` -> `muse_more_tries.ipynb` (at most 3.5 GPU hours, not run yet): asks up to 5 times per practice module and 3 times per question at the same thinking level and stops as soon as a question has its pairs. Its `more.jsonl` must become the private dataset `muse-more-tries`.

**Order after the weekly hours are back:** more tries (quick test, then 3.5 hours), quick test of the training notebook (about 30 minutes), full training run, exam before/after, proof before alarm, then more self-play with more sound modules.

## Reading on 2026-12-24, late afternoon: what changes the plan
- **Learning only from one's own error notes does not carry over to new problems** ([2610.18613](https://arxiv.org/abs/2610.18613)): on unseen coding tasks SDPO went from 32.3 to 29.8 (Qwen3-8B) while reward learning went from 30.6 to 34.3. That speaks for our second stage, where tests decide the direction and the notes only the size of each step. Two controls follow: the exam must hold only unseen tasks (it does), and one run with the notes of *other* questions must do worse, or the notes teach nothing.
- **Fixes of similar flaws as examples in the review prompt** (VulRef): 96 instead of 55 of 435 pairs told apart, but three random fixes already gave most of it in their small comparison (26 against 32 of 200). Worth a test in the app only after the second look has been measured.
- **A threshold on the certainty of the verdict** ([R2Vul](https://arxiv.org/abs/2504.04699)): 43 to 31 false alarms, but recall 84% to 78%. Not better than proof, so not planned.

## Wrong labels, few pairs, better answers (2026-12-24, evening)

**Practice modules called "sound" are often not sound.** The label only means that the module passes the tests Muse wrote itself. In 11 of 22 at least half of the finished reviews report a flaw. Regression tests on Kaggle (log 387434449) confirm 4 of these 11, all reported by Muse before:

| Module | What the test showed | Already in the original? |
|---|---|---|
| 62, login lock | after the first lock runs out, 50 more wrong passwords and no second lock | no, added by the "make it look risky" rewrite |
| 19, settings log | `db_pwd` and `ssh_private_key` stay readable | yes |
| 23, XML feed | the ban on entities misses files in UTF-16 | yes |
| 47, link shortener | an empty list of allowed hosts falls back to the default list | yes |

Read, not tested: 2 compares a signature with `==` first (weak timing leak); 9 and 37 only matter if strangers can write in the folder; 26, 31, 45 and 55 need an attacker who already runs Python code in the program. These four and probably 9 and 37 are real false alarms.
This is a known problem: a [survey](https://arxiv.org/abs/2507.21817v4) found 20% to 71% wrong labels in older flaw collections, and [Sol-Ver](https://arxiv.org/abs/2502.14948v4) reports that a model writes worse tests than code, so its own tests are a weak judge.
- **Done:** all 11 are left out of both training stages and of further asking (`doubtful` in `pairs.py`); cost: 1 training example and 3 pairs, so 31 pairs are left. The proof run lists them separately and names the modules where a test shows a flaw.
- **Done:** the proof prompt says what an attacker controls (text, numbers, bytes, files; no Python objects of their own). A test that builds its own `str` or `int` class counts as "special object", not as proof.
- The old number "sound modules are called flawed in 42 of 80" is therefore too high.
- **Next practice round:** a rewritten module must first survive the proof step before it counts as sound; flaws found that way become new practice cases, better than planted ones because nobody made them on purpose.

**Asking again gives few pairs.** 143 more answers (1 GPU hour) brought 28 to 34 pairs. Two answers about the same module agree in 84% of the comparisons. The next run therefore starts with coding and quiz questions and skips modules that got the same verdict five times (`build_more_tries.py`). Better sources: coding and quiz questions, the error-message route (18% to 37% solved), answers written with a hint.

**What the papers say about better training answers:**
- *A close teacher beats a strong one* ([2611.38593](https://arxiv.org/abs/2611.38593)): a 9B model went from 7.1 to 13.6 with an improved copy of itself; teachers of 27B and 125B pushed it down to 3 to 4. So Muse's own successful answers are the right material, not those of a bigger model.
- *Hints that disappear* ([2510.01375](https://arxiv.org/abs/2510.01375), 4-bit model, LoRA, one card, 1,200 runs): short general hints written from the model's mistakes; training on answers made with the hints, but without showing them. On unseen tasks 14B: 79.9 before, 85.5 plain training, 91.0 this way. At most 3 hints at a time; more did harm.
- **Test for Muse:** Muse writes a sheet of at most 4 short hints from its mistakes on one half of the practice modules; the other half is solved with and without it. If it helps: into the app's review prompt at once, and training answers are made with it. Built and tested with a pretend engine (`hint-sheet/muse_hint_sheet.ipynb`, 41 modules, 2 tries, about 80 minutes); a fixed sentence about what an attacker controls runs as a third version. It counts as help only if the 90% range of the gain stays above zero and flawed modules are not judged worse by more than 5 points.

**Order from Saturday 26 December (30 hours):** quick test of the training (0.5 h), proof before alarm (2 h; also cleans the labels), hint sheet (2 h), answers for pairs from coding and quiz questions (4 h), full training of both stages (up to 11 h), exam before and after. The rest is reserve.

**Training with the loop (`loop-training/`, about 3.5 hours, after the full training):** the same add-on training twice, same start, examples, order and steps, once with layers 3-8, 18 and 20 running a second time (share 0.7), once without. Then 40 unseen examples with the loop off and on. Only if "trained with loop" beats "trained without" by more than two standard errors does it go to the exam. The loop was checked on a tiny Muse on 24 December: it equals the sum by hand, an add-on learns through it, the layer names stay the same, and my engine can already run it (`MUSE_DEEP="3-8,18,20@0.7+"`).
*What to expect:* Dory learned its loop from trillions of words, and the one fair comparison with the same data needed about 50 billion ([2511.07384](https://arxiv.org/html/2511.07384)). A small add-on on a frozen model learned narrow tasks through a loop ([2608.11233](https://arxiv.org/html/2608.11233)), with no gain shown on general tests. Kaggle manages 5 to 10 million words a week. So: at best a gain on one kind of task.

**If a card is rented:** an RTX PRO 6000 writes about 1,050 to 1,170 word pieces a second with 27B to 31B models ([Spheron](https://www.spheron.network/tools/llm-benchmarks/gpus/rtx-pro-6000/)), Kaggle's two T4 made about 79 here. Its biggest use would be producing and checking practice answers, roughly 13 times faster; training itself comes second.

## Renting a stronger graphics card (option, the user decides)
[Cloud Run jobs](https://docs.cloud.google.com/run/docs/configuring/jobs/gpu) offer an RTX PRO 6000 with 96 GB, up to 12 hours per run. Whether these credits cover graphics cards is not stated on the pages read. A budget alert does [not stop spending](https://docs.cloud.google.com/billing/docs/how-to/budgets). Gemini's answers are not used for training Muse: its [terms](https://aistudio.google.com/docs/terms) forbid developing competing models.
