# Very cheap training for a good 30B thinking model (26 Dec 2026)

**Result:** I found no tiny method shown to make a 27B-32B thinking model BROADLY better. The best relevant result is learning during a long coding task: +4.9 points on a 27B model, but it is thrown away after each task.

Marks: **[T]** = result sections read in the paper's own text. **[P]** = read through a summarising page reader; recheck a number before building on it. **[S]** = search result only. **[C]** = my calculation.

## 1. Learning at the time of use

### Takeaway
Repeated small updates during a long task helped. Training once before the start did not.

### Cited Findings
- aTTT, 3 Jul 2026 [T]: a rank-8 LoRA is trained on the agent's own recent text, 2 gradient steps every 5 agent steps, and reset after each task. Repeated 3-token pieces count less. SWE-bench Lite, 150 tasks, 3 seeds: Qwen3.5-27B 57.8±0.6 → **62.7±1.0**, Qwen3.5-9B 35.6±0.4 → 38.4±0.6. — [2607.03441](https://arxiv.org/pdf/2607.03441)
- Controls in the same paper, Qwen3.5-9B, ALFWorld, 140 household text games: no training 50.7, training once before the start 52.4±1.4 (about noise), best aTTT 55.7. The same summary put in the prompt gave 49.3, trained in 54.3.
- The 27B model gained little on these shorter games. The authors say it preserves competence and teaches nothing new.
- Time: 1.9× (28.3 instead of 14.6 minutes for 140 games), with separate training cards.
- Networks that write a LoRA from a text (Doc-to-LoRA, ICML 2026) [S]: only small base models seen (Gemma-2-2B, Qwen3-4B, Mistral-7B). — [Sakana](https://sakana.ai/doc-to-lora/), [2602.15902](https://arxiv.org/abs/2602.15902)

### Gaps
- No independent repeat seen. Time per SWE-bench task and thinking mode not found.

## 2. No backward pass

### Takeaway
Works in 4-bit; saves memory, not answers. Broad gains are about zero; "random weight change" gains are mostly voting.

### Cited Findings
- ESSA, v3 of 22 Dec 2025 [P]: evolution strategies on only the singular values of a LoRA. Qwen2.5-32B, PRM800K: 0.847 in BF16, 0.844 in INT8, **0.838 in INT4**. Math average 44.0 against 42.5 for GRPO. About 200 against 400 minutes on 16 GPUs. Needs a trained LoRA as its start. — [2507.04453](https://arxiv.org/html/2507.04453v3)
- ES against GRPO, 28 Aug 2026 [T], full weights. Qwen2.5-7B-Instruct trained on GSM8K, average of six tests: first-try score 60.1 → **59.6** (GRPO 61.0); solved within 32 tries 83.0 → 83.1 (GRPO 81.5). DeepSeek-R1-Distill-1.5B trained on math, four other tests: 42.9 → 44.0 (GRPO 45.6). — [2608.27351](https://arxiv.org/pdf/2608.27351)
- Same paper: 16 random directions came within 0.003 of 64 on a 3B model (update 300).
- Opposite finding, 28 Jan 2026 [P]: Qwen2.5-1.5B, 200 Countdown examples: about 10% loss on HellaSwag under ES, none under GRPO. — [2601.20861](https://arxiv.org/html/2601.20861)
- Neural Thickets, 12 Mar 2026 [P]: 5,000 random weight changes, best 50 vote. Qwen2.5-3B, GSM8K: 79.8 → 87.1. Partly format repair, say the authors. — [2603.12228](https://arxiv.org/html/2603.12228v1)
- **Largely explained away**, 29 Oct 2026 [T]: random bias on the output words, frozen model, then selection and voting, was statistically equal in 22 of 28 cases. OLMo-3-7B, MATH-500: base 63.3, plain majority vote 77.7, weight changes 80.7, word bias 81.3. Tested only up to 7B. — [2610.40649](https://arxiv.org/pdf/2610.40649)
- CoRP, version of 6 Nov 2026 [P]: folds 500 random changes into one model. Average of 25 model-task pairs (0.5B-8B): 41.9 → 50.0, GRPO 48.8. Tuned per task, other abilities untested. Cost: 146,000 answers. — [2605.31494](https://arxiv.org/html/2605.31494)

### Inferences [C]
Assumes 2,000 tokens per answer and the 742 tokens/s given for our A100 in deep-3.md:
- ES with 16 directions × 64 tasks: about 46 minutes per update, so about 33 updates in 25 hours. The paper compared at update 300.
- CoRP: about 109 hours for one task type.
- ESSA's 32B run: about 53 card hours.

## 3. Training only tiny parts

### Takeaway
One vector per layer nearly equals full reward training, but shown only on math and up to 8B.

### Cited Findings
- v4, 2 Feb 2026 [P], average of six math tests: Qwen2.5-Math-7B 24.8 → **42.9** (full training 43.8); Llama-3.1-8B 21.5 → 25.8 (full 26.4). Merely starting the Qwen answer with "To" gave 10-11 points. — [2509.06608](https://arxiv.org/html/2509.06608)
- llama.cpp can change LoRA strength while running and per request, and accepts a word bias per request. For added vectors I saw only start options. — [README](https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md) [P]

### Inferences [C]
- Still expensive: that paper's 128 × 16 answers per step would take us about 92 minutes, so 16 steps in 25 hours.

### Gaps
- Nothing found above 8B, on thinking models, outside math, or after 4-bit rounding. ESSA's INT4 result is training in 4-bit, not rounding afterwards.

## 4. One to a few hundred examples

### Takeaway
Real on math base models, but much is unlocking. On a distilled thinking model it nearly disappears.

### Cited Findings (v3, 24 Oct 2025 [P], [2504.20571](https://arxiv.org/html/2504.20571v3))
- Qwen2.5-Math-7B, average of six math tests: 22.4 → 40.2 with one example, 42.8 with 1,209. Rewarding only the **format** already gave 34.3.
- Qwen2.5-Math-1.5B, MATH500: 36.0 → 74.8. With a wrong, unguessable label still 64.4.
- DeepSeek-R1-Distill-1.5B: 44.9 → **46.3** with one example, 48.6 with 1,209.
- Other task type, ARC-Challenge, 1.5B: 30.2 → 32.2 to 33.4.

### Gaps
- No 2026 repeat found in two searches. Small curated answer sets were not checked anew.

## 5. Mixing published add-ons

### Takeaway
Nearly no general gain.

### Cited Findings
- 8 Jul 2026 [P]: 958 public LoRAs for Llama-3.1-8B-Instruct, 62 tasks. Base 0.467; average of 30 LoRAs 0.496; one LoRA trained on 100 own examples **0.657**; best mix including it 0.675. Re-initialised LoRAs gave 0.672, so the authors see regularisation, not transfer. — [2602.12323](https://arxiv.org/html/2602.12323)
- Nov 2026 [S]: merging four adapters one after another cut HumanEval from 0.628 to 0.445. — [2611.10684](https://arxiv.org/pdf/2611.10684)

## 6. Did the thinking get shorter or worse?

- aTTT without its filter drifted further from the base model on failed tasks; noticed by comparing both models' outputs. [T]
- GRPO raised first-try scores but lowered "solved within 32 tries"; noticed only by drawing 32 answers per question. [T]
- No thinking-length figures found for vectors, ES or CoRP. **Not reported is not the same as harmless.**

## The one most interesting thing

**aTTT:** a 27B model solved 4.9 points more real repair tasks by training briefly on its own running notes, without outside data.

**Why it could fail for us**
- No general gain; everything is erased after the task.
- It needs a backward pass during use; our llama.cpp setup only loads add-ons, so not on the laptop as it stands.
- One preprint, two Qwen models, little gain on short tasks.
- Muse's long runs may fail for reasons other than going in circles.

**Smallest test (my proposal)**
1. No training, free cards: 20 public long repair tasks, 3 runs each. Stop if failed runs do not repeat text and commands clearly more than passed runs.
2. Otherwise take about 10 stuck runs and continue each from just before the loop in four ways: unchanged, fresh start with a summary, aTTT update, update on unrelated text. Cap: 3 A100 hours.
3. Go on only if aTTT beats the fresh start, which needs no training. This shows escape from loops; a higher solve rate needs hundreds of runs.
