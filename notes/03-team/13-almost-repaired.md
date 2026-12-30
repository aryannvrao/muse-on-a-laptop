# Trial "almost repaired": notes (25 December 2026, 18:35)
Marks: [M] measured, [W] worked out, [S] source, [G] guess. Nothing has run on Colab yet. Change `src/` or `build.py`, then `python build.py`, then `python test_local.py > test_local.txt`.

## Order
1. Copy `muse-finetune/security-coding/questions.jsonl` (7.6 MB) into the Drive folder "Muse training". Without it 18 stops at once.
2. `18-prepare.ipynb`: processors, High-RAM on. If the report says NOT COMPLETE, run it once more.
3. `19-trial.ipynb` with `QUICK_TEST = True` (as delivered). Read: do all steps run, share cut off at "medium" with 4,096 words, the three checks of the add-on.
4. `QUICK_TEST = False`. After a break: Run all again, it goes on; minutes of all sessions are added up.

| Step | Minutes | Units at 7.5 per hour (estimate) |
|---|---|---|
| 18 | 50 to 90 with 8 processors [G]; with 2 probably two sessions | under 1 [G] |
| 19 quick test | 35 to 45, stops at 60 [W] | 5 to 6 |
| 19: install, load, safety, speed | about 12 | 1.5 |
| exam before | 12 to 20 (up to 26 if only gains above 12 points could be found) | 1.5 to 2.5 |
| tries | about 54, at most 60 | 7 |
| **stop mark 1 here: about 90 to 95 minutes in all** | | **about 12** |
| training B, A | 5 + 2 x 16 | 4.6 |
| load, check, exam A and B together | 7 + 25 to 40 | 4 to 6 |
| **19 whole** | **150 to 180, hard stop at 180** | **19 to 22.5** |

These minutes assume 2,000 words per second [G, only 742 with 32 at once is measured] and 2,500 words per answer [G]. The notebook measures both and cuts exam and tries to fit.

## What the exam can find [W, simulated in test_local.py, 118 tasks]
| repairs / writes per task | gain at repairing found in 4 of 5 cases | loss above 5 points at writing excluded when nothing was lost | both, at a true gain of 10 points |
|---|---|---|---|
| 2 / 2 | 10.1 points | 45% | 34% |
| 3 / 3 | 8.4 | 61% | 60% |
| 4 / 4 | 7.5 | 68% | 66% |
| 5 / 6 | 6.7 | 85% | 88% |

The 5-point mark at writing is the harder one. **The word DEAD is easily wrong.** By the brief, B is dead as soon as its point estimate is not above before or the almost share is not lower, without any interval. 60 simulated trials each, 118 tasks, nothing lost at writing:

| repairs / writes | true gain 0: dead / passed | true gain 5: dead / passed | true gain 10: dead / passed |
|---|---|---|---|
| 3 / 3 | 78% / 0% | 40% / 23% | 10% / 42% |
| 4 / 4 | 72% / 0% | 30% / 18% | 10% / 60% |
| 5 / 6 | 73% / 0% | 20% / 38% | 3% / 80% |

(rest: not decided; assumed: 40% of the unrepaired answers are "almost"). I kept the rule as written. Read DEAD as "no large gain", not as "the idea does not work"; the coordinator should decide whether the almost share needs an interval too.

The spread of Muse's chances is assumed; the notebook prints the real detectable gain after the exam before.

## Decisions
- **Hidden tests:** at most 30 per task, 200,000 letters together. Only tests that the accepted program solves in 1 second (Muse's get 4). First those that catch the known wrong programs (each up to 4 times), then the largest that fits, then by lot. 18 prints how many unseen wrong programs such a choice catches. Slow brute force can pass as "right".
- **Wrong programs:** pass the printed examples, fail a test of at most 60 words, at most 4,000 letters, not the same wrong outputs and not nearly the same text as another one.
- **Slow** is a class of its own: not fixed, not in pairs. Cut-off, refused, no program: apart. Because leaving those out could flatter a version that thinks longer, I added one mark: B must also be better if they count as not repaired.
- **Cause first:** the repair question asks for the cause in one or two sentences, then the program. A missing cause is counted, not punished. Printed for before, A, B: length, finished share, cause share.
- **Pairs:** same program, at most 4 per task and 2 per program; the average lengths may differ by at most 5%. Only finished answers. **Loosened by me after simulating the yield** (first draft: each answer once, lengths at most 1.6 times apart): a fixed answer may stand in two pairs, lengths up to 2.5 times apart. That raises the number of pairs by about 35 to 70% [W] and so makes stop mark 1 easier to reach; 120 pairs hold fewer than 120 different fixed answers. To undo it: `WIDEST` and `used[...] < 2` in `src/trial.py`.
- **B = normal training on the fixed answer + 0.5 x pair loss in the same step** (the anchor you asked for). `pull()` of stage 2 fits and is taken over. Not taken: the weighting of single words (`blame`): a third more reading and one more unknown. **A** = the same fixed answers again until the trained words are equal. Both: r=16, rate 1e-4, packs of 4 pairs, about 35 to 45 steps.
- **Thinking "medium", 4,096 words** everywhere, temperature 1.0 (the maker advises against 0). Daily use is the highest level; that would leave too few tries.
- **Muse's own word numbers** go into training, no second translation from text.
- **Engine as a local server**, not `LLM.generate`: answers are saved one by one and the number at once can change while it runs. Usage reports of vLLM, unsloth and Hugging Face are switched off.
- **Add-on in vLLM 0.36.0:** by the source it should work: the class has `SupportsLoRA`; `self_attn.gate_proj` is renamed to `output_gate_proj`, and the add-on loader uses only the renames. A layer that finds no place is skipped silently, so three checks decide: same loss as in training for Muse alone, same change for A and B, and the gate alone must have an effect. Otherwise the way round: join in a separate process and load, about 10 minutes more per version. Ordinary rounding would lose about half of such small steps [M, numbers drawn by lot], so it rounds by lot.
- **User nobody:** `unshare -rn` is not used on Colab, because there the program would stay administrator and could read Drive.

## Not tested
Everything with torch, vLLM, Drive, Linux limits and the real data: loading, the prompt format in the engine, whether Muse goes on after its thinking, memory in training, add-on loading, joining, all times. Tested here: 41 of 41 checks with my own small programs, a pretend engine and pretend training (`test_local.txt`), among them no pairs, all fixed, three breaks in the middle, engine refuses the add-on. One earlier check ("12 tasks: not decided") failed after the exam was enlarged; I replaced it by 40 simulated small exams, of which 24 said DEAD, 13 not decided, 3 passed at a true gain of 10 points. This led to the table above.

## Weakest point
**Little training against a coarse exam.** 120 to 160 pairs are about 40 steps; I expect a few points at most [G], and the exam sees 8 to 10. The likeliest end is "not decided". Second: stop mark 1 is a close call. With 600 programs and 10% almost, simulation gives 114 to 122 pairs; with 15%, 150 to 161 [W]. Third: a gain at "medium" need not hold at the highest level.

## Sources
vLLM 0.36.0: [Muse model](https://raw.githubusercontent.com/vllm-project/vllm/v0.36.0/vllm/model_executor/models/muse_glimmer.py), [add-on loader](https://raw.githubusercontent.com/vllm-project/vllm/v0.36.0/vllm/lora/worker_manager.py), [names](https://raw.githubusercontent.com/vllm-project/vllm/v0.36.0/vllm/model_executor/models/utils.py), [requests](https://raw.githubusercontent.com/vllm-project/vllm/v0.36.0/vllm/entrypoints/openai/completion/protocol.py); [LoRA](https://docs.vllm.ai/en/latest/features/lora.html), [flags](https://docs.vllm.ai/en/latest/cli/serve/), [numbers](https://docs.vllm.ai/en/latest/usage/metrics/), [maker's settings](https://recipes.vllm.ai/meta-models/Muse-Glimmer-30B); [thinking levels in the template](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B/raw/main/chat_template.jinja) (low 8, medium 32, high 256, xhigh 512; cannot be switched off). Read through a summarising tool, not line by line. ORPO, arXiv 2403.07691: from memory.

## Decided by the coordinator before any data (25 December, 18:40)
- **DEAD** now means: a gain of 5 points at repairing is excluded (upper end of the 90% interval below +5), or the almost share has certainly risen. A lower almost share is a mark for PASSED instead. 100 simulated trials each, 118 tasks: true gain 5 -> dead 10% (3/3 per task) and 7% (5/6), before 40% and 20%; true gain 0 -> dead 41% and 53%, passed 5% and 5%; true gain 10 -> passed 47% and 77%, dead 0%.
- **Pairs:** the looser rule stays (the brief never asked for 1.6). New in stop mark 1: at least 90 different fixed answers.
- `questions.jsonl` travels inside notebook 18; nobody has to copy it. The table under "The word DEAD is easily wrong" describes the old rule.
- The size of the trial (exam rounds, minutes) is decided after the quick test has measured the real speed.
