# Notes: new ideas for smarter Muse (started 2026-12-23 21:05, stop by 21:50)

## Read so far (A = authors' claim, not checked by me)
- 2611.41108 Evolving Loop Programs: LLM-driven search of loop programs on frozen models; text only Qwen3-4B, small gain. A
- 2611.31094 LoopRes: TRAINED loops, middle half looped 2 blocks x3. Qwen3-8B 42.9 -> 51.5 (5 hard tests), Qwen3-30B-A3B 55.1 -> 60.6, at 2x compute. 3.1B training tokens (far beyond Kaggle). A
- 2606.06574 PoLar: per-question layer program. 34% of WRONG answers of frozen model become right under some program found by search; small router 2.1M params; pass@5 Qwen3-8B +10..+23 points, pass@1 out of domain ASDiv 67.1->72.8, MAWPS 52.1->66.9. A. Segment repeat at most once, <=4 layers.
  => layer programs give DIVERSITY, more than they give average gain.
- 2611.06956 Octopus: branches share KV memory. Qwen3.6-27B untrained 64.9% vs 36.8 (one 32K thread) / 56.1 (one long thread) on BrowseComp-Plus; 4B untrained: no gain (26.3 vs 26.0). Removing reads = within noise.
- 2507.02778 Self-Correction Bench: 64.5% blind spot for own errors vs same error by user (14 non-reasoning models); "Wait" cuts 89.3%; authors: RL-trained reasoning models do not have it.
- 2602.10273 Power-SMC: 1.4-3.3x latency instead of 16-28x, MATH500, base models only.
- 2509.24372 ES at Scale: population 30 enough; 2601.20861 says ES forgets; ESSA 2507.04453: ES on tiny part of weights, works with INT4.

## 21:12 - own re-analysis of muse-engine/results/loop.jsonl (measured on this Muse, no new runs)
- 300 unseen questions: normal 62 right. Loop 3-8+18+20: 85 right = fixes 40, breaks 17. Best-of-7 programs with a perfect chooser: 124 right. Averaging their probabilities: 71 (no use).
- 120 questions: normal 30, best single 37, best-of-25 with perfect chooser 56.
  => different wirings are right on DIFFERENT questions; averaging throws that away, choosing would keep it. Same thing PoLar reports.
- All loop tests here: one-word answers WITHOUT thinking. Gain with thinking on = unknown.

## Unsure words
- MTI 2510.13940 (ACL 2026): guidance with a 2-token negative prompt ("OUTPUT ERROR") only on high-entropy tokens (15-33% of tokens), reuses KV. AIME24, 8-run mean: Qwen3-8B 73.75->78.34, 14B 78.33->81.67, 32B 79.58->84.58; +12-16% time. HF page of v3: only +1.35 avg over 8 benchmarks for Qwen3-8B-Base. A. No replication found.
- CCD 2602.18232: contrast with own copy whose sure tokens are blanked, only at unsure tokens. Qwen3-4/8/14B +1.7..+5.0 on AIME24/25, BRUMO, HMMT; 30B-A3B AIME25 82.1->85.0. Needs 2nd KV. Only maths.
- Power sampling on an RL-trained model: 0.492->0.494 with fixed power, 0.549 adaptive (DeepSeek-Math-7B-RL, 2610.08563) => little for models already trained by RL.
- LPSR 2604.18567: 28.8->44.0 on Llama-3-8B MATH, one seed, layer choice decides everything, HumanEval +2.1.
- Probes (NeurIPS 2026 no. 166022): 4B/8B reasoning models; no probe finds the failing step better than trace length; can only inform "retry or not".

## Own-error blindness
- 2606.05976: same wrong claim moved from own thought to <memory>: flagged 16.7->70% (Qwen2.5-72B), 0->86.7% (Llama-3.3-70B). BUT final-answer accuracy did not change significantly; reasoning models gpt-oss-20B / R1 already saturated.

## Loops
- Training-free loops 2605.23872: middle 4 layers, mostly +0.3..+2.6 points; 30B-A3B +0.2..+1.1. 
- UpLoop 2610.25004: 13B tokens SFT, 51.9->58.1 (Qwen3-4B, 20 tests). LoopRes: 3.1B tokens. Kaggle can do maybe 5-10M tokens/week for a 30B => real loop training out of reach; only tiny add-ons.

## Vectors
- 2509.06608: one trained vector per layer: 24.8 -> 42.6, full RL 46.0 (Qwen2.5-Math-7B, greedy); single layer 15 alone 43.9. Llama3.1-8B 21.5->25.8 (full 26.4).

## Judges
- LLM-as-a-Verifier 2607.05391: expected score from token probabilities (20 levels), 3 criteria, 8 repeats: Terminal-Bench 2 83.1->86.5 with 5 candidates (perfect chooser 92.1), pairwise accuracy 73.1->78.3; plain judge ties in 27% of comparisons.

## 21:15 - big finds
- TACT 2605.05980 (NeurIPS 2026): steering a coding agent, no training. Hidden state at end-of-thinking of each step, axes "overthinking" and "acting too early" vs calibrated, only the excess is removed (gate). Qwen3.5-27B: SWE-bench Verified 67.0->73.3, Terminal-Bench 2 30.3->36.0, CLAW 55.9->61.5; Gemma-4-26B +4.8 avg. No extra calls. Labels by GPT-5.4 judge (we may not use that). Harmful flips 3.2%.
- EGLR 2606.16620 (NeurIPS 2026): re-runs top 1-10 layers only on the ~5% most unsure tokens; <5% cost. MATH-500: +1.8..+13.2 with majority over 10 spans; Qwen2.5-3B: temperature vote 72.6, span x temperature vote 74.2, perfect chooser 91.6 vs 83.4 (temperature only). Majority harvests only 28% of the gap. Only maths, small models. => our idea 4 already exists; new part must be the chooser + tests.
- Hippo 2610.24453: memory built only from surprising runs, 8 parallel rollouts compared. Qwen3.5-27B SWE-V 68.8->76.5, WebArena 35.8->43.6.
- FGSE 2611.14326: each lesson tested on target / falsification / regression probes; 104 of 380 kept; without falsification probes harmful updates 3.6->10.6%.
- SkillsBench 2602.12670: self-written skills -1.3 points, curated +16.4.
- AgentRewind 2608.14380: GPT-5.4 on TB2 78.7->83.1; own MettleBench 62.2->87.8; without undoing files 43.9, without undoing the chat 65.9. Not tested on 27B.
- 2608.15939: if KV of an aborted branch stays, it still influences (25 of 63 cells) => restore a clean snapshot.
- Octopus 27B: 32K single thread 36.8 -> tree 64.9 (deep search).
- CATTS 2602.12276 (gpt-oss-120b): vote+referee only at contested steps: WebArena-Lite +5.5, fewer tokens; referee hurts when votes agree.
- Security: ICML 2026 workshop probe 61-67% (chance 50) where asking fails; EMNLP Findings 2026.1252: model knows "A is worse than B" (87-88%) not "A is bad". DuoSteer 2608.30025: -26.9% vulnerable code, 7-8B only.
- Self-Harness 2606.09498: Qwen3.5-35B-A3B 23.8->38.1 held-out TB2 (64-case subset, 2 repeats).
- LessQuantLoss: EoRA 2410.21271 closed-form patch for quantisation; 3-bit Llama3-8B GSM8K +11.45. At ~4.3 bits far less to win.

## Own data: wiring vs dice (300 unseen questions, chance that at least one of 6 tries is right)
dice on normal Muse 78.7%, dice on best loop 80.1%, normal+5 loops 82.3% (one draw each). => wiring adds 2-4 points of coverage over dice. Real but small. (four-choice questions, so guessing alone covers 82% in 6 tries! weak test)

## 21:18 - more
- TACT details: hook only at the end-of-thinking token, top-10 layers; ~2,000 runs, $600 of judge calls; random axes 66.4, shuffled labels 65.9 vs base 67.0 (so the direction matters); AUC .91 -> .87 after removing length; NO comparison with a simple thinking limit (gap!). Transfer SWE-V axes -> Multilingual +4.2, Pro +3.6.
- RGS 2612.06690 (Dec 2026): ONE backward pass over graded own answers gives a steering vector = median 50% of LoRA gain (+13.9 points avg, base models 0.6-14B, part is format repair); +200 RL updates: 92%. Vectors from comparing activations (the usual way): only 7%, almost at right angles to the gradient (|cos|<.04). 1,000 prompts x 4 answers. Reasoning models/quantised not tested?
- Latent Programming Horizons 2607.05188: probes in Qwen3.6-35B-A3B: AUC .83 "will this edit pass the tests" at the moment of the edit. Observation only, no control.
- 2602.03338: good failure prediction (AUROC .94) still hurt: -26 pp; stepping in helps only if p > d/(r+d); do a 50-task pilot; choose best-of-2 rather than interrupt (perfect chooser +7..11).
- HarnessTax 2612.05657: harness changes cost, hardly success, for strong models (contradicts Self-Harness for small ones).
- ASA 2602.04935: probe-gated vector for tool calls, 1.5B F1 .18 -> .50; 7B .38 -> .64.

## Idea forming: "puzzle book" (turning points of own runs, proven by forks) -> 30-min exam for every engine trick + fuel for one-backward-pass vectors and loop gates.

## 21:20 - the pieces that fit together
- 2610.10478 Before They Can Solve: exam made of the DECISIVE step of successful runs (first step after which tests pass). Reading-only score (bits needed for the right action) ranks 10 checkpoints like the full benchmark: Spearman .964; 16 short continuations from the prefix: .95-.99. => cheap exam for our engine tricks.
- 2612.08921 Short Branching (Dec 2026): 444 runs/111 issues: from saved states, short edit-only branches. 54.6% of solved runs could have finished earlier; of 193 failed runs 13 had held a right patch and 19 more had one within a short branch (=32/193 = 16.6%).
- CSO 2602.03412: 671 verified step pairs, Qwen3-8B GAIA 35.9->49.5 (SFT->CSO); BUT alternatives from Claude-3.7 (not allowed for us); policy-only pairs 42.7.
- SWE-Replay 2601.22129: restart from middle steps: 63.2->65.0 Devstral-Small-2, 12% cheaper.
- SOAR 2601.18778: self-made stepping-stone problems 3B: +9.3 pass@32 on hard maths; structure matters more than right answers; very expensive (200 outer steps).
- SkillOpt-Sleep (Microsoft): nightly replay with held-out gate; +3.6..+4.5; 400k tokens per night; single seed.
- Know Before You Fetch 2606.29959: gating search helps mostly when search budget is tiny or index is big; Qwen3-8B TriviaQA rescue 14.7% vs harm 13.2%; signal: probability of own closed-book answer (AUROC .63-.74).
=> IMPATIENT TWIN: side lane tries to finish now from every state; tests judge; gives (1) earlier finish/rescues, (2) self-made labels dawdling/rushing for TACT-type steering, (3) decisive steps for the puzzle book.

## 21:22 - checks against my favourites
- Short Branching itself warns: winners were picked by the hidden benchmark tests; visible tests can pass on wrong patches; not a stop rule. 4 branches per state, edits only, 4 turns; a branch costs 1.7x one normal turn. => use twin for LABELS in the lab, not to end live runs.
- TrajEvolve 2610.28060: labels steps by deleting them and replaying the rest (no judge model), only steps that change files; Qwen2.5-7B WebShop 68.8->82.0 (RL). => processor-only labels possible.
- 2602.17875 paired security review: Qwen3-Coder near 55%, "choose the shorter version" scores 82% (trap: length); an "already audited" comment changes verdicts.
- No replication of TACT found. One small preprint (Zenodo, 20 runs) says steering failed on stalled runs, interruption worked better.
- Muse's memory: engine.py says ~7 KB per token (8-bit) => 10,000 tokens = 70 MB on disk, instead of ~90 s of reading at 110 tok/s.
- CSO rule-abiding variant (own alternatives only): 35.9 -> 42.7 GAIA (8B).

## 21:24 - last evidence round
- EASD 2512.23765: where helper and big model are BOTH unsure and like the same words, refuse the obvious one: Qwen2.5-32B 49.35->52.89 (6 tests), 72B +1.78. A helper is already running in our engine => free signal. (32B GPQA 46->55.6; MATH no gain for 72B)
- SU gate 2609.05274: helper's surprise as alarm: AUROC .77-.80 trained; stopping on it cut errors 21->15% but solved tasks FELL 49->44%. => alarms must not stop the agent.
- Vicentino, Zenodo 20490286 (Qwen3.6-27B, 20 stalled runs): inner steering inert (p=.63), a neutral interruption message raised finishing 30->70% (p=.021). Small, not reviewed.
- Phi-4 PTS 2412.08905: training on single deciding tokens: GPQA 47.3->53.6, MATH 77.1->80.5, HumanEval 79.5->81.6.
- Hogwild 2504.06261: lanes that see each other live, QwQ-32B, no training: better at equal steps (figures only); gets worse with small models/long text.
- EGGROLL 2511.16652: a different small change per lane in one batch at up to 91% of normal batch speed => per-lane wirings are technically sound.
- Muse Glimmer 1.5 on AA v5.0.2 at xhigh: 88.65M output tokens (Meta).

## Decision
Bet = impatient twin (fork at every state, tests referee) -> labels -> one-token steering; by-product = puzzle book (exam + training pairs).
Order: 1 twin, 2 puzzle book + one-backward-pass gradient, 3 second opinions at unsure words. Then save points, night trials, eight wirings, compare-don't-ask, damaged twin.

## 21:22 - THE FIND: Muse's long memory carries no positions
- Muse tech report 2610.24628: 52 layers, hidden 6656, 32 query heads, 2 KV heads x 128, pattern local-local-local-global, window 2048, RoPE (position code) ONLY in local layers. Our own engine source says the same: `hparams.rope_pattern = hparams.is_swa_impl` (muse.patch line 2409). 13 global layers (Raschka, 1.5).
- So everything older than 2,048 tokens is visible only through 13 layers, without positions = an order-free bag of notes. 13*2*128*2 = 6,656 numbers per token = 7.07 KB at 8 bit (engine.py uses 7e3: fits).
- => a text read ONCE can be saved as those 13 layers' notes and plugged into any later chat, next to others, without reading again. For text >2,048 tokens back that is almost exactly what normal reading leaves anyway.
- Octopus 2611.06956: reading another branch through attention layers only: keeps 92.2% of the information, 2.7% off task (pasted text 57.9% off task); dense Qwen3-4B with 9 of 36 layers mounted: 96.9% same next word as with full context. Muse: 13 of 52 = the same share, and no position trouble. Exact-word recall lower: .61 vs .76 pasted.
- Nobody found doing this for sliding-window + position-free global layers (1 search; KV Packet 2604.13226, RedKnot 2606.06256, KVLink 2502.16002, APE 2502.05431 are for ordinary models; APE keeps 93-98% of normal quality, without repair a large drop).
- Traps: speed (engine README: after reading 24,687 tokens writing fell to 7.9/s from 13.4/s), several starts of text = several attention sinks, files that refer to each other were read apart, exact quoting.

## 21:24 - trying to break plug-in memory
- Ordinary models: gluing separately read texts together without repair is bad. KV Packet 2604.13226, Llama-3.1-8B, HotpotQA F1: glued .215, repaired .423, read normally .460. Causes: each text's first word acts as a "start of everything" magnet; texts never saw each other; wrong positions.
- For Muse: positions are no issue; magnets avoidable by reading every text after the SAME start prompt and plugging in only the text's own part (APE's "shared prefix"); texts not having seen each other remains.
- llama.cpp keeps two stores (kv_base = global layers, kv_swa = local); seq_cp simply calls both one after the other => copying only the global one is a tiny change (checked in upstream source llama-kv-cache-iswa.cpp). No flag for "global only" in that file.
- Muse report: global layers "rely on" position hints from nearby local layers (relative ones), so no absolute positions in the notes.
- Precise wording: older text is DIRECTLY visible only through the 13 layers; a weak relay through local layers exists.
- Long window matters: Octopus 27B baseline one thread 32K 36.8% vs long window 56.1%.

## 21:28 - more checks on memory surgery, and a look at Muse's own saved runs
- MEASURED in muse-harness/bench (2 saved runs of the same small job, normal agent mode): 12 steps / 5.06 min / 4,273 words written at 14.2 per s / 2,521 read; 9 steps / 6.2 min / 2,817 written at 7.7 / 2,725 read. => reading is only ~7-8% of the time in short jobs => plug-in memory saves nothing there.
- Same runs: everything needed had been read after step 3 of 12 and step 2 of 9; right fix written at steps 5-6 and 4; tests passed at step 7 and 5; the rest = checks and polishing (partly asked for by the agent program's own automatic check). N=2, same job: only a hint that Muse dawdles.
- Cache Engineering for Agents 2610.28577: old tool output removed from the running memory WITHOUT re-reading the rest: average of 4 tests GPT-OSS-120B 51.0->53.1 at 7.3 instead of 11.2 cents; MiroThinker-1.7-Mini (30B, 3B active) 44.1->45.8; MiniMax-M2.7 52.4->53.7. Removing old THINKING hurt (SWE-V 41.0 -> 36.5/34.5). Going on past the limit: BrowseComp-Plus 55->62. They must rotate positions; Muse needs no rotation.
- SideQuest 2602.22603 (gpt-oss-20b, trained): -56..65% peak text, loses up to 2% (FRAMES) and 5% (BrowseComp).
- Complexity Trap 2508.21433: hiding old tool output, Qwen3-32B thinking 23.0->24.6 (within error), cost -10%; Gemini Flash thinking 40.4->36.4 => not always free.
- Whole project in view 2505.08120: Gemini-1.5-Pro 38% vs 32% with tuned scaffold; not checked for ~30B models.
- llama.cpp refuses jumps in positions for normal text batches ("Y = X + 1" check in llama-batch.cpp) => must be relaxed or numbering must follow the largest mounted number.
- SWAN-GPT 2504.08719 and Cohere RNoPE-SWA 2501.18795 = same layer design as Muse; no one found using it to plug texts in/out (4 searches).

## 21:29 - decision changed
Bet = "LEGO memory" (plug in / pull out / fork / rewind / merge, because Muse's 13 far-seeing layers carry no positions). It includes the save points. 2 = impatient twin (its first user). 3 = puzzle book. Runner-up: doubt seats.

## 21:34 - last checks, report written
- Position property confirmed a third time: upstream llama-hparams.cpp `has_rope(il)` is true only where `rope_pattern[il] != 0`; the Muse loader sets `rope_pattern = is_swa_impl` and `load_swa_pattern(ml, 4)`. 52/4 = 13 far-seeing layers.
- llama-kv-cache-iswa.cpp: seq_rm goes to both stores; get_can_shift needs equal store sizes => `--cache-reuse` blocked unless the local store is full size.
- EGLR replays the LAST layers (not the first); abstract says a code test gains too.
- Adaptive power sampling 2610.08563 on a trained 7B maths model: MATH500 .492 -> .549, HumanEval .524 -> .598 (with voting) => parked, not dropped.
- Tree-like Self-Play: 75.8 vs 57.0 = secure code at first try, against ordinary training.
- Gain for LEGO memory lowered to +2..+6 on long jobs (50% for >= +3): the +8.8 in Octopus is against a chat that could not shorten itself; pulling out beats summarising by only 1.7.
- Report: reports/New ideas for smarter Muse.md

## 21:37 - independent repeat of TACT found -> bet changed back to the twin
- 2611.30405 (Optimistic online steering) rebuilt TACT itself on Qwen3.5-27B with mini-swe-agent: SWE-bench Verified 55.0 -> Cap 62.0 / Gate 57.0; Terminal-Bench 2 28.1 -> 32.6 / 30.3; choosing the dose on the fly 65.0 / 34.8. Single runs; does not say who labelled the steps.
- Original TACT table: Cap 69.1 / 32.6 / 57.8, Gate 73.3 / 36.0 / 61.5, base 67.0 / 30.3 / 55.9; steps 75.2 -> 55.7 (Cap), 65.3 (Gate).
- All 10 of 10 comparisons positive, +1.9..+7.0, mean +4.0. But the better form differs between the groups (noise).
- 2602.16284 (Attention Matching): shrinks notes of the global layers only, also for Gemma-3-12B; finds that reading chunks separately is less faithful than cutting up one full reading (loss not quantified) => another warning for plugging in.
- 2 more searches: still nobody using position-free far layers for plug in/out. Raschka: 13 KiB per extra word in BF16 for Muse 1.5 = fits 7 KB at 8 bit.
- Final: 1 twin (bet), 2 LEGO memory, 3 puzzle book, next doubt seats.
