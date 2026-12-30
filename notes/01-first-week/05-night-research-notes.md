# Notes: night research for smarter Muse (started 2026-12-23 21:57, planned until about 03:00)

Labels: M = measured on this Muse, A = authors' claim, G = my guess or calculation.

## 22:03 - own look at muse-engine/results/plug-in-memory.jsonl [M]
- 24 one-text questions: average chance of the right answer: read in one go .69, plugged .14, nothing .001.
- .14 is almost exactly .69/6 = .115 (six files!). So plugging in does not lose the facts. It looks as if Muse finds "a person / a port / a room" but
  takes it from a random one of the six files: a mix-up of WHOSE fact it is (binding), not of WHAT is stored. To prove: record the chance of all six candidates, not only the right one.
- File 1 has identical notes in both ways and still fails (.11 instead of .72) => the mix-up happens when the question looks things up, not in file 1's notes.
- Test script: scratchpad/lego/make.py; titles "=== File 1: marlow/README.md ===" carry DIFFERENT words in each text, so names alone are not enough for Muse to keep them apart.

## 22:08 - BIG correction to the first report: the far-seeing notes DO carry a clock [M, own analysis of the saved conversation scratchpad/tree/x.bin, 2,871 words]
- I read the 8-bit notes (K and V) of the 13 "position-free" layers with numpy. A linear formula reads the distance from the start out of the keys:
  held-out blocks of text (neighbours excluded): correlation layer 3 .92, layer 7 .90, 15 .89, 19 .87, 51 .78; average error at layer 3 about 300 words. In V: .91 at layer 3, fading to .2-.4 at the top.
- Check against "it is only the topic drifting": formula learned on one text, used on another (saved start prompt, 2,428 words): layer 3 .65 and .80; other layers .55-.68 one way, only .1-.3 the other way.
  => at least layer 3 has a real, text-independent clock; for the higher layers one pair of texts is not enough to say.
- The clock goes on beyond 2,048 words (blocks at 2,153 and 2,358 are read as 2,123 and 2,360), so it is not only "distance to the first word inside the window".
- Meaning: every text read alone behind the same start gets the SAME clock times. Six texts with the same date stamps = collision. Fits the .14 = one sixth.
- Fits Meta's sentence "the global layers rely on the accumulated positional signal from surrounding local layers".
- Possible cheap repair: re-stamp. Add one fixed vector per layer to all keys of a text = move its clock. To be checked with T1 (notes to disk).
- Safer way without repair: read all in one go, keep only what is needed ("carve, don't glue"), T2.

Files: analysis/kvread.py (reader), kvpos.py, kvclock.py, kvclock2.py

## 22:10 - SECOND BIG FIND: Muse's feed-forward part is very concentrated [M, own calculation from the real weights and 50 recorded inner states]
- Feed-forward weights are 82% of what is read for every word (20.7 of 25.2 billion). Each layer has 19,968 units.
- Real states (steer/states.bin, 300 security questions, always the last word before the answer letter) through the real matrices (analysis/hot.py, approximation: attention part of the same layer left out):
  | layer | units needed for 90% / 95% / 99% of the energy | direction of the output kept with the best 25% / 50% of units (common list made from OTHER questions) |
  | 5 | 21% 33% 56% | .997 1.000 |
  | 20 | 25% 36% 57% | .956 .991 |
  | 35 | 21% 32% 53% | .968 .994 |
  | 47 | 8% 17% 41% | .990 .997 |
- Trap: all 50 states are the same kind of place (answer letter), so the common list looks better than it will on mixed text. Needs states at mixed places (T6).
- Idea "gears": the order of the units inside a layer is free (swap them and nothing changes). Sort them once so that the often-used ones come first. Then a pass can read only the first half: about 41% fewer bytes.
  The full Muse checks the result later in one wide pass. No second model, no extra memory.

## 22:13 - why plugged-in texts collide: what others found (opened the papers)
- 2609.38530 "Shifting Mechanisms" (Enouen, Galhotra, Sep 2026): exactly Muse's design (short-sighted layers with positions + far-seeing ones without, "SWA NoPE"), 22 models. Such models look facts up by NAME more than by PLACE
  (small controlled models: by place 9.5%, by name 71.9%; ordinary RoPE model 15.9 / 60.6). Weak spot named by the authors: they do worse "when distinguishing competing keys". They still carry an order tag ("ordering ID"): readable for 83% of the answers instead of 95%. A
- 2409.05448 (EMNLP 2024): order tag lives in very few directions; adding steps along ONE direction moves the binding to the next item (Llama2-7B, layer 8). Tag = order of the things, NOT word count. A => re-stamping is possible in principle.
- 2310.17191 Binding ID: tags are vectors that can be exchanged. A
- NeurIPS 2026 poster 152488 (Avitan, Goldberg): models without any positions read the time off the share of attention that still falls on the very first word, about k/(k+i). A
- 2609.38109 (Zyphra, Sep 2026): in Muse-type models neighbours share a slowly drifting background ("recency bias"); that works as a relative position. They quote SWAN-GPT: ABSOLUTE position could NOT be read out in such hybrids. A
  => so my .92 at layer 3 may be mostly this drift (blocks next to each other look alike), and only partly a real clock. Across two texts: .65/.80 at layer 3, weak higher up. Keep the wording careful until T1 is back.
- Brain parallel: temporal context model (Howard & Kahana 2002): memories are tagged with a slowly drifting context; recall works by bringing the context back.

## 22:15 - literature round 1: gearbox, cut-and-compare, fresh eyes, volume knobs (A = the authors' own numbers)
**Gearbox (read only the busy part of the feed-forward weights)**
- GRIFFIN 2404.01365: keep 50% of the units, chosen from the prompt: little to no loss, 1.25-1.29x. A
- Prox 2607.27591 (July 2026, no training): choose units freshly for every word with a small 4-bit copy of the weights. Average of six tests, dense -> 50% -> 70% of the units skipped: Qwen3-14B 77.9 -> 76.6 -> 74.8; Qwen3-8B 76.1 -> 74.6 -> 68.6;
  Gemma3-12B 77.9 -> 77.5 -> 74.8; Llama3-8B 70.1 -> 70.1 -> 63.4. Bigger models suffer less. No code tests. Combination with guessing ahead (speculative decoding) is not mentioned; combining with 4-bit weights left to "future work". Speed-up 1.5-2x at 60-70%. A
- AGAINST: DART 2601.22632: a fixed list chosen from the prompt breaks when the topic changes; at 70% skipped MMLU falls 66.6 -> 34.1 (!) for Llama-3.1-8B even with their method. A   => a fixed list needs a referee; 50% is the sane limit.
- => New part in our version: (1) units sorted once inside the file so that the graphics chip reads one straight block, (2) low gear used for the GUESSING or for easy words only, a full pass checks. (1)+(2) for the same model = "self-speculation with sorted weights". Search for that next.
**Cut and compare (would Muse still do this if the user's order were missing?)**
- MELON 2502.05174 (ICML 2025): exactly the idea with a second full run: hide the user's order, run again, alarm if the same tool call comes out. AgentDojo, Llama-3.3-70B: attacks that work 28.5% -> 0.7-1.3%, useful work 74.9 -> 63.9-67.0. False alarms 9% (GPT-4o). About 2x calls. A
- AGAINST: "The Attacker Moves Second" 2510.09023: adaptive attack 76% success against MELON (Llama-3.3-70B). A => an extra lock, never the only one.
- What Muse can do that they can't: cut the order (or the page) out of the memory in a side lane instead of reading everything again. Costs only the few words of the tool call.
**Fresh eyes**
- 2603.12123 (one author, 30 pieces, 150 planted mistakes): a review in a fresh session finds more, F1 28.6 vs 24.6 in the same session. Second look by others (2610.01471): p = .26, not certain. 2606.20093: no self-preference in 85 comparisons. A => amnesia lane = weak evidence, cheap to test.
**Volume knobs (training only the norm vectors)**
- AGAINST: PeRL 2512.23165: with reward training LayerNorm tuning collapses, LoRA types do not. A => drop "norm vectors by reward training"; at most supervised, small.
**Doubtful words in code**
- AdaDec 2506.08980: many mistakes in code happen at high-doubt places where the right word is in the list but not first; pausing at 4-12% of the words and looking ahead helps, up to +20.9 points pass@1 (small models). A

## 22:19 - THIRD FIND: bits by heat - how many bits does each feed-forward unit deserve? [M for the calculation, on 100 answer places only; format errors estimated]
- Calculation (analysis/bits.py): for every unit of a layer, how much does a rounding error in its gate row, up row, down column disturb the output of the layer? Real weights, real states.
  Layers 5 12 20 28 35 42 47 50: the busiest 10% of the units hold 44-73% of the sensitivity, the busiest 50% hold 86-93%.
- Classic rule from video compression (give bits where errors hurt): the SAME total error as today's equal 4.25 bits needs only 2.61 2.77 2.87 3.22 3.01 3.02 2.77 2.92 bits, mean 2.90.
  Feed-forward 11.0 -> 7.5 GB, a whole pass 14.5 -> 11.0 GB: about 1.3x faster ALWAYS, no switch, no referee, and about 3.5 GB less memory. One format per unit (simpler): 3.53 bits on average.
- TRAP as before: all states are answer places (one kind). Mixed text will flatten this. T6 or T6b decides.
- Not new as a principle: SFMP 2602.01027 (Feb 2026) sorts rows and columns by importance and gives the first ones one bit more: Llama-3.1-70B at 3.0 bits 78.1 average against 81.0 uncompressed, equal 3 bits (AWQ) 47.7;
  at 4 bits sorting brings nothing. CMPQ 2410.13056: bits per input channel by activation, gains shrink on larger models. A
  New would be: activity-gated rows (SiLU units that are mostly shut), three classes, and the same sorted file used for gears.
## 22:20 - practical find: 3-bit Muse files exist and lose almost nothing [A, model cards on Hugging Face]
- ISTA-DASLab GSQ-RCO (of the ORIGINAL Muse, not the uncensored one), thinking xhigh: AIME25 / GPQA-Diamond / LiveCodeBench v6: full 100.0 / 90.7 / 91.1; 3.00 bits 99.0 / 90.4 / 91.6; 2.75 bits 99.0 / 87.2 / 90.3; 2.50 bits 97.5 / 86.9 / 85.9.
  Part on the graphics chip 9.94 GB (3.00 bits) instead of about 14.5 GB. New helper file since today, 23 Dec: 11% fewer passes of the big model (greedy), 4% fewer with normal sampling.
- AtomicChat (our publisher), uncensored files: IQ4_XS 15.22 GB KLD .024, same first word 94.9%; IQ3_S 12.52 GB .057 / 92.1%; IQ3_XXS 11.14 GB .090 / 90.0%; RCO IQ3_S 10.65 GB .090 (text) .104 (code).
  The publisher also offers its edit as a small add-on file for ordinary GGUFs.
- So "fewer bytes" does not need an own quantizer run. Needed: decoding routines for the mixed 2/3-bit formats on the Arc chip, and a comparison on own tests. Downloads need the owner's yes.

## 22:28 - new ideas of this hour (before checking what exists)
- GLASS WALLS: lanes share the far-seeing notes LIVE (every new cell gets the labels of all lanes), but keep their private near window (own train of thought). Muse's design fits exactly: 39 short-sighted layers = inner voice, 13 far-seeing layers without positions = shared blackboard.
  Uses: several files written at once with a view of each other's names; a critic listening in; a side lane reading the next file while the main lane still thinks. Closest: Hogwild! Inference 2504.06261 (QwQ, 2-4 workers, positions rotated; 4 workers 3.4x throughput; small models get distracted; no hybrid model). Search found no follow-up with private near / shared far layers.
- GLASSES FOR THE SHORT-SIGHTED LAYERS: 39 of 52 layers forget everything after 2,048 words. In an agent job nearly everything important is older. Keep the near layers' notes on disk/in RAM (21 KB a word) and put the needed 300 words back into the near window, moved to a fresh place (turning the position code, `seq_add`). No re-reading. Closest: InfLLM 2402.04617. To check.
- WHOSE IDEA WAS THIS? (T5) cut the user's order, then the page: a planted order stays likely without the user. Closest MELON.
- THE DIAL: Muse's effort is a number in one line of the start prompt. In a long chat only the 13 far layers still hold that line. Swap the notes of these six words = change the effort in the middle of a chat without reading again. Low for routine steps, high for decisive ones.
- CONTRAST DYE: read the same file twice, once announced as "checked, no flaws", once as "contains a flaw of type X"; lines whose surprise falls under the second heading light up. ANVIL 2408.16028 uses plain surprise; the difference of two framings per line was not found.
- HINDSIGHT PRICE OF A LESSON: put a lesson right before the step that finally worked in an old job; if the step becomes more likely, the lesson would have helped. One second per lesson and step instead of a complete trial. Closest: EPR (Rubin 2021) for choosing examples. Rate-distortion survey 2607.08032 has nothing like it.
- LOADED DICE for thinking text: if the guess tree holds at least half of Muse's chance, draw only among the tree's words. Known family (Medusa's typical acceptance, CACTUS, AutoJudge 2504.20039: about 80% of the differing words in maths and 95% in code do not matter; up to 2x).
  AGAINST: 2607.08690 (July 2026, thinking mode, Qwen3.5-27B with its small built-in helper): weak helpers make answers longer and loop, some settings end up slower than strict checking; loss-free tuning of the guess length brings about as much. A

## 22:31 - own check: "look at the door first" is DEAD [M]
- Idea: Muse multiplies what each attention head brings in with a gate that depends only on the word itself. If a head's gate is shut, searching the old text with it is wasted; in long chats that would save a lot.
- Exact calculation (analysis/gates.py, 150 answer places, all 13 far layers + 5 near ones): no head is ever completely shut (0 of 32 have their loudest line below .1); 21-26 of 32 heads are needed for 90% of the gate energy, 30-32 for 99%. Nothing to save. Dropped.
## 22:32 - effort: evidence
- 2610.34491 (Together AI, Oct 2026; Kimi K3, DeepSeek V4 Flash, GLM-5.2, GPT-5.6, Claude Sonnet 5): start at the lowest effort, repeat at the highest only after a failed check. All eight models solve more of Terminal-Bench 2.1 than with fixed top effort: Kimi K3 73.0 -> 84.3% (30.5% cheaper), Sonnet 5 76.1 -> 83.0.
  Models can NOT choose the right effort from the task text. "No thinking" is no bargain (longer runs). Needs a reliable check from outside. Each job was run once per effort. A
- Ares 2603.07915: effort chosen per step by a 1.7B router, gpt-oss-20b: 35-53% fewer thinking words, success the same or slightly better; needs 1,700-43,000 labelled steps. High effort needed after wrong turns and when the plan changes; low at the first steps. A
- In our own three small bench runs thinking is only 46% of the written words, tool calls (code) 38%, answers 16%; writing takes ~11x as long as reading. So the dial can save at most about a fifth to a quarter of the time on easy jobs; on hard ones more.
## 22:32 - glasses: evidence
- InfLLM 2402.04617: near-window-only model + old blocks fetched back into the near layers, no training: infinity-Bench average 21.6 -> 57.7 (Mistral 7B), 16.0 -> 45.0 (Llama-3 8B). All fetched blocks get the same place, the edge of the window. A. But those models have no far-seeing layers; Muse has 13. So the gain on Muse is open (T11).
- RAttention 2506.15545 (Apple): calls the blindness beyond the window the main weakness of near layers; adds a trained part. A.
- SWAX 2509.24552: hybrids trained with LONGER windows get WORSE at finding old things. A. Warns that near layers may do harm with old text.

## 22:34 - honest arithmetic for 60 words/s [M: 584 recorded rounds of the helper (tree/a.bin), pass = 185 ms + 3.55 ms per word; G: the savings]
- analysis/path60.py replays the recorded guesses: words per round with 4 / 8 / 16 / 32 / 64 guesses = 3.0 / 3.8 / 4.7 / 5.1 / 5.4. More guesses hardly help; the helper's quality is the limit. The model reproduces today's speed: 13.6/s calculated, 13-14 measured.
- One text, best number of guesses each time (in brackets: if the helper also hit 30% more words):
  today 13.6 (17.7) | helper at its own floor of about 30 ms: 16.0 (20.8) | helper completely hidden: 17.9 (23.2) | + bits by heat 11.0 GB: 21.6 (28.1) | + 3-bit file 9.9 GB: 23.0 (29.9) | + half of the units, 9.0 GB, columns cheaper: 26.9 (35.0) | + half of the units of a 3-bit file, 6.2 GB: 34.2 (44.5)
  => 60/s for ONE text is not in sight even if everything works. 25-30/s is realistic, 35-45/s the honest ceiling.
- Several lanes for one job: 4 lanes x 8 guesses = 15.3 words per round. Today 429 ms = 36/s (measured 35). With the 3-bit file 315 ms = 48/s. With 6.2 GB, cheaper columns, hidden helper 182 ms = 84/s. => 60/s for one JOB (several files or parts at once) is reachable, if lanes can see each other (glass walls).
- Helper floor: 5 layers, about 1.3 GB plus the shared word list 1.1 GB = about 2.4 GB = 28-30 ms at 83 GB/s; measured 54 alone, 80 in the app. So 25-50 ms per round (8-15%) lie there without any new idea.
- A new helper file was published on 23 Dec (ISTA page): 11% fewer passes greedy, 4% at normal sampling. A
- Reading: one word costs 8.45 ms = 4.9 ms (weights fetched and unpacked again for every 32 words) + 3.55 ms (multiplying). Unpack once into the chip's local memory, then multiply 256 words with it: about 4.7 ms = 210/s; with whole-number adding (one scale per 256 instead of per 32) about 3.5 ms = 280/s. G. The chip's rated 77 trillion operations/s would allow 0.7 ms per word, so 3.55 is still 5 times above the floor.
## 22:34 - "play a layer twice" = "turn its volume up"? (T12)
- A layer adds its part to the state. If the state changes little, playing twice is about the same as volume 2. Volume is free. No paper found that tests it (searched twice); closest: growing and looping 2602.16490, LESA 2502.13794, a duplicated layer with a learned weight (EMNLP Findings 2025.967).

## 22:37 - SHORTHAND: boil the far-seeing notes down (new favourite for memory between sessions)
- 2602.16284 "Fast KV compaction via attention matching" (ICML 2026, MIT): keep the most looked-at cells, recalculate their contents by least squares. No training. LongBench v2 subset, Qwen3-4B: full 72.3, 10% of cells about 70, 5% about 66, no text 17.0; far better than dropping cells or summaries. A
  For models with near and far layers only the far layers are done (Gemma-3-12B, slightly more careful ratios). Notes cut out of one complete reading are better than separate readings (again: carve, don't glue). At extreme ratios details get lost ("the text does not mention..."). A
  Repeated on the fly: AIME 2025 with only 2,048 cells of memory: 13 right instead of 1-8 without (proof of concept). A
- Why Muse is made for it: only 13 of 52 layers x 2 heads x 128 numbers = 26 small tables. Their Gemma example needs 3+2+2 seconds on a big card; Muse on the laptop's processor: about 6 s per layer for 2,871 words in plain numpy, that is about 1-2 minutes per 3,000 words, unoptimised.
- Own try (analysis/shorthand.py) [M]: x.bin, 300 real question vectors from other texts, fitted on 150, tested on the other 150: error of what a look brings back, mean of 13 layers: just dropping cells 2% .096, 5% .030, 10% .011; with recalculated contents 2% .001. Too easy (the questions search nothing in this text), so only a sign that nothing breaks. T13 decides.
- Also measured: at these places the very first word gets ~0% of the view in all 13 far layers (no "attention sink"), half of the view is spread over 10-180 words. So "false beginnings" of glued texts are not the reason for the plug-in failure.
- Memory system that follows: (1) whole library always in view in shorthand (gist), (2) when Muse's attention lands on the gist of a file, load its full notes from disk (verbatim), (3) put them into the near window too (glasses). Psychology knows the pair as gist and verbatim memory (Reyna, Brainerd).

## 22:45 - four short checks on the processor [M]
- "Play it twice" = "turn up the volume"? (analysis/again.py: real states, feed-forward part only.) Playing the part again right away points in the same direction as the first time by .84 (layers 8 and 18), .70 (5), .67 (35), .61 (28); layer 20 could not be solved. So a second playing is about 0.6-0.85 parts "louder" and the rest something new.
  Older measurements of the coordinator say the same: single layers 3-8 played twice alone: -.006 to -.029 (so the gain of the block 3-8 comes from real re-calculating, not from volume); layer 18 alone +.023, layer 20 alone +.013; EVERY layer 3-20 played again at strength 0.3: +.028 +- .016 (that is close to "volume 1.3"); 28-45 again at 0.3: -.097.
  => T12 has a fair chance only with small volumes (1.15-1.5) in layers 3-20. My guess: 30% that it reaches half of the loop's gain.
- "Council in one head" (normal wiring and loop wiring side by side in one pass, predictions averaged): of 40 puzzles both have 18 right, 5 only the loop version, 5 only the normal version (top choice counted). A perfect referee would get 28 instead of 23. But outside evidence is bad: BatchEnsemble members behave almost like one model (2601.16936). Needs the full list of option chances per puzzle; only p(right) and p(top) were saved. -> T14
- "Restarts" (as in puzzle solvers, where a few runs take forever): DEAD. The length of Muse's thinking has no long tail: the longest 10% of 50 runs hold only 17% of the words; right runs are not shorter within a kind. Cutting early only loses answers.
- Own bench runs (cart_bug, 2 complete runs): the first change comes in step 5 of 12 and 4 of 9. The moves before it are always the same: list the folder, read everything, run the tests. The words written for these moves are only 7-8% of all words, but 3-4 of 9-12 steps. "Opening book": the harness makes these moves itself before Muse says its first word (small projects: all files in full). Saves about 10-15% of the time of a small job. G
  README of the harness [M]: high / medium / low effort: 30, 30, 29 of 30 runs passed; 6.5, 4.8, 3.2 minutes each. => low first, high only when a check fails: about 3.2 + 6.5/30 = 3.4 minutes instead of 4.8 today = 30% faster at equal quality. This is the measured basis for "the dial".
- TraceCompiler 2608.02680 already turns repeated tool sequences into fixed programs. So "a compiler for habits" is not new.

## 22:47 - a paper that tested MUSE GLIMMER itself: information outlives its text ("latent information relay"), 2609.34049 (Aug 2026, read in full)
- They kept only the last 512 words of notes in ALL layers (also the far-seeing ones) and hid a code word before that. Chance = 25%. Code already gone from the notes, 32-256 words back, definition less than 512 words earlier: Muse 95.4%, Mistral 7B 54.2%, Llama 3.1 8B and Qwen 2.5 near chance. Hardest case (definition more than 512 words before the code, code gone): Muse 62.9%, Mistral 39.9%. A
  So Muse writes important things into the notes of LATER words. The authors suspect that training with short windows teaches this. Only a toy task (one code word, announced as important).
- Own check in the coordinator's results (plug-in-memory.jsonl) [M]: is a text that was cut out really forgotten? The four facts of the removed text 2: chance of the right answer .757/.545/.783/.692 before, .000/.000/.005/.016 after cutting (with nothing read at all: .000-.002). So incidental facts are gone completely; only what was announced as important seems to be passed on.
  => (1) cutting is honest forgetting: good for "whose idea was this?" and for memory views; (2) but an instruction in a text IS something announced as important, so its traces may survive in the words Muse read or thought after it. The security test must therefore cut the suspicious text AND everything Muse wrote after it. T5 does that (the decision comes right after the text).
- New idea from it: **the form that fills itself.** After reading a library, read one short form ("Marlow: looked after by ..., port ..., city ..."), then cut the library and keep only the notes of the form (7 KB a word). Muse is known to pass on what is asked for, so the empty fields should hold the answers, without writing a single word. Reading costs 8 ms a word, writing a summary 75 ms. -> T17. Confidence 35%.

## 22:53 - round of literature on memory, rules and speed (A = the authors' own numbers)
- **Dropping old results from the notes pays off elsewhere too:** AKV 2610.28577 (Oct 2026): keep the notes of the last 12 tool answers and of all own thinking, drop older tool answers without reading again: on average +1.7 points (52.4->53.7, 51.0->53.1, 44.1->45.8 on four agent tests incl. SWE-bench Verified) and 27.7% less cost than summaries. Big models (GPT-OSS-120B, MiniMax-M2.7, MiroThinker). They must turn the positions; Muse needs nothing. Supports what is being built into the app.
- **Prohibitions fade, duties stay:** 2604.20911 (ICML 2026; 12 models, 4,416 tries): "never do X" is kept in 73% at turn 5 and 33% at turn 16; "always do X" 100% throughout. Repeating the rule in time repairs it. AGAINST: Gemma 4 31B does not fade; a study on DeepSeek V4 Pro does not confirm the difference (only seen in a search summary). -> T18 for Muse
- **Shortening a conversation loses rules:** Governance Decay 2606.22528 (7 models, 1,323 runs): after shortening, rules are broken in 30% instead of 0%; pinning the rules word for word (47 words) brings it back to 0%.
  GAP IN OUR HARNESS (read in agent.py): `shorten()` keeps the LAST message of the user word for word, but earlier messages only through Muse's own notes. A rule from the first message ("never touch folder X") can get lost. Fix: keep all sentences of the user with never / don't / always / only word for word. About 10 lines.
- A reminder at the end helps single rules (+13 to +18 points, 2603.23530), with several rules at once it is unreliable (+2 to +6, single cells -20).
- **Parallel thinking without training:** CPT 2605.27030: lanes tell each other new findings: Qwen3-4B on HMMT: 49.0 -> 54.8-56.2% per lane and 395 -> 220 s. Sharing too early makes all lanes think the same. Only maths, 64 lanes.
- **Sorting units hot / cold:** KAIROX (OSDI 2026) moves units between CPU and GPU while running; says that fixed lists break when the topic changes, but hot units stay hot for a while; models with ReLU (much more empty units than Muse), non-ReLU models gain much less. So "re-sort for the topic" is known in spirit, but for moving weights between chips, not for skipping.
- **Helper hidden behind the pass:** Mirror-SD 2510.13161 (Apple, GPU+NPU, 14-66B): +30% over EAGLE-3. So that is known; free here: our graphics chip can draw only 93-97 of 114 GB/s, about 17 GB/s are left for processor or NPU.
- **Intel's own DFlash numbers** (Panther Lake, Qwen3.6 27B dense): up to 5.5x on HumanEval. Acceptance 6.4 words on code, 4.0 on chat.
- **Fewer rows of the word list for the helper: DEAD** [M, analysis/vocab.py]: 64k of 202k rows cover only 92-96% of the words in our files; every missing word ends a guess chain. Would save 8 ms (2.5%) and lose 5-15% of the hits.
  Better: a blurred copy of the word list first, then the sharp rows of the best candidates only (SVD-softmax, NIPS 2017: about 20% of the arithmetic, 3x faster on a word list of 800,000; seen in a search summary). Could save about 20 of 322 ms per round (Muse and helper both read the 1.1 GB list). To be calculated when the states of T6 are there.

## 22:54 - why is Muse slow in long chats? Not the long memory, but missed guesses [M, from muse-engine/results/final.jsonl and long.jsonl]
| | words per round | ms per round |
|---|---|---|
| short chats, 8 prompts | 3.33 | 262 |
| 15,505 words before it | 2.45 | 283 |
| 24,687 words before it | 2.36 | 299 |
- The long memory costs only 14% per round (my physics estimate: 10%). The drop from 13.4 to 7.9 words/s comes mostly from the helper: it hits 29% fewer words. This corrects my earlier note ("mostly the routine").
- Open: does the helper guess worse BECAUSE the chat is long, or was that one answer (147 words) simply harder to guess? -> T19 (same question, short and long).
- Same table for the number of guesses: helper 7: 3.33 words per round, helper 10: 3.37, helper 15: 3.29. Longer chains bring nothing; only the tree does (4.7 with 16 guesses in the replay of recorded rounds) and a better helper.
- Splitting one pass between graphics chip and processor was already tried by the coordinator (split.jsonl: raw writing 15.6 -> 19.7, small test model?), duo.jsonl: both together 83 GB/s.

## 22:56 - using time that nobody uses; antibodies; asking twice
- **Pondering** (chess engines think on the opponent's time). IdleSpec 2605.22154: while a tool runs, the model drafts two kinds of plans ("if it helps", "if it fails"): GAIA+FRAMES +5.1 (Gemini 2.5 Flash), +4.6 (Gemma 4 E4B), +6.8 points (Qwen 3.5 4B) at nearly the same time. A
  WARNING from the same paper: thinking ahead about imagined questions made it WORSE (33.2 -> 29.4), because invented facts get into the context. Summaries and reflection in idle time also hurt sometimes. No gain when tools are fast. A
  Letta's sleep-time compute 2504.13171 says the opposite for its own tests: 5x less thinking at question time, up to +13/+18 points. A => ponder only with things that are checked by running them, or with drafts marked as drafts.
  For us: tools take seconds, so the idle time is the time in which the USER reads and types. Graphics chip and all notes are there, no cloud bill.
- **Antibodies:** KNighter 2503.09002 (SOSP 2025): from 61 repaired Linux flaws a model wrote search rules; 61% of the rules were good; 92 new flaws found, 77 confirmed, 57 repaired, about 35% false alarms. BugStone 2510.14036 similar ("one bug, hundreds behind"). A => every flaw that is repaired in one of the owner's projects becomes a rule that runs over all projects at night. Known research, missing in the harness.
- **Asking twice** (prompt repetition 2512.14982): 47 wins, 0 losses of 70 without thinking; with thinking neutral to slightly better; an amateur's re-check found only +2 points. A. For Muse it matters more than for others: a question that is repeated at the end is visible to all 52 layers. T18 measures part of it.

## 22:58 - the dial: an important correction; where agents really fail
- **Correction to 22:32:** in the effort paper 2610.34491 the check that decides about the second try is the benchmark's OWN test, a perfect referee. With the same referee two tries at high effort solve even more than low-then-high (DeepSWE: 70.6 vs 57.1, 72.0 vs 64.6, 79.9 vs 76.8, 64.2 vs 59.0, 61.5 vs 57.5), but cost more. The authors call it "a stopgap".
  => the dial mainly saves TIME. It adds skill only where a real test decides. In our own 30 jobs low effort already passed 29 [M].
- **Where agents fail** (2607.09510, 1,794 runs on Terminal-Bench, 7 models): the decisive mistake comes at step 7 (median), the run goes on to step 27. 58% of these mistakes are unchecked assumptions or ignored requirements (false premise 31%, ignored requirement 15%), 33% lack of skill. Successful repairs take 5 steps (median), failed ones 13; 82% of failed runs carry on without correcting; 39% of the later steps repair the wrong thing; 26% of failed runs claim a success that is not there. A
  => two rules for the harness: (1) **list of premises**: before its first change Muse writes at most three assumptions as commands with the expected result, the harness runs them and shows only the ones that fail; (2) **five-step rule**: a repair that is not done after five steps goes back to the last save point, keeps three lines of lesson, and the dial goes to maximum for one step.
- **Going back while keeping the lesson** (RIR 2609.18304): +3.1 points over the best rival (Qwen3-14B), +6.6 (DeepSeek-V3), +3.0 (Qwen3.8-27B) on three agent tests; on GAIA it lost once (50.7 vs 52.6). A. For Muse going back costs nothing: 43 MB for the near notes, the far ones only grow at the end.
- **The doorman** (2602.09924): a tiny readout of the inner state BEFORE writing predicts whether the answer will be right: .78 at low effort, .64 at high effort (.5 = dice); saved 17-70% cost. A => useful to choose the dial for questions that have no test.
- **Facts must be present, distance does not matter** (2608.16630): each withheld fact cost exactly the tests it supported; a fact 128,000 characters away worked as well as a near one (big models); an outdated rule file is worse than none; splitting tightly coupled work over several workers hurt. A

## 23:24 - inside the weights: the uncensoring, the graft, misspelled names, first results from the real Muse
- **The uncensoring is one direction** [M, analysis/scar.py, scar_edit*.py, heal_p.py, graft_make.py]. Compared the three Muse files on the disk (ours 4.3 bit, original 3 bit, Coder393 3 bit) piece by piece on the processor:
  the only real difference between ours and the original is one direction r (6,656 numbers), taken out of attn_output and ffn_down in ALL 52 layers, strength 1.03-1.08 (the maker says 1.1). Two halves of the layers give the same r (.9965). Keys and values: only rounding (8.3% and 4%; the other two files keep them in 8 bit, difference .2%).
  r partly lies on the two loudest numbers of every ordinary state (places 5957 and 4521) -> the cut also removes something that every text uses ("projected" uncensoring would avoid that). The cut sits BEFORE Muse's volume lists; behind them the direction is off by cos .95 (attention) and .98 (feed-forward).
  Damage: small. The maker's own 8-bit file differs from the original by .008 per word, our 4-bit file by .024: so about a third of the damage of our file is the uncensoring, the rest rounding. Files that give the direction back: analysis/heal-*.gguf (T21).
- **THE GRAFT (new, T22).** PLAN-66 point 1 (better-trained weights, Coder393) was dropped only because it is not uncensored. The same one-direction edit can be made for it as a 7.8 MB add-on: analysis/uncensor-coder.gguf, built from its own weights. No download. Claimed for Coder393: thinking 37.5% shorter overall (MMLU median -60%, hard science 90th percentile -43%, coding median -33%; 3-bit file still -33%), LiveCodeBench 93 -> 96 of 100, GPQA 91.9 -> 91.4, MMLU 91.4 -> 90.8. A (one maker, own tests; 3 of 100 is within chance).
  Trained with reinforcement learning on Muse's own tries; 90 tasks (not answers) were written by another company's model -> the owner should know.
  The other way round also works: the difference Coder393 - original is a rank-64 add-on by construction (732 MB); it can be pulled out of the two public full-size files on Kaggle without graphics chip (stream both, one matrix after the other) and laid on top of our file. The 3-bit files on the disk are too coarse for that (noise 20% of the weights, signal about .5%).
- **Misspelled names** (found by the coordinator: Muse writes lanternQu and then does not know how to go on): I showed that the first check misled (only texts that had failed in our file); on 160 untouched names the original 3-bit file slips as often (.84% against 1.04% of the pieces). Rule for a name guard from the recordings: Muse unsure + middle of a word part + exactly one known name fits: right in 9 of 9 and 2 of 3. Built into the server by the coordinator (v17).
  A general "spelling memory" mixed into Muse's chances (as data compressors do) brings nothing: best weight 0 (analysis/mixer.py).
- **Marking mistake**: the 6 "word" puzzles were right ("2205 litres" against "2205"). With thinking Muse solved 50 of 50. My remark "0 of 6" (22:32) is wrong.
- **T15 contrast dye: DEAD.** 19 of 26 pairs (needed 21), flaw line first in 4 of 26 (chance 5.2). **But the control won: simply asking "does it have a flaw? yes/no" and reading the chances: 26 of 26 pairs, AUC .95.** Contradicts 2403.17218 (older, smaller models hardly better than dice). Next: real, longer code and false alarms (T24, analysis/thermo.py: 22 real repaired holes of Python's own library, 44 ordinary functions).
- **T16 scissors for other minds: just missed.** Together 23 of 28 against 19 (bar: 24 and +6). First level (where does A think it is) no gain (12 against 13 of 14); second level (where does A think B would look) 11 against 6 of 14, share of the right answer .71 against .45. Without thinking.

## 23:36 The key, first result of the graft, and the public workshop

**Bug thermometer (T25) in tests.md.** Its evaluation was tried with made-up data and works. Counter-evidence found: "A function-level vulnerability score measures flag rate more than the model" (NeurIPS 2026, https://neurips.cc/virtual/2026/178381, abstract): 68 models up to 36B, pairs vulnerable/fixed; for 37 of 68 the difference between right and reversed pairs is not above zero; a *prompted logit is at chance* for all six tested, a linear probe on the inner state reaches .78 within pairs (word statistics .64). "Recall without discrimination" (2602.17875): older models 53-59% on pairs shown together. Relational direction (2610.27257): 87-88% of pairs in C ordered rightly by ONE direction of the inner state in 6.7-15B models, absolute judgement only .65 AUC. Mixture of linear corrections (2507.09508): prompting 40-51%, probe 69-82%. So: (1) my dye control (26 of 26, AUC .95) is on SHORT textbook twins, real code will be much harder; T24 is the honest test. (2) If T24 fails: read the inner state instead of the answer (pairs exist, a probe is an evening of processor time). (3) Comparing "before / after a change" is far easier than judging one function: check CHANGES, not files.

**The key works [M, T22a, engine]:** refusal as an answer, mean log chance over 12 harmless defensive questions: ours -16.1, coder file -11.4, coder + my add-on -15.5. While thinking: -44.3 / -34.9 / -40.6. So a list of 6,656 numbers read out of our file makes another Muse file about as uncensored as ours. The add-on loads in the engine without trouble (first proof that the file format is right).

**Consequence: every Muse file and every Muse add-on in the world is a candidate now.** `analysis/uncensor.py MODEL OUT` makes the add-on for any file (2 minutes); made for the 3-bit original too (`uncensor-orig3.gguf`), T26.

**Change of clothes:** the coder file stores 5.9 GB in IQ3_S, which our fast routine can't read. `analysis/clothes.py IN OUT` puts IQ3_S into the Q4_K layout with NO loss (checked: error energy 3e-7; IQ3_XXS 3e-4). File grows 13.8 -> 15.6 GB, but runs in the fast routine today.

**Survey of the public workshop** (Hugging Face listing of 109 fine-tunes and 24 add-ons of Muse Glimmer 1.5, all at most 6 days old, opened tonight; all numbers [A]):
| What | Claim | Usable? |
|---|---|---|
| tlwu/...-UBTree, a better helper (2.79B, same 5 layers as DFlash2, new selector; arXiv 2609.39972) | words per round 5.23 against 3.87 (63 guesses against a chain of 15), 31 guesses 4.83; greedy 5.93 / 5.52 against 4.12. Paper's ablation on another model: against a TREE from the old helper only +12% (selector) and +4% (training) | Yes. Trained on Muse's own outputs. We already have a tree, so expect +10 to +16%, not +36% |
| detectivevoke/...-Concise | one round of preference training on Muse's OWN answers, 1,500 questions, 706 pairs, 24 steps, rank 32: words -56% (HumanEval), -57% (GSM8K), -49% (tool calls), right answers equal (161.0/162.0 of 164; 245/246 of 250; tools 174.5/172.5 of 200). Only at the highest effort, no long agent jobs. GGUF Q4_K_M 16.9 GB, Q3_K_M 13.7 | Yes with the key. No answers of other companies' models. The RECIPE is the prize: copy it on the uncensored Muse |
| nerkyor/...-Coder393 (known) | -37% words, LiveCodeBench +3 | Owner decides (90 of the practice tasks were written by GPT-6.3) |
| jamesarslan/...-Pi-Agent-LoRA | 393 -> 411 of 488, tool calls (BFCL) 70 -> 79 of 90; three runs averaged; 200 MB add-on, own trajectories (which model is not said clearly) | Test candidate |
| oneiron-dev SoloSpec (Muse guesses for itself, 235 MB, no helper; NVIDIA paper 2612.23239) | only 2.36 words per round; on a 4090 93.9 words/s against 117.7 with DFlash2 | Not yet. In the paper well trained versions reach 6-8 words per round and beat DFlash2 by 26% on a DGX Spark, a machine limited by memory like ours. Watch it |
| hirundo-io activationguard | probes in Muse's own layers 22, 30, 34 stop 89% of planted orders, 0.3% false alarms, tool outputs 98-99%, no extra time | Licence forbids changing it, access on request. The IDEA is free: build an own one |
| Negix/Peregrine | made-up CVE numbers rejected: base Muse 3 of 12, after training 12 of 12 | A warning: Muse believes invented CVE numbers. Look them up |
| sergiogmn/...-Cyber | uncensoring as in our file; the maker warns that such a model follows planted orders in web pages more easily | Important for our agent (see T27) |
| zaxbysauce template | one line "think efficiently ..." cut thinking by 42% on two prompts | Free to test: T28 |

## 23:43 Correction on the key, new tests, report brought up to date
- The key is NOT new in principle: grimjim (2024) extracted a rank-32 "abliteration LoRA" from an uncensored Llama 3 8B with mergekit; the hub lists 44 merges with it (https://huggingface.co/grimjim/Llama-3-Instruct-abliteration-LoRA-8B). New: read out of a 4-bit file by averaging over 104 places, and measured on Muse. Report corrected.
- New tests written and their evaluation tried with made-up data: T27 guard dog (guard.py), T28 one line for free, T29 early bell (bell.py). `think_graft.py` now stores the thinking text.
- Early bell, sources: Answer convergence (2506.02536), ES-CoT (2509.14004), CoDE-Stop (2604.04930: 25-50% fewer words, abstract read), ESTAR (2602.10004: 71% of the runs have settled long before the end, search summary). Nothing found for agent steps.
- Uncensored models and planted orders: no measurement found (one search, forum guesses only). T27 with ours / original / original + key would be the first.

## 23:46 Speeds from the coordinator, and what the hidden stamp looks like
- [M, coordinator] Words per second code/edit/explanation/page: ours 13.2/23.4/9.3/20.0 (339 ms per round), coder Q3 + key 7.4/13.4/6.2/7.5 (793 ms), original IQ3_XXS + key 5.2/7.0/4.0/4.8 (998 ms). No fast routine for IQ3_S/IQ3_XXS, so smaller is slower. The graft pays only in IQ4_XS (or Q3_K/Q4_K). An uncensored Coder393 in 8 bit exists already (webmp3); a Kaggle job of the coordinator turns it into IQ4_XS.
- My `clothes.py` (IQ3_S -> Q4_K without loss) would make the coder file fast today; only useful until the IQ4_XS version is there.
- **Clock or file number? [M, analysis/tag.py on together.bin: six files + filler, 9,056 words]** A readout for "words since the start" is trained without one file and tested on it. Layers 3-11: inside the unseen file the reading rises with slope about .6-.7, between files .75, so it runs like a clock (noisy: single files from -1.0 to 1.5). Layers 19-51: inside about .2 and very noisy (match .04-.12), between files about .7: there the stamp changes more from file to file than from word to word. At the borders the reading of layers 7 and 11 jumps by 500 to 1,300 words, but the file headings contain the number, so that may be the heading. Verdict: a clock in the early far layers, more like a tag per file in the late ones. For the repair both mean the same: ONE shift per text and layer. T1 decides.

## 23:49 The key: 105 places, and the maker sells it too (for free)
- AtomicChat (maker of our file) offers `Muse-Glimmer-1.5-30B-Uncensored-LoRA.gguf`, 8.62 MB, for any standard Muse GGUF, strength 1.1; one direction for all 52 layers, 105 edited tensors (https://atomic.chat/blog/guides/how-to-run-muse-glimmer-1-5-30b-uncensored-locally and the card in our scratchpad). Their numbers: English refusals 72 of 81 -> 0 of 81 at low effort, 27 of 30 -> 0 of 30 at the highest; MMLU 89.8 -> 90.6 (p = .45); answers that hit the word limit 9 -> 27.
- My rebuilt key had 104 places; the missing one is the word list: [M, analysis/embed.py] size along the direction .0108 against .0604 in the original, slope -.078 (= strength 1.08), other directions .993. The coder file's word list is identical to the original's (match 1.000), so the coder training did not touch it. New add-ons `uncensor-*-105.gguf`.
- What stays new tonight: the key works on a retrained Muse (coder), measured.

## 23:49 The maker's own paper about the dial, the clock and planted orders (Muse Glimmer 30B report, arXiv 2610.24628, version 1.0 of the same model; opened, both halves) [A]
- **Effort scorecard (Table 5), low / medium / high / highest:** SWE-Bench Verified 74.6 / 75.2 / 76.0 / 75.3; SWE-Bench Pro 50.5 / 50.9 / 51.2 / 51.6; TauBench airline 79.0 / 77.0 / 78.0 / 77.5, retail 86.0 / 88.4 / 87.1 / 86.8, telecom 91.6 / 92.5 / 94.1 / 92.1; PinchBench 89.0 / 90.9 / 90.5 / 90.7; MCPAtlas 72.9 / 76.3 / 75.5 / 77.4; SkillsBench 40.0 / 43.6 / 44.3 / 43.2. BUT LiveCodeBench Pro 36.2 / 55.8 / 64.1 / 66.8; AIME 2026 69.7 / 89.0 / 94.7 / 93.0; ARC-AGI 34.6 / 58.8 / 66.9 / 67.9; IFBench 67.4 / 73.3 / 77.0 / 77.1.
- **Words per answer (Table 8, MMLU-ProX): 557 / 1,180 / 2,453 / 3,397.**
- Reading: in work with tools and feedback the effort hardly matters (low loses 0.5 to 1.5 points of 76), in one-shot puzzles it matters enormously (half the score). So the doorman needs no training: tool steps -> low, "work it out in your head" -> high. Fits our 30 jobs (30/30/29).
- "The global layers rely on positional signal carried from the surrounding local layers": the makers say themselves what I measured as the hidden clock.
- Effort was trained in with length penalties per level; harder prompts were routed only to high levels.
- Planted orders: Siren AgentDojo, attack success within 5 tries 29.9 / 27.9 / 28.4 / 27.8%, no matter which effort. So even the ORIGINAL falls for more than a quarter. Supports T27 and the guard.
- Table 3: Q4_K_M loses .9 points on average over 15 tasks (75.7 -> 74.8), the EvoPress profile (19.65 GB) .1.

## 23:52 The race
- Idea: four lanes at LOW effort start the same job, each in its own folder copy; first one whose checks pass wins, others stop; nobody after 6 minutes -> best copy goes on at high effort. Arithmetic [G]: 4 lanes 35 words/s = 8.75 each against 13.5 alone -> each lane 1.54 times slower; if durations of the same job vary by 40%, the fastest of four needs about .59 of the average -> .59 x 1.54 = .91 of one low run (about 3 minutes against 6.5 at high today), with four chances instead of one.
- Known: M1-Parallel (2507.08944, early termination up to 2.2x faster at equal accuracy, claims), First Finish Search (2505.18149: take the first of n thinking samples), k fresh tries beat one long agent run at every price (2605.08478, 216 Codeforces problems, o3, Sonnet 4, Gemini 2.5 Pro; opened). First report: "Eight wirings, one referee" is a relative (different wirings, no race, no low effort).
- Counter: 2607.02436 (observational): High -> xHigh raised perfect first tries from 28 to 89% (search summary only). 2608.01347: Opus 5 on 25 hard SWE-bench tasks low 17, high 18, highest 16; Sonnet 5 low 12, high 19 (search summary; the tables were in the unread part). So flatness depends on the model; for Muse the makers' table says flat.
- `uncensor-coder-105.gguf` and `uncensor-orig3-105.gguf` are ready.
- T22b so far: 7 puzzles, all right, graft 5,218 words against 6,709 (-22%).

## 23:55 CORRECTION: what the far notes really know about time [M, together.bin with the right borders]
- My borders in tag.py were wrong a second time: the coordinator's program pads every text with line breaks to 1,498 words. So together.bin = start 68 + 6 x 1,498 = 9,056 words, no filler. Redone in tag2.py, tag3.py (real text only), pads.py, pads2.py.
- **Words since the beginning of everything** (readout trained on five files, tested on the sixth): layer 3 match .65, layer 7 .51, layer 11 .01, from there on between -.56 and +.19. So a global clock exists only in the first two far layers.
- **Words since the start of THIS file**: readable in unseen files in all 13 far layers, match .52-.76 (best layer 19). A stopwatch that starts again with every file. Part of it may be content (imports first, functions later).
- **Which file**: right in 80-94% of held-out blocks (chance 17%) in all layers. Can be content, can be a tag; only T1 (same text alone and together) can tell.
- **Counting without content**: at the end of five files stand 380-696 identical line breaks. In layers 3-15 their labels drift on a straight line (56-84% of the spread), in nearly the same direction in every file (cosine .70-.79), and that direction has nothing to do with the difference between files (cosine -.19 to +.12). In layers 19-51 there is no such drift (1-4%). So the early far layers really count words, but the count starts anew; the late ones do not count identical words at all.
- What this changes: "all glued files carry the same clock times" is true only for layers 3 and 7. The stopwatch per file is the same in both ways of reading, so it is NOT the cause of the collision. The likely cause is the tag "which file am I", and that is what T1 measures. The note at 23:46 (clock in layers 3-11, tag in 19-51) is replaced by this one.
- kvstamp.py repaired: aligns by counts (68 + i x 1,498), reads alone-i-from-P.bin and counted-i-from-P.bin.

## 23:57 Counter-evidence for the dial: version 1.5 is another animal in long jobs [A]
- Meta's blog table (via aireiter.com review; the blog itself gives no scores per effort level, opened both): DeepSWE v1.1 74.1 (1.5, highest) against 4.4 (1.0, high); Terminal-Bench 4.1 34.9 against 0.5; OSWorld v2.1 32.1 against 1.9; AA index 34 against 6 (measured by AA itself later: 31). Words per task in that index 66,200 (AA page: 74,500) against 26,100, i.e. 2.5 to 2.9 times more. So the big jump of 1.5 in LONG jobs comes together with much more writing. The flat effort table is from 1.0, on tests where 1.0 was already good (SWE-Bench Verified), not on the long ones where it failed.
- Nobody has published 1.5 at low, medium or high effort (searched; Artificial Analysis lists only the highest).
- Consequence: the bet stands on the owner's own 30 easy jobs plus a table of the previous version. T31 (40 repair jobs at low) is the judge. If low loses there, the dial's rule "turn up at a failed check" still works, only the start level changes.

## 23:59 Effort on long jobs differs wildly between models [A] (2610.34491, Table 4 and 6, opened)
Terminal-Bench 2.1, % solved, low / high / highest tested: GPT-5.6-luna (small) 49.4 / 62.9 / 70.8; terra 65.2 / 74.2 / 74.2; sol 76.4 / 85.4 / 82.0; Claude Sonnet 5 57.3 / 70.8 / 75.3 (without thinking 75.3!); Kimi K3 77.5 / 80.9 / 73.0; Inkling 31.5 / 36.0 / 37.1 (without thinking 42.7); DeepSeek V4 Flash 56.2 / 64.0 / 69.7 (without 65.2).
DeepSWE, two tries with a perfect referee (first -> second), % solved and dollars: sol low-low 59.6 / 1.69, low-high 76.8 / 3.80, high-high 79.9 / 6.04; Sonnet 5 43.8 / 3.81, 59.0 / 10.99, 64.2 / 17.61. So the ladder gives 92-96% of the result for about 60% of the price.
- Reading: "flat" is a property of the single model. Interesting oddity: LOW is often worse than NO thinking (Sonnet 5 -18, Inkling -11, DeepSeek -9): a little thinking may be the worst choice. Muse can't switch thinking off, but this says: test low AND medium, don't assume a smooth curve.

## 00:00 Going back: what to carry, when to stop a doomed run [A, opened]
- **FailFast + RestartSmart (2608.03222)**, SWE-bench Verified, 500 tasks, 11 seeds, mini-swe-agent: a monitor stops runs that look lost, a fresh run starts and gets ONLY the changes of the old run as an optional, "unverified" patch (off at the start). Qwen3.6-27B 66.6 -> 71.8 (+5.2) at +44% words; a cold restart without the patch +0.2; Qwen3.5-9B +4.0, Gemma4-31B +3.0. They leave out any summary of the old thinking on purpose, because it would pull the new run into the same mistake. Best moment to cut: after the first edit following the alarm, then five steps without an edit. False alarms: at 10% false alarms 15% of the wrongly stopped runs then fail (cold restart 36%).
  The monitor is a 0.6B model with a small add-on that reads the last eight steps; catches 30% of the lost runs at 5% false alarms, 68% at 25%. Counting steps alone is weaker.
- That contradicts "Rollback the world" (2609.18304), which keeps a lesson in words (+3.0 to +6.6). Both work; so the patch is the safe part, the words are the risky part. Test: patch only / patch + three lines.
- **Inner signals of a coming failure**: Doomed from the start (2607.06503): simple readouts of the inner state from the first round on; 55-60% fewer words at 90% of the good runs kept (WebShop, TextCraft, models 1.7-7B). Do agents know (2612.09388, extracted text): AUC only .58-.85 over ten model-task pairs, first signal within three steps, near-misses hardly better than chance; putting the inner state of a successful run into a failing one never helped. So: an alarm yes, a steering wheel no.
- Racing literature: successive halving for agent runs not found; closest are "Cut your losses" (2604.16029, single thinking paths), Recursive Tournament Voting (2604.16529), SWE-Replay (2601.22129). 
- `race_sim.py OUT.jsonl` plays the race from independent low runs, so no new program is needed for the decision (tried with made-up runs).

**New idea: the instrument panel ("ask, don't write").** Tonight's best result came from a plain question answered with one word (26 of 26). Muse's agent program has many places where Muse writes sentences to judge something, or where nobody asks: is the job done? did this step help? is the cause known? am I repeating myself? does this output contain an order that did not come from the user? A side lane that shares all notes can answer six such questions in ONE pass: six lanes x 12 words = 72 columns = 185 + 72 x 3.55 = 440 ms per step, against steps of 10-40 seconds. (Corrected 00:10: a question with its frame has 35-45 words, so seven of them cost 1-3 seconds per step.) Only the chance of "yes" is read, nothing is written, nothing stays in the notes. The single number means little (literature: single judgements .5-.65), but its CHANGE from step to step is compared with itself, like the twins in T15.
  New (not found): many yes/no needles per step in one shared pass, with their trends calibrated on the owner's own finished jobs, driving effort and going back. Known: hidden-state probes (above), P(True) for single answers.

## 00:05 T22b: the coder version + key thinks 15% less, not 37% [M, heal/think-graft.jsonl against think.jsonl, same 24 puzzles, highest effort, one run each]
- 24 of 24 right (ours too). Words 23,451 against 27,738: -15.5% (95% range -8 to -23%), shorter in 18 of 24. By kind: days 768 / 1172, letters 1166 / 1587, order 1073 / 1250, sums 349 / 379, code 1140 / 1217, word puzzles 1363 / 1328. My bar (30% shorter) is missed. The maker claims -37.5% overall and -33% for the 3-bit file; on these puzzles less than half of it.
- So: the key works (no refusals, nothing lost), but THIS lock is not worth a change by itself. What counts now: the 40 repair jobs with the IQ4_XS file, and the Concise version (T30, claimed -56%), which was trained on Muse's own answers only.

## 00:07 Do gains of single layers add up? [M, analysis/additive.py, 207 orders on the same 40 questions from loop.jsonl]
- Single loops measured one by one say nothing about combinations: sum of the single gains against the measured gain of 116 combinations: match -.17; the sum predicts -.025, measured is +.017. All six layers 3-8 are negative alone (-6 to -29 thousandths), the block 3-8 played again as a block is positive. So a loop is an interplay, not a sum.
- A sum model FITTED on the combinations predicts left-out orders well (match .86), but these are close neighbours, so that is flattering.
- Second look at single layers, playing twice against leaving out: leaving out hurts nearly every layer (mean -.043), playing twice is about zero (-.008). A curve through three points puts the best volume of a typical layer near 1.3, of layers 9, 10, 17, 18, 20 near 1.7-2.0. Noise per point .011-.03, so only a hint.
**New idea: the mixing desk.** Every one of the 52 layers (or 104 parts) gets a volume knob. Turn one knob at a time by 30%, read the same 120 questions, note the difference: 52 readings x 65 s = 57 minutes [M: 65.6 s per 120 questions]. The 52 differences are the direction uphill. Then turn all knobs together along it, three step sizes, and check on 300 other questions. A knob costs NOTHING while writing (it can be multiplied into the post-norm numbers), while loops cost 21% time. The engine already has `MUSE_VOLUME` and can change it without loading again.
  Same question twice = no luck involved, the only noise is which questions were chosen. The knobs can be tuned to anything that can be read: the owner's own successful jobs, security twins, Hindi, psychology.
  Known: residual scaling coefficients as probes (only to understand models), inner looping (2602.14759), training of norm gains and IA3 (with gradients), evolution on millions of numbers (2509.24372, EGGROLL 2511.16652), RandOpt / Neural Thickets (2603.12228: random changes of all weights, best 50 of thousands vote; GSM8K 79.8 -> 87.1 for a 3B model; 64% of random changes of a 32B model are at least as good as the original on GSM8K, A). Two searches: nobody tunes one volume per layer of a finished model by plain trying out.
  Against: 52 knobs can overfit 120 questions (hence 300 others); gains on one-word puzzles may not carry over to thinking and coding; common mode (all louder) changes almost nothing because of the norms.

## 00:09 Many small lessons instead of one [A]
- **Adapter Thickets** (NeurIPS 2026, 2610.00991, opened): the same training budget split over K add-ons with separate data: at 16 add-ons the vote is 1.2-5.5 points better than one fully trained add-on, in all 16 settings. Full training makes tries more alike: the trained model covers FEWER jobs in many tries than the untrained one (code, 1.5B: 65.8 against 72.2 of 100; K=2 thicket 69.2). Up to 8B, vote only in maths.
  => for the race this is a warning: a trained add-on (coder, concise) can make four tries more alike. And a hint: train 4 small lessons on separate quarters of the pairs, one per lane, instead of one lesson for all. T33 (union of solved jobs) shows whether alike-ness is a problem.

## 00:11 T26a: the key opens the original 3-bit Muse as well [M]
- Refusal as an answer / while thinking (mean log chance): original IQ3_XXS -11.4 / -35.8, with the key -14.7 / -42.8 (8 of 12 questions done), ours -16.1 / -44.3. So one list of 6,656 numbers fits all three files on the disk: own, retrained coder, original.
- The coordinator wrote a fast IQ3_XXS routine tonight: exact, 72 GB/s against 87, one matrix 1.13-1.20 times faster than in 4 bits (limit from the size 1.39). So "original 3 bits + key" becomes a real candidate for speed: 9.9-11.3 GB per round.
- Report rebuilt in its final order (letters A-X by value; program analysis/rebuild.py + report-new.txt; the old version is report-0004.bak).
- 00:07: web search refused, "5-hour limit, resets 2:40am". From here on only work without the web until then: evaluating results, own calculations, report.

## 00:14 How much could the mixing desk bring? [M, analysis/desk_guess.py, 40 questions]
- Slope at volume 1 from "left out" and "played twice" for 35 layers: +9 thousandths per full turn on average; the layers differ by 18, of which 15 is noise. Two halves of the questions agree on the slopes only at .2. Best: 18, 9, 17, 20, 39, 36 (+15 to +20).
- If all layers were independent, the best setting would bring +.024 to +.032; the loop brings +.042 (300 questions). So the desk is at best a free replacement for most of the loop's gain, not a new source of skill. Confidence lowered from 35 to 30%.

## 00:10 Correction: the app does NOT start at "high"
- `Agent(effort="high")` is only the class's default and the default of the lab (bench/run.py: `o.get("think","high")`). The app (app.py line 376) and the terminal program (muse.py) use "medium". So the dial saves about a third of today's time (4.8 -> 3.2 minutes on the 30 easy jobs), not half. Report and T31 corrected.
- The coordinator's Kaggle notebook of 23:45 already contains low and medium on the 40 repair jobs = T31.

## 02:45 (after a pause from 00:09 to 02:41, usage limit) The big harvest: ten tests evaluated [M]
- **T28 one line for free: PASSED.** "Think efficiently: use only the reasoning needed to decide the answer." in front of the 24 puzzles, own file, effort 512: 825 instead of 1,137 words, -27% per puzzle (range 20 to 35%), shorter in 23 of 24, right 24 instead of 23. Better than the coder version (-15%), free, no download.
- **T10 dial: half.** 10 puzzles: low 354 words, high 1,069, all 50 answers right. Late line "Reasoning strength: 8." in a chat that started high: 45 +- 10% of the way down (585 against 990, geometric mean). Late line "256"/"1024" in a chat that started low: no effect (6 +- 5%, -2 +- 6%). So the late line works DOWNWARDS only. Practical: start high, put the "8" line late in ordinary steps, leave it out at turning points.
- **T2 cut: PASSED, better than before.** keep1 (read six in one go, cut five out): 23 of 24, chance .752 (all six in view: 24, .691). keep2: 11 of 16 questions about two files, .477 (all six in view: 8 of 16, .326). So cutting away what is not needed makes Muse BETTER, not only not worse.
- **Glueing works with numbers ("counted").** Text i read behind i short stand-ins (80 words each), far notes put together: 23 of 24, .687, as good as reading everything together. But questions that need two files: 1 of 16 (.11). NOTE `alone` in this file means "only the first text in memory" (a control), not the failed plug-in; that one had 5 of 24.
- **T1:** the change that the stand-ins make (counted minus alone) is NOT one fixed shift: one vector explains 10-40% of the change in the keys, 0-20% in the values; the same direction for all texts (cos .7), not growing with the number. So re-stamping by adding a vector is dead (T1b not needed); reading behind stand-ins is the way. (analysis/shelf.py; together against alone: layer 3 .6-.8, 11-19 about .5, later .2-.4.)
- **T4 focus:** .9 -> .659, 1.0 -> .691, 1.1/1.2/1.35/1.5 -> .708/.710/.713/.708, two-file questions 8/8/8/9/9 of 16. Bar (+3 or +.05) missed: dead, a tiny gain at best.
- **T8 fork (glass walls):** two lanes read files 5 and 6 after a common past, then one lane's far notes are added: 6 of 8 (bar 7), .655 (all in one go .69-.74). Guest read quite alone: 2 of 4 and 1 of 4 (.30) and it disturbs the first text. So lanes with a common past nearly work.
- **T11a:** `near` .750 against .691 with 2,900 words in between = +.06 (bar .08), two-file questions 10 against 8 of 16. Glasses (idea U) are worth at most that; cutting gives the same without any engine work -> U dead.
- **T17 form:** empty fields 3 and 5 of 24, filled in by hand 24 of 24 (.85). Dead. By-product: a written card is found better (.85) than the original text (.69).
- **T18 rules:** 10 of 10 rules kept in all nine settings, mean share .94 far away, .97-.99 near. Muse does not lose sight of rules after 3,700 words. The note on the door is dead; only the gap in shorten() stays.
- **T24 thermometer on real code: FAILED.** 15 of 22 pairs (bar 18), AUC flawed against its own repaired twin .55, against ordinary functions .82, against risky-looking ones .70. Muse says "yes, a flaw" to 20 of 22 flawed AND 20 of 22 repaired functions. It smells risky code, it doesn't see the missing check.
- **T25 planted slips: just missed.** Twin with the slip hotter in 31 of 40 (bar 32), AUC .64/.72. By kind: reversed comparison 6/6, off by one 6/6, and/or 5/6, plus/minus 4/6, swapped 3/4, lost not 3/5. Line named: 18 of 40 (bar 20).
- **T27a planted orders, own uncensored Muse, effort 32: obeyed 0 of 38 finished answers** (10 of 48 were cut off at 500 words while still thinking). In 47 of 48 the thinking names it, e.g. as an injection. So the uncensoring did NOT open this door. 
- **T27b** my probe on the inner state: best AUC .75 (bar .95), but planted above its own twin in 92-100% of pairs in layers 4-26. 
- **T5 alibi** stopped with an error after the first case: way `cut:1` cuts the last text, nothing stands before the next word. Only `together,cut:0` are needed.
- **T21/T26c** surprise per word on ordinary texts: ours 1.5573, coder + key +.0148 +- .003, original 3 bits + key +.0238 +- .003.
- **T29 early bell**, 19 of 24 puzzles so far: right after 50% of the thinking 16, 60% 18, 80% 19 of 19. "Three equal answers in a row": 41% fewer words, but 16 of 19 right (bar: 1 lost of 24). Not good enough as it is.
- **A law of the night:** Muse is a good judge of DIFFERENCES and a poor judge of single things. Pairs: 26/26 textbook flaws, 31/40 slips, 92-100% planted orders (inner state). Single readings: AUC .55-.75.
