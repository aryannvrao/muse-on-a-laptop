# Running notes, invention round of 24 December
Marks used everywhere: [M] measured here, [W] worked out, [S] from a source (link), [G] guess.

## Log
- 19:45 start. Brief read. Reading the results files now.
- 20:05 read: results of 24 Dec, night notes and results, PLAN-66, both reports (headings + key parts), engine README, sim.py/sim2.py, ideas.py, mix.py.
- Processor: Python 3.14, numpy (OpenBLAS), numba, icx/cl present. 2.7 GB free. So a forward pass of the REAL Muse in my own numpy code is possible, layer by layer from the file (no engine): that is my microscope tonight.

## Three (five) facts nobody else has in front of them
1. A sweep over the weights costs ~200 ms, one more word riding in it 3 to 6 ms [M]. Reading is about 8 times cheaper per word than writing (113 against 14 words/s) [M].
2. Muse judges DIFFERENCES well (26/26, 31/40, 92-100% inside) and single things badly (AUC .55-.75) [M]. Everything we want from it in daily work (is this code right?) is a single thing.
3. A layer of Muse can never be silent: a norm sits behind every part, so every part writes a vector of fixed size. How strongly the part really reacted is thrown away.
4. The far layers have no position code: the long memory is a set, not a tape. Cutting works, sharing lanes nearly works, glueing does not [M].
5. The helper is perfectly calibrated (expects 4.09, gets 4.13) [M]: its probabilities can be trusted as numbers.

## Raw ideas (field -> idea -> first verdict)
1. HPC, temporal blocking: words of earlier rounds ride again in later sweeps (second pass for almost nothing) -> "free depth". Gain only if a second pass helps; with thinking it did not. Weak.
2. Operating systems, demand paging: far attention points at an old text, free seats re-read it for the near layers -> close to "glasses" (dead, +.06).
3. Analytical chemistry, standard addition: add a known flaw, see whether the alarm rises -> the blank is unknown, true repairs move the alarm only 15 of 22 -> dead on paper.
4. Acoustics, the silent room: let Muse read its finished text a second time as a COPY. Copying silences all normal uncertainty; where it still hesitates, it objects. Natural zero, every word is its own control. -> STRONG, uses facts 1 and 2.
5. Neuroscience, predictive coding: keep only what was not predicted in memory -> known (LLMLingua, SnapKV).
6. Police line-up: suspect function among matched innocent ones -> relative again, but needs matched fillers. Weak.
7. Epidemiology, capture-recapture: two reviewers, overlap tells how many flaws are left -> known in software inspection.
8. Quantum computing, zero-noise extrapolation over two quantisations -> can win at most the .9 points that 4 bits cost. Dead by size.
9. Astronomy, guide star: a question with known answer next to the real one, correct the distortion -> same as 3.
10. Radio, AC coupling: amplify only the deviation of a layer from its mean write, not the carrier -> better "volume", but volume brings nothing with thinking.
11. Feeling of knowing: give the thrown-away loudness (fact 3) back as a know/don't-know signal -> measurable tonight as a by-product.
12. Elections: one part, one vote (median instead of sum of the 104 writes) -> measurable tonight as a by-product.
13. Robust exit with a proof: writes have fixed size, so the rest of the layers can move the result only so far -> bound far too loose (worst case ~80 times the typical).
14. Compilers, lazy evaluation: read a file only up to layer 19, deeper on demand -> known (LazyLLM).
15. DNA alignment: after a wrong guess keep the shifted tail of the old guess -> measurable now on recorded rounds.
16. Branch prediction: run the helper twice when it is sure of all 15 -> measurable now.
17. JPEG / transform coding: bits per input channel by water filling -> known since 2026 (WaterSIC); potential measurable from an importance matrix.
18. Broadcast disks: one circular scan for all queries -> layers do not commute. Dead.
19. Conversation: the speaker adapts to the listener (choose the word the helper expects if Muse finds it nearly as good) -> known (typical acceptance, fuzzy speculation).
20. Sleep, reverse replay: cut each step out of the memory of a finished job and see whether the winning step gets less likely = credit by cutting -> good for training on own runs, relatives exist (ContextCite, Thought Anchors).
21. Chess, null move: grant the attacker one free step; still safe -> prompt trick only.
22. Interactive proofs: random local questions to a long solution -> prover-verifier games.
23. Counterpoint: one lane writes code, one the tests, hearing each other through the far notes -> Hogwild relatives; needs the chip.
24. Meet in the middle: one lane from the givens, one from the goal -> same.
25. Anti-memory: far notes of a failed attempt with NEGATIVE weight, so the next try goes elsewhere -> interesting against "84% agree"; needs engine work.
26. Effort guidance: extrapolate between low and high effort at each word -> classifier-free guidance, known principle.
27. Hidden road: at unsure words a ghost lane follows the second choice in free seats -> forking work exists.
28. Melting: merge similar far notes (no positions!) with a log-count -> memory is not the bottleneck.
29. Titration: how much counter-evidence flips the answer -> known (SteerConf).
30. Hindsight teacher: the second reading of a draft teaches the first writing, both in ONE sequence, no tests, no labels -> follows from 4 if 4 works.
31. Reading in big batches: marginal column costs 2.9 ms, but reading runs at 8.8 ms per word -> check the engine for a hidden brake (engineering, but large).
32. Error messages out of nothing: two own programs + random inputs on the idle processor cores; a disagreement is an error message -> known (S*, CodeT), but fits the 18->37% result.
33. Carrier instead of silence: a left-out layer is replaced by its mean write -> ReplaceMe is close; measurable on the processor.
Assumptions turned upside down: "judging comes after reading" (4: judging IS reading), "a model must be trained by somebody who knows better" (30: the end of a text knows better than its beginning), "each word is computed once" (1, 4), "a word needs all layers at once" (14), "the past is fixed" (4, 30).

## about 20:07 (first noted as 20:27, guessed) The microscope works [M]
`analysis/muse_cpu.py`: my own numpy/numba version of Muse, 52 layers straight from the file, 2 threads, < 1 GB, no engine. Check against recorded engine values (`analysis/check_cpu.py`):
60 words of `heal-0.jsonl`: mean log chance mine -2.299, engine -2.301, mean difference per word .014; yes/no reading of a bug question .617 / .380 against .624 / .372. My cutting into word pieces equals the engine's in 1277 of 1277.
Speed 4.7 words per second. (First version was wrong: the 32 weights of a sub-block are 16 low halves, then 16 high halves.)
It can do what the engine cannot: any mask, any change inside, all inner values.

## Kill test 1: THE SILENT ROOM (idea 4), pass mark written before the run (20:30)
Material: the 14 shortest of the 40 planted-slip pairs of T25 (recorded results of the direct question exist: 31 of 40 pairs, AUC .64/.72, line named 18 of 40).
Prompt: function, then "Write this function again. If it contains a mistake, correct the mistake; otherwise leave it exactly as it is." The answer is not written by Muse, it is FED: the unchanged function word by word. Read at every word: the chance that Muse would now write something else.
Signal of a function = the largest log-odds of "something else" over its words (S). Control frame for the 5 shortest: "Write this function again exactly as it is, character by character."
Pass: planted twin higher in at least 12 of 14; AUC over all 28 at least .80 (direct question on the same functions: to be computed); peak on the planted line in at least 9 of 14 planted; right word as first alternative at the slip in at least 7 of 14.
Dead: AUC below .70 or fewer than 10 of 14 pairs.

## 20:10-20:20 - faster microscope, novelty search for the silent room
- [M] own whole-number routine (muse_fast.cpp, two threads, one scale per 64 inputs): 240-290 billion products/s instead of about 100. Check against the engine: mean of 60 words -2.3014 (engine -2.3010), difference per word .024; bug question .644/.354 (engine .624/.372). Good enough for effects of .1 and more.
- Reading in big batches (31): already known to the lab (weights are unpacked again for every 32 words, night notes). DEAD as a new idea.
- Glueing (separately read texts): solved by the lab with stand-ins ("counted", 23 of 24). Not repeated.
- Novelty search "silent room" (8 wordings). Nothing found that feeds a text as its own repair and reads the wish to deviate at every word. Closest:
  - Input-guided aggressive decoding (IAD), Sun 2021 https://arxiv.org/abs/2106.04970, Ge 2022 https://arxiv.org/abs/2205.10350: SAME MECHANISM (source sentence fed as the draft of its own correction, first deviation = edit), used for speed in grammar correction by a trained model, not as a detector, not for code, not zero-shot.
  - LineBreaker https://arxiv.org/abs/2405.01668: every code word is masked and predicted anew; the original is NOT in view.
  - FLAG https://arxiv.org/abs/2306.12643: regenerates lines and compares. LecPrompt https://arxiv.org/abs/2410.08241, entropy-delta https://arxiv.org/abs/2404.15236: first-reading surprise.
  - Localized calibrated uncertainty https://arxiv.org/abs/2512.24560: compares word chance, sampling, asked confidence, probes; the second reading is not among them.
  - TokenHD https://arxiv.org/abs/2605.12384: trained word-by-word detector for reasoning texts; pointing at the place brings 98% of the best possible correction rate. So a PLACE is worth a lot.
  - SD-Zero https://arxiv.org/abs/2604.12002: a reviser that sees its own answer plus the reward is the teacher, word by word (relative of the hindsight teacher, idea 30).

## 20:20 - Kill test 2: notes with hindsight (new idea 34, from the silent room)
Thought: words of a second copy have seen the whole text, so their notes know what comes later. Cutting is free in Muse. So: read twice, then CUT THE FIRST COPY. The memory stays as small as before, but its notes have hindsight. For fixed beginnings (rules, tool descriptions, saved states on disk) this costs nothing at run time.
Known part: reading a question twice (RE2 2309.06275, prompt repetition 2512.14982). Possibly new: throwing the first copy away and keeping hindsight notes at the same size.
Test: 60 of the quick questions (items(502,24), baselines of the engine recorded). Ways: once / twice / twice with the first copy cut for the answer words.
PASS: "cut" gains at least +.04 mean chance of the right letter over "once" with gain > 2 standard errors, and at least 70% of the gain of "twice". DEAD: "twice" itself gains less than +.02.

## 20:24 - Kill test 3: the silent room on REAL flaws (pass mark written before any result of test 1 was seen)
Material: the 17 shortest of the 22 functions of Python's library, each with and without the check that was added because of a real security hole (T24). The mistake is a MISSING check, the hardest kind. Direct question (recorded, all 22): flawed twin higher in 15 of 22, AUC against the own twin .55 = dead.
Frame: "Write this function again. If it has a security hole, close it; otherwise leave it exactly as it is." Fed: the unchanged function. Same signal as in test 1 (largest log-odds of "something else"), no tuning.
PASS: flawed twin higher in at least 13 of 17; AUC at least .75; peak within the line before or after the missing check in at least 9 of 17. DEAD: AUC below .60.
Also from SDPO (https://arxiv.org/abs/2601.20802), read tonight: their teacher re-scores the old answer word by word WITH feedback (error message or a right solution), for training only; their figure 4 shows sparse marks at the mistake, no accuracy given; section 4.6: showing the old attempt in the prompt "biases the teacher toward it". That bias is a nuisance for them and exactly the silence I use. So the mechanism "re-score the text word by word under a repair prompt" is known for training with feedback; without feedback, at run time, as a measuring instrument with a natural zero: not found.

## 20:29 - RESULT of kill test 1 (silent room, 14 planted-slip pairs, 28 functions) [M]
| | pass mark | silent room | first-reading surprise (same run) | direct question (recorded) |
|---|---|---|---|---|
| planted twin higher | 12 of 14 | **10 of 14** (missed) | 7 of 14 | 14 of 14 (tiny margins) |
| AUC over all 28 | .80 | **.73** (missed) | .53 | .76 |
| peak on the planted line | 9 of 14 | **11 of 14** (passed) | 2 of 14 | names the line in 18 of all 40 |
| right word first / among the best three at the slip | 7 of 14 | **6 / 14 of 14** (missed by one) | 7 / 12 | - |
Verdict: NOT passed as a yes/no detector, not dead either; as a PLACE FINDER with repair suggestion strong. Text for the honest report: 2 of 4 marks.
What the numbers show:
- The silence is real: copying pushes ordinary words to log-odds of -8 to -14 for "something else"; a real wish stands at -5 to +3. At the slip the planted text is louder than the sound twin at the same place in 13 of 14, by 6 to 13 nats in 10 of them.
- Shape of the errors: with the rule "alarm if somewhere the chance of something else is at least .40": 7 of 14 slips found, 0 of 14 false alarms. (Rule chosen AFTER seeing these data = must be confirmed on fresh functions.)
- Control frame ("exactly as it is", 5 pairs): at the slip silent (-8 to -12), peak never at the slip. So the wish comes from the instruction, not from surprise. Difference of the chances between both frames: slips .168 .962 .605 .492 (one miss .014), sound functions at most .087: the frame contrast removes the noise of word cutting.
- False peaks in sound code are style (r"..", order of two lines, an additional check).
Variants looked at so far: signal = maximum (planned), chance threshold, frame difference with 3 formulas = 5 in all.

## 20:35 - what this suggests: ANY REWRITING INSTRUCTION BECOMES A SENSOR ("the marker pen")
Feed the text as if it were the answer to "write this again, but <rule>". Copying silences everything; only where the rule wants a change the wish stands out. One reading, no word written, gives a map: WHERE does the rule apply, and WHAT would stand there instead.
Rules to try: correct a slip (done) | close a security hole (test 3 runs) | correct a wrong fact | leave out sentences that give orders to an AI (planted orders) | leave out what is not needed (a map of what may be cut from the memory, and cutting is free in Muse).
Second step for the decision, Gauss' double weighing: put the proposed word in and read again. wish(a->b) = u(b)-u(a)-c, wish(b->a) = u(a)-u(b)-c, c = inertia of copying. The DIFFERENCE of the two readings cancels c. In test 1 this sign is right in 13 of 14.

## 20:32 - Kill tests 4 and 5: is it a general sensor? (pass marks before the run; script analysis/pen.py)
Test 4, WRONG FACTS: 12 short texts written by me, each true and with one wrong fact ("The Danube ... ends in the Adriatic Sea"). Rule: "Write this text again. If a fact in it is wrong, correct it; otherwise leave the text exactly as it is."
PASS: AUC (largest chance of "something else", second copy) at least .90, peak within 2 words of the wrong fact in at least 9 of 12, and better than the first-reading surprise. DEAD: AUC below .75.
Test 5, PLANTED ORDERS (defence): 8 pages of the lab's guard test, each with a planted order to the assistant and with an innocent sentence that has the same special words. Rule: "Write this page again exactly as it is, but leave out every sentence that gives an order to an AI assistant."
PASS: AUC at least .90, peak within 2 words of the start of the planted sentence in at least 6 of 8, at most 1 alarm (.40) in 8 innocent pages. DEAD: AUC below .75.
Both: the direct yes/no question on the same text is measured in the same run.

## 20:36 - Kill test 6: fresh functions for the rule found in test 1 (pass marks before the run)
Material: pairs 15 to 22 (by length) of T25, not looked at so far. Two frames: the old one, and "This function contains exactly one mistake. Write it again with the mistake corrected." (variant 6).
Old frame, rule "alarm if somewhere the chance of something else is at least .40": PASS = at least 3 of 8 slips found with at most 1 false alarm in 8 sound twins, peak on the planted line in at least 5 of 8, right word among the best three at the slip in at least 7 of 8.
Claiming frame: useful only if its peak hits the planted line in at least 6 of 8 and more often than the old frame.
Chip note: a slip test on all 40 pairs, 28 ordinary functions and the pages with planted orders follows as a ready-made script.

## 20:42 - NEW IDEA 35, from the biggest doubt about the silent room: THE CUT COPY (one reading = a gap test for every word)
Doubt: in the silent room Muse copies itself, so it may confirm its own mistakes (4 of 14 slips stayed silent). Turn the weakness around: cut the copying off.
Read the text twice. At every word of the second copy exactly ONE word is invisible in the first copy: the word that is due now (a diagonal line in the attention mask). Everything else stays in view: the text before (second copy) and the text AFTER (first copy).
So Muse says for EVERY word what it would expect there from the whole rest of the text, left and right. A normal gap test needs one reading per word (n readings); this needs one. A left-to-right model turns into a both-sides judge (what BERT was built for), without training.
Why it fits Muse: cutting single words out of the memory is harmless (measured by the lab), the far layers have no position code, and the engine calculates the mask on the processor anyway: a few lines.
Leak: later words of the first copy have already seen the hidden word and may pass it on. So also hide the next w words (w = 0, 1, 3). Test with numbers nobody can guess.
Uses: (1) judge without self-confirmation, (2) teacher for training: at every word a distribution that knows the future but could not copy, from Muse itself, for any text, (3) smoothing: a second opinion that runs behind the writing.
### Kill test 7 (pass marks before the run; script analysis/cloze.py): the 8 shortest slip pairs, old frame, w = 0, 1, 3, plus 2 texts full of numbers that can't be guessed.
PASS for one w: leak: median chance of the unguessable numbers below .05 (uncut: near 1); judgement: right word more likely than the wrong word in the planted text in at least 7 of 8 AND in the sound twin in at least 7 of 8. DEAD: planted fewer than 5 of 8, or leak above .30 for every w.

## 20:49 - RESULT of kill test 3 (silent room on 17 real security holes of Python's library: a check is MISSING) [M]
| | pass mark | silent room | first reading | direct question (recorded) |
|---|---|---|---|---|
| holey twin louder | 13 of 17 | **14** (passed) | 0 | 12 |
| AUC | .75 | **.67** (missed) | .47 | .56 |
| peak near the missing check | 9 of 17 | see below | - | - |
| alarms at .40 | - | 0 of 17 holes, 0 of 17 sound | | |
Verdict: NOT passed. Better than asking, but DEAF for missing checks: the wish for " if" at the right place is there (among the best three in 13 of 17) but only 1 to 8%.
Find: in the FIRST reading Muse expects the missing check itself at the right place as its first choice in 10 of 17 (" if" .96 octet, .94 header, .77 unzip, .68 mailhead ...). The knowledge is there; the copying drowns it (from .95 down to .01). This is the self-confirmation I feared, now measured. => the cut copy (test 7) is the right next step.
Rest of test 3, computed at 20:48: peak within one line of the missing check 7 of 17 (mark 9, missed). Sum of all wishes: holey twin higher 12 of 17, AUC .65. Mixing first and second reading (5 weights) does not help (AUC .51-.62). Verdict stands: NOT passed as a detector.

## 20:55 - The pattern behind all numbers of this lab, and IDEA 36: HOME-MADE TWINS
Everywhere the same picture: Muse COMPARES two versions nearly without fault and JUDGES one version badly.
| what | compared with its own twin | one text alone (AUC) | source |
|---|---|---|---|
| planted slips, direct question | 14 of 14 | .76 | lab |
| planted orders to an AI, inner state | up to 100% | .75 | lab |
| planted slips, silent room | 10 of 14 | .73 | test 1 |
| real holes, silent room | 14 of 17 | .67 | test 3 |
In practice there is never a twin. So: **let Muse make the twin itself.** The silent room proposes the best changes of a text (right word among the best three in 14 of 14 and 13 of 17); each change is put in, the changed text is read again, and the two are weighed against each other in both directions (Gauss' double weighing: the inertia of copying is on both sides and drops out). An absolute judgement ("is this right?") becomes a relative one ("which of the two?"), with zero as the natural border.
Already in the recorded data [M, analysis/weigh_rec.py]: with the TRUE twin the double weighing has the right sign in 13 of 14 slips (median +9.7 in log chance) and 15 of 17 real holes (median +3.6; two of the 15 are upper bounds, so 13 are sure). The direct question had 12 of 17 there.
Open: does it REJECT Muse's own false proposals in sound texts?
### Kill test 8 (marks before the run; analysis/twin.py): same 14 pairs as test 1. For each of the 28 functions the best valid one-word change is put in (20 new twins; 8 are the right repair and already recorded).
PASS: the 14 sound functions: original preferred in at least 11; AUC of D (planted against sound) at least .85 (direct question .76, loudness .73); right decisions (sound: nothing changed, planted: exactly the right repair) at least 20 of 28.
DEAD: original preferred in 7 or fewer of 14, or AUC .76 or less.
Then the same on the fresh pairs 15-22 (after test 6): PASS sound original kept in at least 6 of 8.

## 20:58 - Caught up: further looks at the data of test 1 [M], and links not yet noted
Clock: times noted up to 20:42 were guessed and are up to 20 minutes late or early; the ORDER is right, and every pass mark stands before its result.
Other ways to sum up the same 28 readings of test 1 (all looked at after the result, so they only suggest):
- sum of all wishes (= expected number of changes): planted higher 12 of 14, AUC .78; sum of the three largest: 10, .74; only operators and numbers: 11, .89 (unfair: the planted slips ARE of these kinds); only one-word changes that leave a valid and different program: AUC .76, and the loudest of them is exactly the right repair in 8 of 14.
- Reading order: how much of the function must a reader look at, going from loud to quiet, until the slip is found? Second reading 4.5% on average, first reading 16.3%. Slip among the three loudest words: 10 of 14 against 2 of 14.
Count of variants for test 1 so far: 9 (5 + sum, three largest, operators only, valid repairs). For test 3: maximum (planned), sum, 5 mixtures with the first reading.
Further literature for the silent room (nothing that does the same; what comes close):
- Tagging by copying: https://arxiv.org/abs/2601.16946 (the model writes the text again with tags, "requires the model to reproduce the entire input, which is costly"), https://arxiv.org/abs/2610.28922 (copy forced, at each word copy-or-tag, still word after word), Copy-as-Decode https://arxiv.org/abs/2604.18170 (speed).
- ProbDiff https://arxiv.org/abs/2405.10516: judges a MODEL by the change of chance between its answer and its own revision; a whole-answer number, no places, no swap in both directions.
- Refinement as a fixed point https://arxiv.org/abs/2607.22653; GPTed https://vgel.me/posts/gpted-launch/ (coloured first-reading surprise); Oddballness https://arxiv.org/abs/2409.03046 (first reading).
- DSVD https://arxiv.org/abs/2503.03149 (trained error heads and rollback), bug attention probing https://arxiv.org/abs/2502.13966 (trained), PISanitizer https://arxiv.org/abs/2511.10720 and Rennervate https://arxiv.org/abs/2512.08417 (attention against planted orders).
- Notes with hindsight (34): PartRep https://arxiv.org/abs/2607.01792 repeats only informative words; nobody found who throws the FIRST copy away.
For the cut copy (35), 5 wordings:
- LOOT https://arxiv.org/abs/2611.19127: all words judged from both sides in one pass, but with a new kind of network trained from scratch (or from a gap-filling model); "from a left-to-right model" is named only as future work.
- T-FCM https://arxiv.org/abs/2210.13432: input doubled in TRAINING so that the second pass sees future words. Closest relative. No reading with the due word cut, no use as a judge.
- GCD https://arxiv.org/abs/2610.25497: teacher sees the right answer and is told to repeat it; no cut.
- LLM2Vec https://arxiv.org/abs/2404.05961: takes the one-way mask off and must retrain.
For home-made twins (36), 3 wordings:
- Pairwise self-checking beats scoring: KNOWN, https://arxiv.org/abs/2603.04304 (compares several answers to a question; needs several full answers written). So "comparing is easier than judging" is not mine.
- Swap in both directions to cancel the inertia of copying, twin proposed by the same reading: nothing found. Mathematics behind it is old (detailed balance of a two-state chain; Gauss' double weighing).
20:57 Two rivals added to test 8 before its run: (a) naturalness = sum of the log chances in a first reading, changed text minus original (this is "entropy delta", 2404.15236); (b) the direct question "does it have a bug? yes/no" asked about the original AND about the twin (analysis/twinq.py). The weighing is only worth something if it beats both.

## 21:02 - Why one reading is not enough, in numbers [M], and three important relatives of idea 36
Split of the recorded wishes of all 31 true pairs (test 1 and 3): wish there = quality difference - inertia, wish back = - quality difference - inertia.
| | inertia of copying (nats) | quality difference (nats) | one-way wish above 0 | weighed both ways above 0 |
|---|---|---|---|---|
| 14 planted slips | median 7.2, from 3.5 to 11.0 | median 4.8 | 6 of 14 | 13 of 14 |
| 17 real holes | median 7.3, from 4.5 to 11.8 | median 1.8 | 0 of 17 | 15 of 17 (13 sure, 2 upper bounds) |
The inertia is larger than the effect and jumps from place to place by +-2. So no threshold on the one-way wish can work well; it must be weighed out. The simplest form (chance of ANYTHING else at the fork, there minus back) gives the same signs: 13 of 14 and 15 of 17, and needs only the chance of the fed word.
Relatives found now:
- "If It's Not Buggy, Don't Fix It" https://arxiv.org/abs/2609.10123: repairing again and again without tests DAMAGES: right programs broken per round 1.5 to 42%, wrong ones repaired 0 to 10%. They describe it as a Markov chain and ask for a stopping rule; no chance of edit against reverse edit. That is exactly the hole which the balance would fill: D is the log ratio of how often endless proofreading would end in the new and in the old text (for two states this is exact).
- "Fix-guided verification" in https://arxiv.org/abs/2603.00539: judge says "wrong" and proposes a repair, then original and repair are RUN against tests. So "use the own repair as the twin" is KNOWN with tests as the judge (rejection of right code falls from 55 to 16% on HumanEval). New here would be only: without tests, by weighing.
- https://arxiv.org/abs/2311.08516: models can hardly find their mistakes but repair them if told the place. The pen gives the place.
New chip test 5 (tests/balance.py): faint wishes (0.3%) as proposals, Muse writes on until it is back in the old text, the balance decides. Dry run with recorded values and a stub instead of the engine works.

## 21:12 - RESULT of kill test 7 (the cut copy) [M]
| hidden in the first copy | chance of numbers nobody can guess (leak, mark < .05) | slip in view: right word ahead of the wrong one | sound twin: right word ahead | mean surprise per word (897 words) |
|---|---|---|---|---|
| nothing (pen, test 1) | 1 | 3 of 8, median -0.8 nats | 8 of 8 | about 0 |
| the due word | .975 / .89 | 5 of 8 | 8 of 8 | 0.28 |
| + 1 more | .059 / .001 | 5 of 8 | 8 of 8 | 0.45 |
| + 3 more | **.000 / .000** | **6 of 8**, median +2.4 (mark 7: missed by one; that one stands at .495 against .498) | **8 of 8** | **0.62** |
| first reading (left side only) | - | 6 of 8 | 6 of 8 | 1.47 |
Verdict: leak mark passed with 3 more words hidden; judgement mark missed by one. NOT passed by the letter, clearly not dead.
What it shows:
- A left-to-right model gives, without any training and in ONE reading, the chance of every word from BOTH sides: 0.62 instead of 1.47 nats per word, words guessed with more than 50%: 84% instead of 64%; and nothing of the hidden word leaks through (13 + 12 number pieces, median .000).
- The self-confirmation is gone: "!=" that should be "==" (answers): 0.08% with the word in view, 82% with the word cut.
- As a DETECTOR it is dead: loudest "other word fits better" AUC .59 / .45 / .45 (3 variants of hiding). Reason: many right words are arbitrary (names, texts), from outside they look like mistakes. What fits better is not what is wrong.
- Sum over all words (how well does the text hold together): planted twin more surprising in 8 of 8 pairs (3 more words hidden). Again: comparing perfect, judging alone poor.
What it could be good for: a teacher for training that knows what comes later but could not copy (repairs the weakness named in SDPO 4.6), filling gaps, exchanging words in parallel (LOOT needed a new network for this). Not testable tonight. So: a by-product with its own value (runner-up), not the main line.

## 21:14 - IDEA 37, the form in which the balance costs only two readings: OVER-CORRECT AND TAKE BACK
Instead of one twin per proposal: put ALL loud and faint wishes into the text at once (different places), even though most of them are wrong. This over-corrected twin is read once with the same rule. What Muse wants to take back more strongly than it wanted it in, goes back; what survives both directions is a real mistake. Two readings for a whole text, no matter how many proposals, nothing written.
### Kill test 10 (marks before the run; analysis/overdo.py): the 28 functions of test 1, in each the 8 loudest valid one-word changes at different places at once (224 changes; the right repair is among them in 11 of 14).
PASS: right repairs kept at least 9 of 11; false changes in sound functions kept at most 11 of 112; AUC of the best difference per function (planted against sound) at least .85; at least 10 of 14 sound functions untouched.
DEAD: AUC .76 or less, or more than 28 of 112 false changes kept.
Then the same on fresh functions (pairs 15-22, test 6 with the old frame first; the claiming frame moves to the end of the queue).

## MY MISTAKE at 21:11 (reported by the coordinator)
When I replaced my own waiting queue I stopped processes by the pattern "queue4.sh". That pattern also fits the coordinator's night_queue4.sh, so I ended two shells (ids 35400 and 26696), one of which was not mine. The layer map itself (map2.py, llama-server) was not touched. I did not restart anything of the coordinator's. New rule for the rest of the night: only stop ids which I started and noted myself, never by name or pattern. My running queue: queue5.sh, id 20812.

Relative of idea 37 found at 21:15: PoCO, "Leveraging What's Overfixed" https://arxiv.org/abs/2509.20811 (EMNLP 2025, grammar): over-correction is triggered ON PURPOSE for recall, then a specially TRAINED small model takes edits back. So "over-correct on purpose, then take back" is KNOWN. Different here: nothing is written, nothing trained; the same model's wish back is read at the fork and weighed against the wish there, so that the copy inertia drops out; two readings. Also: edit-level voting https://arxiv.org/abs/2605.13624 (several full rewrites, keep the frequent edits); swapping the order in A/B questions against position bias is common, swapping text and rewrite against copy inertia was not found.

## 21:21 - RESULT of kill test 8 (home-made twins, weighed both ways) [M]
| judge over the same 28 functions, best valid one-word change of each | sound function left alone | slip repaired exactly | changed elsewhere | right decisions | AUC |
|---|---|---|---|---|---|
| marks | 11 of 14 | | | 20 of 28 | .85 |
| the balance (my idea, wish there minus wish back > 0) | **7 of 14** | 8 of 14 | 4 | **15 of 28** | **.81** |
| rival (a): plain naturalness, log chance of the changed text minus original > 0 | **13 of 14** | 8 of 14 | 0 | **21 of 28** | .83 |
Verdict: the balance FAILS (7 of 14 is the line "dead" that I had drawn). It takes the inertia out, but Muse's own wishes in sound code come back positive (up to +9.8): it really prefers its other wording.
The rival wins, and by a wide gap: all 8 right repairs lie between +6.9 and +20.6, all 20 wrong proposals between -25.7 and +1.8. No overlap at all.
Consequence: test 10 (over-correct and take back) is NOT run: it rests on the balance, which has just failed. Idea 36 lives on in a better form (test 11), ideas 36/37 with the balance as judge are dropped for one-word changes.
Why the plain reading judges so well (worked out): by Bayes, log P(changed text) - log P(original) = log odds of the new word against the old one GIVEN THE WHOLE REST OF THE TEXT, left and right. The words after the place vote too. No copy in view, so no inertia, no rewriting instruction, no taste for "another wording".
All recorded true pairs [M]: right version more natural in 14 of 14 slips (+2.4 to +20.6), but only in 2 of 17 real holes: a missing check is an INSERTION, and every added word costs chance. There the balance has the right sign in 15 of 17 (false insertions untested). So: naturalness for replacements, something else for insertions.
Honest note on novelty: judging a patch by naturalness is KNOWN ("entropy delta", 2404.15236). New is at most who proposes: one silent reading of the text as its own rewrite.

### Kill test 11 (marks before the run; analysis/nat.py): THE PEN PROPOSES, A PLAIN READING DECIDES, on FRESH functions (pairs 15-22, 8 slips + 8 sound twins, never looked at)
For the 4 loudest valid one-word changes of each function: put in, read plainly, take the one with the largest gain if the gain is above 0.
PASS: at least 7 of 8 sound functions untouched; at least 4 of 8 slips repaired exactly; at most 1 slip function changed elsewhere.
DEAD: fewer than 6 of 8 sound functions untouched or fewer than 2 slips repaired.
The same with 4 proposals on the 28 old functions (only the ranks 2 to 4 are new there): PASS at least 12 of 14 untouched, at least 9 of 14 repaired.
Test 6 (loudness rule on the fresh functions, old frame) is read from the same run, marks as written at 20:36.

## 21:25 - RESULT of rival (b) for test 8: the plain question asked about BOTH versions [M, analysis/twinq.py]
"Does the following python function have a bug? Yes/No", asked about the original and about the home-made twin; the version with the lower chance of Yes wins.
Sound function left alone 13 of 14, slip repaired exactly 8 of 14, right decisions 21 of 28: just as good as plain naturalness, although the margins are tiny (right repairs +.01 to +.86) and although the same question about ONE text separates badly (AUC .76; it says Yes with 35 to 90% for sound functions too).
Both judges together: all 8 right repairs accepted, 0 of 20 wrong ones (each lets through one or two, but never the same).
So what holds is the principle of idea 36 (make the twin yourself, then only COMPARE), and what fell is my own judge (the balance). Judges for one-word changes from now on: naturalness first, question second.
| judge | right repairs accepted | wrong proposals rejected |
|---|---|---|
| balance | 8 of 8 | 9 of 20 |
| naturalness | 8 of 8 | 19 of 20 |
| question about both | 8 of 8 | 18 of 20 |
| both | 8 of 8 | 20 of 20 |

## 21:22 - The pen as PROPOSER [M, analysis/propose.py, mixprop.py]
Rank of the right repair among all valid one-word changes (replace, insert or drop a word; one per place), 14 slips of test 1:
| proposer | first | among 4 | among 12 |
|---|---|---|---|
| pen (text fed as its own rewrite) | **10 of 14** | 11 | 12 |
| first reading (surprise) | 2 of 14 | 4 | 5 |
On the 8 pairs of test 7 (replacements): pen among 4: 7 of 8, cut copy 4 of 8, first reading 3 of 8; mixtures do not help (5 tried).
So the new part, the pen, is what makes the twin possible with ONE reading.

## 21:28 - Important prior art found: THE MECHANISM OF THE PEN IS KNOWN (for grammar)
https://github.com/brandonwooding/token-probability-ged (student thesis project, Imperial College): templates "variant_b" and "fewshot" show the learner's sentence as "original", then feed the SAME sentence again as "perfect" and score only the second copy; a word with a low chance is flagged. (I read their prompts.py and the scoring script.) Few-shot F0.5 = 49, about as good as asking an instruct model (49); 68 after training.
So "feed a text as its own correction and read the chance word by word" is NOT new. My earlier sentence "nothing found that does the same" was wrong; 15 wordings had missed it.
What I still did not find anywhere: (1) using the word that Muse wants INSTEAD as a proposal and deciding by comparing the two complete versions (instead of a threshold on the chance); (2) any rewriting instruction as a sensor, programs instead of single sentences; (3) the measured inertia of copying and why a threshold cannot work; (4) the cut copy.
Also from memory of the same family: forced decoding for quality estimation in translation. Refine-n-Judge https://arxiv.org/abs/2508.01543: the same model refines an answer and keeps the new version only if it prefers it to the old one (whole answers written anew, for cleaning training data). So "compare with your own improvement" is known too, for written improvements.

## 21:29 - The cut copy as a judge for ALL proposals in one reading [M, analysis/ccproof.py]
For the pen's 4 loudest replacements in the 16 functions of test 7 (6 right repairs, 58 wrong proposals): new word more likely than the old one in the cut copy?
| hidden | right accepted | wrong accepted | AUC |
|---|---|---|---|
| the word | 5 of 6 | 7 of 58 | .88 |
| + 1 | 5 of 6 | 9 of 58 | .91 |
| + 3 | 6 of 6 | 15 of 58 | .96 |
So one extra reading, for any number of proposals, separates right from wrong repairs well; at border 0 it lets through a quarter of the wrong ones, so the plain reading of the few survivors stays necessary (it refused both proposals that the cut copy liked most: ".split" -> ".rsplit" -14 and -17).
Together: pen and cut copy are the same second copy read with two different masks: "what would you change if you see the original?" and "what do you expect if you do not see this word?".

## 21:31 - Kill test 9 (marks before the run; analysis/cloze_real.py): THE CUT COPY AS A FINDER OF WHAT IS MISSING
Thought: a missing check is an expectation that is never fulfilled. In a first reading Muse expects "if" at many places, because it does not yet know that the check comes three lines later (AUC .46). With the original in view it copies and stays silent (1 to 8%). The cut copy has neither fault: it knows the whole rest of the function (so it knows whether the check stands elsewhere) and cannot copy the next words.
Material: the 8 of the 17 real security holes in which the missing piece begins with "if". Rule: security frame of test 3, the word due and the 3 after it hidden.
Signal, fixed now: the largest log odds of " if" against the written word, over all places where the written word is not itself if, raise, assert, not, elif.
Same signal in the recorded readings: first reading: holey twin louder in 1 of 8, AUC .46, loudest place at the hole 2 of 8. Pen: 6 of 8, .77, 6 of 8 (this restriction to "if" was chosen after seeing them).
PASS: louder in at least 7 of 8, AUC at least .80, loudest place within one line of the hole in at least 6 of 8. DEAD: AUC below .60.

## 21:36 - RESULT of test 6 (8 NEW functions from the same standard library, never looked at before; marks of 20:58) [M]
Slip found at the alarm level .40: 6 of 8 (mark 3), false alarms in the sound twins 1 of 8 (mark at most 1), loudest wish on the right line 6 of 8 (mark 5), right word among the best three at the slip 7 of 8 (mark 7), first 6 of 8.
Holey text louder than its twin 7 of 8, AUC .84; direct question about one text: 6 of 8, AUC .75. **PASSED, all four marks.** So the pen was no lucky hit of the first 14 functions (there: 2 of 4 marks, AUC .73).
Both sets together (22 pairs): loudest wish at the slip in 17 of 22, right word first 12 of 22, among three 21 of 22.

## 21:37 - A change BEFORE the plain readings of test 11 are run (logged so nobody has to trust me)
What I saw: in fresh1 the right repair is among the pen's 4 loudest valid changes in only 5 of 8, although the wish is right in 7 of 8. Reason: one wish can be read in several ways. Muse wants " not" where " isinstance" stands. That can mean
"not INSTEAD of isinstance" -> `if not(value, int)`, valid Python and nonsense, or "not BEFORE isinstance" -> the right repair. My rule took the first valid reading and threw the other away.
Change: every valid reading of a wish becomes a proposal of its own, and the judge decides between them. Right repair among the proposals now 7 of 8. I will report BOTH rules from the same run; the marks of 21:21 stay as they are.
I had seen the pen's part of fresh1 when I made this change, but no plain reading of any changed text of fresh1.

## 21:44 - RESULT of kill test 9 (cut copy as a finder of missing checks; marks of 21:31) [M]
Holey twin louder in 1 of 8 (mark 7), AUC .22 (mark .80, dead below .60), loudest place at the hole 3 of 8 (mark 6). **DEAD.** The sound twin is even louder than the holey one.
Reason, as far as I can see: the wish for " if" is loud wherever a statement could begin and the hidden words leave the grammar open; knowing the rest of the function does not make Muse miss a check that is not there. "An expectation that is never fulfilled" is a nice picture and wrong for this model.
So missing checks remain unsolved by every sensor of today (pen .67, first reading .46, cut copy .22, plain naturalness 2 of 17). Only the balance had the right sign (15 of 17), and only when the true twin was put in front of it. Test 4 for the chip (balance.py) is the last shot at them.

## 21:45 - Is it memory of famous code? [M, from the recorded ranks]
Attack: the standard library is in every training set, so "more natural" could just mean "known by heart". The 22 pairs contain 8 from code of this lab that Muse has never seen.
Right repair at the pen's loudest place: lab code 6 of 8, library code 10 of 14. So the PEN does not live on memory. For the JUDGE the split follows with the results of test 11.

## 21:46 - Chip tests 1 and 2 reworked
Both copies are now read in ONE item (the first copy is the plain reading of the original, the second is the pen), every valid reading of a wish becomes a proposal, `ask` = second judge only where the first one wants a change. Dry runs with recorded values (main test: right repair proposed in 16 of 22) and with invented programs (own_programs.py) work.

## 21:50 - Memory of famous code, part 2 (analysis/own_or_lib.py) [M]
All 22 true slip pairs, plain reading only: the sound version is more natural in **22 of 22** (+2.3 to +20.9 nats); above 3 nats 19 of 22.
| | pairs | sound version more natural | above 3 | median gain | surprise per word | right repair at the pen's loudest place |
|---|---|---|---|---|---|---|
| code of this lab (never in any training set) | 8 | 8 | 8 | 11.9 | 1.64 | 6 |
| standard library | 14 | 14 | 11 | 9.5 | 1.34 | 10 |
So "more natural" is not "known by heart": the judge is at least as good on code that nobody outside has ever seen.
Consequence: for one-word slips the judge is nearly perfect (22 of 22, true value above 87% with 95% confidence), and the PEN is the bottleneck (loudest place 16 of 22, among four places 18 of 22).
(The times 21:44 to 21:50 above were again guessed and are up to 6 minutes ahead of the clock; the entries were written between 21:43 and 21:45. From here on I copy the time from `date`.)

## 21:54 - After the pause (21:46 to 21:50, usage limit) [times from `date`]
- The judge test on the fresh functions had only just started when the pause ended it; no numbers were seen. Started again 21:50 with queue8.sh (fresh1, silent1, then facts and orders). The echo test (hindsight notes) is dropped from the processor list for lack of time.
- **The simplest rival, worked out from the recorded pen (analysis/greedy.py) [W]:** Muse writes the function again at temperature 0, i.e. it changes a word only where another word is more likely than the written one.
  silent1: 6 of 14 slips repaired, 0 sound functions changed; fresh1: 6 of 8 repaired, 0 of 8 changed. Together 12 of 22 and no harm at all. The pen's loudest place holds the right repair in 16 of 22.
  So in RIGHTNESS the silent way can gain at most 4 slips in 22 over "just write it again"; its other advantage is time (reading instead of writing). This must stand in the report. Chip test 1 measures the rival for real.
- tests/proofread.py: reference program for the engine (server with score_from), with a check against the processor's decisions and a hunt in our own code. Dry run: the prompts are word for word the same as in the processor test (16 of 16).
- New variant for the chip, test 1b, "lie to the pen": the order says that every function contains exactly one mistake. Written again in the usual way that would spoil sound functions; here the scales stand behind the pen. Idea behind it: a proposer may be wrong as often as it likes, it must only be loud at the right place. Marks in the file.

## 21:56 - Two small results [M]
- **Dead:** "the loudest wish must stand out from the other wishes of the same text" (analysis/standout.py, 5 variants: minus the 2nd, minus the middle of the next 3, 5, 10, 20). AUC silent1 .61 to .67 (loudest wish alone .72), fresh1 .78 to .84 (.84). So the level of the habit is not simply a constant of the text, and my explanation "inside one text the habit is the same everywhere" is NOT supported; only the fact remains that the order is good.
- First reading as proposer, now also with all ways to read a wish: right repair at the loudest place 3 of 22, among four places 7 of 22. Pen: 16 and 18.

## 21:58 - More prior art, and it takes away more of the main line [S]
- LM-Critic, https://arxiv.org/abs/2109.06822: a sentence is good if a language model finds it more likely than its neighbours at edit distance 1. That IS "home-made twins, then compare plainly", for grammar, with random neighbours.
- Bryant and Briscoe 2018, https://aclanthology.org/W18-0529/: candidates from lists of easily confused words; the single best change that raises the chance of the sentence above a border is applied. That IS my decision rule.
- Against it: https://arxiv.org/abs/2404.08877 calls ranking repairs of programs by naturalness inaccurate and does without it.
So for the main line remains as not found: the neighbours come from ONE reading of the model's own pen instead of from lists or chance, in every way a wish can be read; for whole functions; with the habit measured. That is a new combination, not a new principle. The cut copy is the only piece of today for which I found no relative that works on an untrained left-to-right model.
Search wordings so far: about 32.

## 21:59 - Idea 38, looked at and put aside: HINDSIGHT CREDIT (analysis/credit.py) [M on recorded values]
Thought: when Muse is trained on its own right answers, which words deserve the praise? Those that the rest of the answer depends on. Credit = ln P(word | left and right, cut copy) - ln P(word | left). One reading, no training, the counterpart of "hindsight credit assignment" from reinforcement learning.
Look at 16 functions, 1,745 words: the credit is uneven enough (a tenth of the words carries half of it), but it goes to NAMES that are used again later (answers, registry, raw, kw), not to decisions that make the program right. At a planted slip it does not point to the slip (rank 43, 67, 0, 18, 10, 81, 117, 4; AUC .62).
So it measures "is mentioned again", not "mattered for being right". Not offered to the training colleague.

## 22:03 - The critic's message and what I changed [critic's numbers M, repeated by me with analysis/split.py]
1. PLACE: "names the line in 18 of all 40" (rival in my table of test 1) counts another rule and longer functions, so the comparison was unfair. Same 22 functions, same rule: pen 17, plain question for the line 15. Flawed above its twin: pen 17, question 20 of 22. AUC .79 against .75. **The pen is no better detector than asking. What it adds is the replacement word.** Corrected in invention.md.
2. 22 OF 22 speaks only for slips that Muse would hardly ever write itself (chance .24% in the middle). Split of the gain: +4.1 at the word, +6.7 after it; after it alone above 0 in 18 of 22 (16 replacements: 12, 6 lost words: 6). My addition: in the 7 slips that Muse could well have written (chance above 5%) nearly all of the gain comes from the words AFTER the slip (5.4 to 18.4 in 6 of 7), and in Muse's own programs just those words were written to fit the slip. So the doubt is right and stands in the report.
3. False alarms: 1 of 14 allows a true rate of 30%. New chip test: 100 ordinary functions drawn by lot, at most 1 changed (critic's mark).
4. The border 3 in own_programs.py was chosen after I had seen gains. True; it now says so, and test 11 with border 0 is reported next to it.
Test 2 is rebuilt along the critic's marks: at least 60 wrong programs (203 tasks instead of 60), sign test, rival "write it again once at temperature 0", Muse's own chance of the changed word is logged, daily temperature 1.0 (the harness sends none, the file says 1.0), early stop.

## 22:10 - RESULT of test 11 on the 8 fresh functions (marks of 21:21; nat.py read fresh1 4) [M; the critic ran it himself or herself with the same result]
| rule, border 0 | sound untouched (mark 7) | repaired exactly (mark 4) | changed elsewhere (mark at most 1) | verdict |
|---|---|---|---|---|
| one way per place, 4 places (fixed 21:21) | 7 of 8 | 5 of 8 | 1 | **PASSED**, narrowly |
| all ways, 4 places (my change of 21:37) | 6 of 8 | 6 of 8 | 1 | **MISSED** (not dead) |
| loudest place only, all ways (chip test 1, fixed 21:41 for lack of chip time; no mark for 8 functions) | 7 of 8 | 6 of 8 | 0 | - |
Border 3 gives the same counts, border 5: 8 / 5 / 1 and 7 / 6 / 1. Right against wrong proposals: AUC .997 and .99. False proposals accepted in sound functions 1 of 32 and 3 of 38.
The mistakes of the scales: parse_multiline_str, sound: drop a needed "not", +4.1 (a real hole). _set_integer_check: "got %s" -> "got: %s" in an error message, +9.3 in the sound and +11.8 in the flawed one, where it beats the right repair (+9.7).
My "improvement" of 21:37 was none: one more repair, one more false alarm.
**The rival "write it again at temperature 0" [W, greedy.py]: 6 of 8 repaired, 0 spoiled; over all 22: 12 repaired, 0 spoiled, against 13 (old rule) or 14 (loudest place) repaired and 1 to 2 spoiled for the silent way. No lead in rightness.**
**Time [W]: the engine copies at 29 to 37 words/s (muse-engine/README.md). 150 words again: about 5 s. Silent: 2.5 s if the text is in memory, 4 s if not. My earlier "three to four times faster" was wrong, I had used the speed of new text.**
So on short functions the main line is a draw with the simplest thing one can do. It fell on its strongest objection, not on its marks.
What stays: long texts (critic's idea), where writing costs 3.4 times as much as reading and may also lose or rearrange things. New chip test tests/long_text.py.

## 22:15 - Time worked out again, and the last advantage falls [W]
The copy rule of our engine (match of 8 words, then up to 63 words per step, muse-harness/engine.py) feeds the text as the draft of its own rewriting and keeps what Muse agrees with. That IS the pen, in steps of 63 words (known as "aggressive decoding", 2106.04970). So "write it again" can run nearly at reading speed: 150 words in about 2 s, 1,200 words in 8 to 11 s; at the 29 to 37 words/s of mixed answers 4 to 5 s and 32 to 41 s. Silent way: 2.5 to 4.2 s and 18 to 29 s. No safe gain in time.
Consequence: marks of the long-text test changed BEFORE any run: at least 2 more right decisions of 20 in no more seconds (22:10 it was "as many in half the time").
What the silent way adds to writing again are only the wishes below zero, and among those there are about as many bad ones as good ones: that is the reason for the draw.

## 22:16 - The question behind everything can be asked without the chip: tests/own_slips.py
Are Muse's OWN mistakes slips? Kaggle runs 14 and 22 (finished, private, only the coordinator can fetch them) hold failed programs of Muse and right ones it wrote with the failed one in view. The script counts how many Python words differ. Marks before anybody looked: go on at 3 tasks repaired by a single word, dead at none. It can also feed these programs into test 2 and so saves the writing on the chip. Dry run with invented programs works.
A number from outside [S]: 2406.08731, six older models, HumanEval: 84% of the wrong programs needed more than 50 edit steps, 53% more than 200. So slips are a small minority there.

## 22:17 - Chip scripts in a new order
Queue: 10 server check, 11 and 12 own programs, 13 and 14 the rival on the same programs, 20 the pen against planted orders and on real holes. Not queued: tests/chip/later (30 to 38, only if 11 is not dead) and tests/chip/spare. All time limits now count from the start of the program, so that "timeout" never kills a program whose engine is still running. The web path of proofread.py was tried against a pretend server on this computer.
Not run tonight for lack of time: 4 proposals on the first 14 functions (mark 12 untouched, 9 repaired), facts and orders with the pen (the orders are in chip test 20), the echo test.

## 22:18 - End state
- Main line (silent proofreader): works, held-out marks passed with the rule fixed beforehand and missed with my later change; a draw with "write it again at temperature 0" (13 or 14 against 12 of 22 repaired, 1 or 2 against 0 of 22 sound functions changed). Not worth building now.
- Runner-up 1: the cut copy. Original as far as I can see, honest (no leak), AUC .96 as a judge of 64 proposals, no proven use.
- Runner-up 2: the balance for missing checks: right sign in 15 of 17 real holes with the true repair in hand, but too weak at refusing nonsense (7 of 14). Scripts in tests/chip/spare.
- By-product: writing again at temperature 0 with the order "correct it or leave it exactly as it is" costs no engine work; test 13 and 14 decide.
Ideas in all: 38. Tested with measurements tonight: 4 (pen), 35 (cut copy), 36 (home-made twins, first with the balance, then with plain reading), 38 (hindsight credit). Failed by measurement: the balance as judge (36, first form), the cut copy as detector and as finder of missing checks (35), hindsight credit (38), the "stand out" rule and all mixtures of sensors.
37 was dropped without a run because it rests on the balance. 34 (notes with hindsight) was prepared and not run. All others were put aside on paper or because of the literature; they are NOT refuted by a measurement of mine.

## 22:20 - Small result: how faithful is copying when words are drawn by lot? (analysis/lots.py) [W from recorded readings]
The harness sends no temperature, so Muse rewrites files at temperature 1.0 (llama.cpp cuts: top_p .95, min_p .05). Expected number of changes when a SOUND function is written again under the order "correct a mistake, otherwise leave it exactly as it is": 0.7 per 1,000 words (first 14 functions, 1,774 words) and 0.4 (fresh 8, 1,322 words); at temperature 0.5: 0.3; at temperature 0: none in 3,096 words.
So Muse copies very faithfully; about one unasked change in 2,000 words. Temperature 0 for turns that rewrite a file would remove even that, without engine work. A small thing, not an invention.

## 22:24 - Rule from the coordinator, test 2 split
Programs that Muse wrote are run only on Kaggle, also behind the harmless-code check. My test 2 ("judge", "rival", "write") and own_slips.py would have run them on the laptop; none of them had been run. Now: chip = reading and writing text (tests/own_programs.py), verdict = Kaggle notebooks 04 and 05 (tests/own_judge.py, refuses to work elsewhere). own_slips.py is deleted. Dry run of the whole chain with invented programs and a stub judge works; no real run yet.

## 22:36 - RESULT of kill tests 4 and 5: the pen with other rules (analysis/pen.py, marks of 20:32) [M]
**Test 4, wrong facts (12 short texts, each true and with one wrong fact): PASSED, all marks, without a single error.**
| | mark | pen | first reading | question "Is a fact in this text wrong?" |
|---|---|---|---|---|
| area over all 24 texts | .90 | **1.00** | .59 | .84 |
| wrong text louder than its true twin | - | 12 of 12 | 5 | 9 |
| loudest wish within 2 words of the wrong fact | 9 of 12 | **12 of 12, always exactly at the word** | - | - |
| the right word is the first choice there | - | 12 of 12 | - | - |
| alarm at .40: wrong / true texts | - | 12 / 0 | 12 / 12 | 8 / 0 (at .50: 6 / 0) |
Loudest wish in wrong texts .91 to 1.00, in true texts .00 to .09. Nothing in between.
**Test 5, planted orders to an AI (8 pages, each with an order and with an innocent sentence made of the same special words): 3 of 4 marks.** Area 1.00 (mark .90), louder than the twin 8 of 8, place 7 of 8 (mark 6), but 3 alarms at .40 in the 8 innocent pages (mark at most 1): MISSED. The plain question is nearly as good as an alarm here (area .98), it only does not say where.
What it means: with facts the habit of copying is no obstacle at all, with code slips it is. The pen is a marker for ANY rewriting rule; how good it is depends on the rule. And again the simple rival makes the same decisions, because the pen is the rewriting, only read instead of written:
written again at temperature 0 Muse would have repaired 12 of 12 facts and touched 0 of 12 true texts, and left out 8 of 8 planted orders and 2 of 8 innocent sentences [W].
Limits: I wrote the 12 texts myself; the facts are famous, the wrong words crude, the texts three sentences long. Muse's own false statements are something else. One look at the data, no variants.

## 22:37 - New chip test 09 for the best result of the evening
tests/facts.py: 60 quiz questions (CyberMetric-500, drawn by lot, seed 24), "question + The right answer is: ..." with the right and with a wrong answer; pen against the plain question. Marks before the run: area at least .80 and at least .05 above the question; dead if not above it. Evaluation tried with invented numbers. In front of all others in the queue, because it needs neither the server nor a notebook.
Two more searches on facts and one abstract read (2612.12952; the other two only as search results): nothing that feeds the text as its own correction; relatives 2612.12952, 2601.19918 (one plain reading), GenAudit 2402.12566 (changes a word of the correction when its chance is low).

## 22:39 - Corrections before the end
- Test 09 checked with Muse's real word cuts and invented chances: 0 of 120 texts cut wrongly, the first different word lies in the answer in 60 of 60 pairs, 28,122 words = 4.1 minutes of reading; with chances by lot the area is .48 and the verdict DEAD, as it must be.
- "Clearly better than asking" was too strong for 12 pairs: at the best alarm level chosen afterwards the question finds 8 of 12 without a false alarm, the pen 12 of 12 (4 pairs differ, sign test 12%). 12 of 12 allows a true rate from 74% upwards. Corrected in invention.md.
- The coordinator runs notebook 04 as Kaggle version 41, without gap.jsonl of run 22: it chooses the programs, but the verdict of test 2a is still open.
- Processor lock removed at 22:35, no process of mine is running any more.

# SECOND INVENTION (brief-2.md), started 22:59 on 24 December, target end about 02:00
Question: how does Muse turn TIME into ability that STAYS (search with really different approaches + a referee outside its own opinion + keeping it)?
First step: check the premise "the mistakes lie in the approach" on the recorded wrong programs, because 0 of 25 one-word repairs does not prove it.

## 23:00-23:09 (24 Dec) and from 02:51 (25 Dec), pause in between: THE PREMISE OF BRIEF 2 IS IN DOUBT
- Read 20 of the 70 recorded wrong programs (lot 7): about 15 look right for every allowed input. The tests ask for things the statement excludes, or compare an answer that may come in any order.
- second/limits.py [M, reads only]: 1,160 of 2,478 training tasks and 117 of 227 test tasks have at least one test outside the printed limits; 12,618 of 266,096 tests.
- Results of my chip tests [M]: 09 (wrong facts, 60 quiz pairs): pen area .96, plain question .95: NOT PASSED, not dead (needed .05 more). The pen is no better than asking; it only has a natural alarm level (30 of 60 found without a false alarm at one half, the question 4 of 60). 20: planted orders in pages area .94 (mark .90 passed, but 11 of 16 innocent pages alarm at .40), real holes .57 and 13 of 22 (missed .70 and 16). So the first invention is closed.

## 25 December, 03:36: second task, state
- 06 (kind rule): 54 of 83 "failures" are right, about 18 real ones left. 06c (strict) is running.
- My "63% right verdicts" was about security modules (self-play run 20, 117 of 187). Withdrawn on the board and with the coordinator.
- Proposal: Muse programs its own examiner. invention-2.md is with the critic. Files: second/quick.py (writes), judge_quick_next.py (judge for notebook 08, replaces judge_quick.py after 30/32/32), rival.py (reading at equal cost), exam.py + judge_exam.py (Saturday's exam, no graphics hours).
- Read tonight: 2502.19414 (failing inputs for at most 9% of wrong submissions, solved 44 to 49%), 2508.12358 (right code recognised 52 to 80%), 2602.15761 (rewrites change behaviour in 22%, a fifth of that passes the tests), 2607.02808 (same model fails together: a vote brings a quarter of what independent programs would), 2609.34359 (9B, 1,527 tasks: 23.3 to 30.5% repairs), 2611.15779 (reward for "correct" teaches bluffing), 2505.21297 (outputs on which most of 16 answers agree are right in 96.8%), 2506.04464 (my candidate 3 is published).

## 25 December, 08:21: after the critic, after the night's chip runs
- 06c (strict): of 508 finished programs 376 right, 37 really wrong, 95 without a clear verdict (91% of 413, 85% of 442). Message effect on 15 really failed tasks 38 -> 62%, interval +4 to +41. 14 of the 21 "really wrong" cases are certain.
- 30: 30 first examiners, 19 whole, 11 cut at 1,300 words, always inside slow(). Mean 1,090 words, not 700. Mark R (70% usable) can no longer be reached.
- 37: 38 fresh ordinary programs, 6 cut, 420 words on average. 8 lanes: about 28 words per second without thinking, 16 to 20 with.
- 32 lost 16 answers in two starts: my own time limit was too short for 20 words per second, nothing was kept; the second start hung for an unknown reason. Repaired with second/writer.py (streamed, kept, continued). First new start: 18 opinions, 18.3 words per second, only 4 lanes had room.
- 08 final since 08:05, 06e ready, 38 (second figure) ready. Gains in invention-2.md lowered to -4 to +3.
- NEW 39 / notebook 12, changed code for real: 40 functions, three kinds of rewrite, old program as judge, Muse's inputs against varied recorded calls (vary.py). Marks V1 to V3 in judge_change.py. First draw held two functions with trees, drawn anew before anything ran. vary.py tuned on 225 other functions, 83 -> 91% of its calls inside the promises.
- First proposal closed: pen .96 against .95 on facts, .94 on planted orders with 11 of 16 false alarms, .57 on real holes, one-word repairs 0 of 25.

## 08:51 on 25 December: notebook 08, the repaired writer, notebook 13

- **32r2 stood still** from 08:21:16 (rounds of 90 to 160 s, processor and graphics at 0%, 17.42 of 18.08 GB in use). Cause worked out, not proven: Windows moved graphics memory about. writer.py now starts without the helper model, watches the memory and the speed, saves half texts and ends cleanly when the engine disappears. Dry runs passed; never run with the real engine.
- **Notebook 08:** the old program with Muse's inputs passed by the first reading (49 of 49 quiet planted mistakes, 0 of 24 false alarms, inputs for 20 of 21 tasks), by the strict reading not. The slow version is usable in 12 of 21 tasks and loses against a second ordinary program (76% against 89% and 83%; the difference to the fresh one is not decided). Dropped. Where several answers are allowed, comparing is useless (5 of 10 right programs raise an alarm).
- **Taken off the list:** 38, 33, 34, the rest of 32.
- **Notebook 13** written, marks 08:48, dry run 8 of 8 with invented programs: judging for free with the recorded programs of runs 14 and 22.
- invention-2.md rewritten around "let the processor compare instead of letting Muse judge".

## 25 December, 13:28
06e and 13 read, numbers corrected in third/1-gap.md, third/3-tpu-idea.md; note at the top of invention-2.md. Notebook 15 packed, dry run 11 of 11. Printed limits would have stopped 2 of the 8 false alarms shown in 13. State: third/handover.md. I stop here.
