# Results of 24 December

| Idea | Result | Verdict |
|---|---|---|
| 3-bit Muse on the own engine | about 3% less time per round, text 3.6% more surprising | not worth it |
| Busy units (fewer bits for quiet units) | the busiest 10% of the units carry 45% of the work, the quieter half still 20 to 23%. The best mix of 2 to 8 bits needs 3.95 instead of 4.25 bits, so 7% less to read at most | dead: too little gain for a new file format |
| Better tree of guesses (from glimmer-turbo) | replay of 584 recorded rounds: ours 4.70 words per round with 15 guesses, a plain chain 3.37; glimmer-turbo reports 4.32 for its tree. The helper expects 4.09 right guesses, really 4.13 are | nothing left to gain; only a better trained helper would help |
| Coder393, a coder version of Muse (Kaggle, 40 tasks in real programs) | medium 27 of 40, low 22; our Muse 28 and 27 | not better, no 15 GB download |
| Compare two versions instead of judging one | bugs: 32 of 40 pairs right (judging each version alone: 31 of 40); flaws: 18 of 22 | no real gain (needed 10 points more) |
| A second look at finished code, with thinking | of 10 answers 5 ran past 3,400 words without a verdict; of the other 5, all 4 planted mistakes were found, and the only sound function was called wrong | not usable: 10 minutes per check and false alarms |
| Learning from the error message (Kaggle, 57 tasks that failed before) | solved 18% without help, 34% with the message, 37% with message and old code | works; built into the second training stage |
| Bug-hunting practice (Kaggle, 52 modules) | 117 of 187 answers right; sound modules are called flawed in 42 of 80 | part of the "false alarms" were right, see the last row |
| Louder and quieter layers | 300 quick questions without thinking: normal 65 right, layers 18 and 20 at 1.7 74, all layers tuned separately (up to 0.3) 80, loop 0.7 79. Measure for right words: +0.026 +- 0.008, +0.017 +- 0.007, +0.033 +- 0.009. The gain is mostly in arithmetic, code does not gain. Layers 18 and 20 at 1.7 make normal text 10% more surprising; 18,20 and the loop help on the same questions (0.74) | real but small, with a price for normal text; not in the app. With thinking: 24 of 24 right, but normal Muse solves the same questions too and needs no more words (about 810 to 825 word pieces either way), so there is no benefit |
| Second training stage, count of its material | 3 usable pairs instead of the 100 needed | rules corrected, extra run built |
| More tries per question (Kaggle, 143 answers, 1 hour) | pairs 28 to 34; two answers about the same module agree in 84% of the comparisons | asking again is a poor source of pairs |
| Are the "sound" practice modules sound? (Kaggle, regression tests) | 11 of 22 in doubt; the 4 tested ones all fail the test for what Muse had reported | all 11 left out of training; the proof step must check labels from now on |

## Map of the 52 layers (from the runs of 23 December, worked out on the evening of the 24th)
Each layer was left out once; 40 quick questions without thinking, 8 per kind. The numbers are the average loss per layer in the chance given to the right answer.

| Layers | Sums | Putting in order | Dates | Reading |
|---|---|---|---|---|
| 0 | -0.40 +- 0.12 | -0.29 +- 0.12 | -0.25 +- 0.11 | needed for everything |
| 1-4 | -0.04 +- 0.03 | +0.01 +- 0.02 | -0.04 +- 0.01 | hardly missed |
| 5-9 | -0.09 +- 0.04 | -0.01 +- 0.03 | -0.08 +- 0.03 | numbers and dates |
| 10-17 | -0.04 to -0.05 | 0.00 to -0.05 | -0.04 to -0.06 | little |
| 18-21 | -0.11 +- 0.05 | -0.17 +- 0.09 | -0.08 +- 0.03 | reasoning hub |
| 22-26 | +0.03 +- 0.03 | -0.04 +- 0.05 | -0.07 +- 0.04 | hardly missed |
| 27-34 | -0.04 to -0.13 | -0.12 +- 0.06 | -0.02 to -0.05 | order and sums |
| 35-51 | -0.10 +- 0.03 | -0.01 +- 0.01 | -0.04 +- 0.02 | almost only sums |

- The differences between kinds are larger than chance (shuffling the kinds: p = 0.001, also without layer 0). "Late layers do sums" was seen in the same data it was found in, so it still needs a fresh check.
- **Nothing can be read off for code and letters:** with four choices and no thinking Muse is close to guessing there (code 28%), so leaving out a layer cannot make it worse.
- Next: the same map for code and security, measured by how much more surprising such texts become without each layer. That works without a right/wrong question.

## Steering words on the inside, tested on 24 December (evening)
30 quick questions without thinking, normal Muse against 9 changes: a sentence asking for care in the question, a direction for "careful", "right" or "awake" added at one or several layers, and random directions as a control. Normal 25 right; the settings 25 or 26. The largest gain in the measure for the right answer was +0.054 +- 0.016 ("right", late layers, strength 2), without one more right answer; it was the best of 9 tries, so it needs fresh questions before it counts.

## Neutrino 2 (looked up on 24 December)
[Neutrino-2](https://huggingface.co/FermionResearch/Neutrino-2) is a looped 26.4B model squeezed from 52 to 4.8 GB, all numbers from its maker. It needs its own program for Apple or NVIDIA hardware, so it does not run on this laptop's Intel graphics, and the squeezing method is not published. It loses most on hard science questions (85.6 to 78.8). In the maker's own chart normal Muse is ahead in coding (HumanEval+ 96.3 against 93.3). Useful for us: a tiny guesser took it from 44 to 102 word pieces a second.

## UBTree, a better trained helper (tested on 24 December, evening)
[UBTree](https://huggingface.co/tlwu/Muse-Glimmer-1.5-30B-UBTree) shrunk to the same format and size as Meta's helper (1.9 GB), own engine v19 with its scales per position, 8 tasks, 240 word pieces each.

| | Meta's helper | UBTree |
|---|---|---|
| words per round, live, always the likeliest word | 4.27 (twice the same) | 4.30 |
| words per round, live, with chance (temperature 1) | 4.13 | 3.89 |
| tokens per second, live | 13.0 and 14.7 | 15.2 |
| recorded rounds (599 and 602): simple chain of 15 | 3.83 | 3.79 |
| the same with a tree of 15 / 31 / 63 guesses | 4.48 / 4.88 / 5.32 | 4.62 / 5.01 / 5.50 |

- **Verdict: not installed.** About 3% more words per round at the same tree size, within the noise; the speed difference is no larger than between two runs of the same helper.
- The installation is right: tree of 63 against chain of 15 gives 1.44 times here, the maker reports 1.44 (5.93 against 4.12). The jump comes from the tree, and Meta's helper gets 1.39 times with it too.
- Lesson: 882 million words of training on 7 large cards bought about 3% here. A helper trained on Kaggle would not pay off. What is left for speed: cheaper rounds or longer copies, not better guesses.

Note on the UBTree comparison: a forgotten file search used one processor core from 17:12 to 21:44, so the tokens per second above may be a little low for both helpers. Words per round are not affected.

## Map of the 52 layers with cybersecurity questions (finished on 25 December, 01:05)
Each layer was left out once, with security questions Muse gets right and with fresh puzzles (`critic/map_analysis.py` on `map2.jsonl`, all 52 layers).
- **No layer belongs to cybersecurity alone.** After removing "less sure of every answer" no layer is reliably worse for security than for the puzzles (limit 3.40; closest: layer 16 at -3.2, layer 2 at -2.8).
- **Leaving out these hurts security most** (loss in the chance of the right answer): 0 (-0.65, but there the answers are no longer letters), 21 (-0.15), 31 (-0.09), 22 (-0.09), 23 (-0.07), 32 (-0.07), 24 (-0.07), 20 (-0.07). The stretch 20-24 and the layers 30-32 matter most.
- **Leaning towards puzzles:** 33 and 38 pass the limit only after the correction (+3.7, +3.6), 34 as well (+3.9), but without the correction 34 points the other way. 14 is the most even one (+4.4 and +3.3). None of this is proven before a repeat with fresh questions.
- **Hardly missed:** 3, 7, 9, 13, 15, 35, 40, 41, 43, 46, 47 (security loss below 0.007, puzzle loss below 0.03). "Hardly missed" is not "useless": the map only sees changes from about 0.019 (security) and 0.053 (puzzles) on.
- Leaving out layer 49 raises the chance a little (+0.013, both halves). That is too small and too narrow a test to remove it.
- For training: do not choose layers by this map.

## Map of the 52 layers with ordinary texts (finished on 25 December, 03:09)
Each layer was left out once while Muse read five kinds of text (code, security, sums, putting in order, prose; six pieces each). Measured: how much more surprising every word becomes. `python critic/checks/text_map.py map_text.jsonl`; the same run twice differs by at most 0.011 per piece.
- **Sums sit in layer 38, helped by 37 and 41.** Without layer 38 sums become 0.40 more surprising, the four other kinds only 0.01 to 0.09. Layers 37 and 41: 0.15 and 0.14 for sums, 0.01 to 0.13 for the others. All six pieces agree. The older map with 40 quick questions had already pointed at the late layers for sums, so this is a second, independent sign.
- **Putting in order hangs on the last layers** (51: 0.42, 50: 0.19, 47 and 49: 0.05). Layer 51 also shapes the output for every kind.
- **No layer for security alone here either.** Layer 33 leans that way (0.21 against 0.07 for code), but prose loses just as much (0.23).
- **Code, security and prose share the same layers:** 21 to 26 and 31 to 33.
- **Hardly missed in any kind of text:** 11 to 14 (mean loss 0.004 to 0.010), then 3, 5, 7, 8, 9, 15 (0.016 to 0.022). Left out one at a time; what happens without several of them at once was not measured here.
- The borders are not sharp: this shows where a loss hurts, not where knowledge is stored.

## Doubt as a warning sign (held-back test, 25 December, 03:10)
40 short knowledge questions without tools: 39 right. The one wrong answer (which RFC defines the Content Security Policy header) was written with full certainty and was not marked; no right answer was doubted. With one mistake the test says nothing about finding mistakes: it was too easy. What it does show: Muse is reliable on short facts of this kind.

## Strict judging of Muse's recorded programs (Kaggle notebook 06c, 25 December)

Printout: `../Invention of 24 December/second/06b-output.txt`. The run stopped in the scoring because of one faulty line (a plain number read as a list); the scoring was finished from memory with that line repaired (06d), no program ran again.

- **Control passed:** only 3 of 317 planted slips (1%) pass as right, so the strict rule is not too kind.
- **Of 90 tasks that "failed" in run 14:** 28 were right after all (31%), 10 more are right if promises in words count (together 42%), 21 really wrong (23%), 13 wrong only outside the printed limits, 7 with too few tests, 9 not run, 2 unclear. By the mark: neither "the premise falls" nor "it stands". The first, kinder rule had said 65%.
- **Error message, all 53 tasks of run 22:** without help 66% right, with the message 77% (+11 points, 95% interval +1 to +20), message and own words together 72% (+5, -3 to +14).
- **Error message, only the 15 really failed tasks:** without help 38%, with the message 62% (+23, +4 to +41), both 57% (+18, +2 to +36). Small, but the gain holds under the strict rule.

## Night of 25 December: engine, reading, older ideas

- **Faster reading with the helper loaded (chip test 06): passed.** 300 words 114 -> 141 per second, 1,000: 122 -> 160, 4,000: 118 -> 153. Answers identical (24 of 24 words, difference 0.000000). Not in daily use yet, needs the user's yes.
- **Engine v23 (21b, 22, 23):** exact in every arm. Joined small steps (patch 03) save 4.9 ms per round, passed. Loading ahead (02) saves 3.7 ms, mark was 4: missed. Keeping the graph (01) saves nothing: dead. All together 258.6 -> 249.8 ms per round, 20.28 -> 21.00 words per second (+3.6%; 7% had been calculated).
- **Scoring server (08):** the new mark catches the planted error and lets every harmless way pass, so two conversations at once may be scored.
- **Second look with thinking (up to 3,400 words):** 4 of 10 planted mistakes found, 1 of 10 false alarms, 15 of 20 answers ran out of words without a verdict. Mark was 6 of 10: missed.
- **Search rule from one repaired flaw:** 0 of 10 rules spare the repair: dead.
- **Concise add-on (Kaggle notebook 01):** at full strength 7 of 7 right with 35% (sums) and 43% (our own) of the words. Not decided, too few and too easy questions.
- **Twins and exam with valid tests only (Kaggle notebook 07): passed.** 1,184 training questions, 260 to judge, 113 to write, 73 labels checked again without a mistake.
