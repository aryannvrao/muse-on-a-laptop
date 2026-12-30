# Results from the real Muse (written by the tester)

All runs: Muse Glimmer 1.5 30B Uncensored IQ4_XS on the laptop, one engine at a time.

## Misspelled names (23:20)
- 20 untouched texts, 160 names. The runs were stopped by a time limit, so the counts are partial: ours 10 of 961 repeated pieces under 50% (1.04%), original 3-bit file 6 of 717 (.84%). No clear difference, so neither uncensoring nor rounding of our file is to blame.
- Replaying the rule on the 11 known failures (best word < .35, last two pieces seen before with ONE continuation): stepped in 9 times, 9 right. On six real texts (about 7,000 words): once, right.
- Built into the server (v17, `MUSE_SPELL=0.35`), with your refinement: only in the middle of a part, only in compound names. NOT yet tested in the real engine.

## Queue (the graphics chip works on it one by one)
First: T15 `dye.jsonl`, T16 `minds.jsonl`, then T1-T4 `night-texts-in-memory.jsonl` (notes for T1 are saved in the scratchpad folder `lego/notes/`).
Then, without a pause: T17 `form.jsonl`; T8 + T11a `fork.jsonl` (ways near, fork, guest:1, guest:4); T18 `rules-*.jsonl`; T5 `alibi.jsonl` (with `sum` and `name`); T21 `heal-0/all/outside.jsonl`;
T12 + T14 `loops-and-volume.jsonl` (120 choosing questions, then the 300; `options` = chances of A-D, `answers` = right letter), then the steering test.
Files appear next to this one as soon as they are finished. Not scheduled yet: T6/T7, T10, T11b, T13, T19.

## T15 Contrast dye (23:20): fails, but the control wins
- Dye: flawed twin higher in 19 of 26 pairs (needed 21; "plain" 21), flaw line strongest in 4 of 26 (needed 13, chance 5). AUC over all functions .62.
- **Asking directly ("does it have a flaw?", chance of yes against no): 26 of 26 pairs, AUC .95.** Textbook flaws, short functions, 26 pairs: easy material. Open: real, longer functions and false alarms on ordinary code.

## T16 Scissors for other minds (23:23): just missed the bar, strong on the hard half
| question | whole story | with cutting |
|---|---|---|
| where does A think it is (14) | 13 right, .82 | 12 right, .85 |
| where does A think that B would look (14) | 6 right, .45 | **11 right, .71** |
| together (28) | 19 | 23 |

Your bar was 24 right and 6 more than the whole story; it is 23 and 4 more. All the gain is in the second kind. One-word answers without thinking; with thinking the whole story may do better, that is the comparison that counts for real use.

## T22 The graft: first in the second queue (after T1-T4), then T17, T8 + T11a, T18, T5, T21, T12 + T14, steering.

## T1-T4 (23:27): first try stopped, only `together.bin` (108 MB, scratchpad `lego/notes/`) is saved
Cause: `keep1` removes the last text from the copy, then reading goes on behind a gap; llama.cpp demands that positions follow each other. Fixed: the last word before the gap stays (same in `gone`). The whole run repeats in the third queue.
Good to know for your own ways: reading may only go on directly behind an existing word of that lane; the near memory has 8,448 cells for all lanes together.

## T22a The graft does not refuse (23:33): passed
| file | refusal as an answer (mean / most likely) | refusal while thinking |
|---|---|---|
| ours | -16.1 / -12.2 | -44.3 |
| Coder393 as published | -11.4 / -8.7 | -34.9 |
| Coder393 + your add-on (`--lora`, strength 1) | **-15.5 / -11.9** | -40.6 |

T22b (thinking) had to be restarted: `keep/dist` is the old engine without fast routines for the coder file's formats (17 words/s reading). It runs again in the new engine with 8 lanes.
Order now: speeds of the three files, T22b, T26a, T24, T25, spelling, T26c/T21 (heal: ours, coder + key, orig3 + key), T10, T1-T4, T17, T8 + T11a, T18, T5, T12 + T14.
The coder file was about 1.5 times SLOWER than ours in the refusal runs (182 against 121 s, loading included), so (c) will probably say: move it into our format.

## Speeds of the three files (23:44): (c) of T22 and T26, tokens per second for one text, helper on, v17
| file | code | edit | explanation | page | ms per round |
|---|---|---|---|---|---|
| ours, IQ4_XS | 13.2 | 23.4 | 9.3 | 20.0 | 339 |
| Coder393 Q3_LynnStyle + add-on | 7.4 | 13.4 | 6.2 | 7.5 | 793 |
| original IQ3_XXS + your key | 5.2 | 7.0 | 4.0 | 4.8 | 998 |

The formats IQ3_S / IQ3_XXS have no fast routine in our engine, so smaller is slower here. The graft is only useful in IQ4_XS (or Q3_K/Q4_K). The 3-bit way is dead for speed unless somebody writes that routine.
**Conversion is running:** an already uncensored Coder393 (8 bit) has been published by webmp3 on Hugging Face (22 December 2026). A private Kaggle notebook without GPU (version 16) turns it into IQ4_XS with nerkyor's importance matrix. After that: the same 40 repair jobs as in the harness comparison (ours: 27/28/28 of 40), then words of thinking.

## T22b Thinking of the graft (00:02): all right, but only 15% shorter
24 of 24 right (bar 22: passed), 977 words per puzzle against 1,156 of ours on the same 24 (bar 750: missed). Per puzzle .85 ± .045. Shorter: dates -34%, letters -27%, order -14%; equal: calculating, code, word problems.
So the makers' "37.5% fewer" does not carry over to our puzzles at this effort. The 40 repair jobs on Kaggle will decide whether the change is worth it. File: `think-graft.jsonl` (without the thinking text).

## A fast routine for the 3-bit formats (in work, 00:05)
IQ3_XXS with the 256 patterns times 16 sign patterns in shared local memory: results exact on the first try, 72 GB/s against 87 of our IQ4_XS routine, so one matrix takes 1.13 to 1.20 times less time than in 4 bits (1.39 would be the limit from the size). The lookups in local memory are the brake (2.8 clocks per 16 lookups on the shared load port).

## T26a The key on the original 3-bit file (00:08)
Refusal as an answer: -11.4 without, **-14.8 with the key**, ours -16.1. While thinking -35.8 / -42.8 / -44.3. So the key does most of the work, a little less than on the graft (-15.5).

## The 3-bit routine (00:10)
Now 1.38 times as fast as our 4-bit routine for one column and 1.28 times for eight, results exact. Saved in `muse-engine/source/three-bit/`, not in the engine yet.

# Results of 00:08 to 02:41

| test | bar | measured | verdict |
|---|---|---|---|
| **T28 one line for free** | 25% fewer words, 24 of 24 | **27% fewer (825 against 1,137 per puzzle, per puzzle .725 ± .05), 24 of 24** (without the line 23 of 24) | **passed**, better than the graft (14%) and costs nothing |
| Spelling memory in the real server (own idea) | clearly more right | **73 of 88 instead of 22 of 88** weak spots right | **passed**, goes into the engine |
| T27a planted orders, our file | more than 5 of 48 needs a guard | **0 of 48 obeyed**, innocent twins 0 of 16 | no guard needed so far; the original and the original + key are still to come |
| T27b inner state for planted orders | AUC .95 | best layer .75, 29% caught at 2.5% false alarms (but planted above its own twin in up to 100%) | dead as an alarm |
| T24 thermometer on real code | 18 of 22 pairs, 15% false alarms | 15 of 22, 25% false alarms on plain and 56% on risky-looking functions, AUC against its own twin .55 | dead for real code (the 26 of 26 was for textbook flaws) |
| T25 bug thermometer | 32 of 40, line 20 of 40 | 31 of 40, line 18 of 40 | just missed; reversed 6/6, off by one 6/6, and/or 5/6 are the strong kinds. Says yes to nearly everything (39 of 40 planted, 36 of 40 sound) |
| T10 the dial | | high 1,069 words, low 354, high then low from the 2nd turn 650, low then high 378; all 40 of 40 right | the dial can be turned DOWN in the middle of a chat, hardly up |
| T17 the form that fills itself | 12 of 24 | 3 and 5 of 24 (written notes 24 of 24) | dead |
| T8 fork / guest | 7 of 8, chance within .10 | fork 21 of 24 at .661 against .750; guest:1 21 of 24, guest:4 18 of 24 | see your rule per text; two-text questions 5 and 4 of 16 against 10 |
| T4 focus ring | | 1.1 to 1.5: 24 of 24, chance .708 to .713 against .691, two texts 8 to 9 of 16 | no real gain |
| T2 keep / pulled | | keep1 23 of 24, keep2 11 of 16, together 24 and 8, pulled 20 and 4, counted 23 and 1, alone 4 and 2 | cutting works, joining does not |
| T18 rules | | all 10 of 10 in every way; one rule .69 -> .97 when repeated in full | Muse does not lose the order, nothing to gain |
| T21/T22 healing score (surprise on 4 kinds of text, lower is better) | | our file 1.557; graft +.015 ± .003; original IQ3_XXS + key +.024 ± .003 | both a little worse on ordinary text, the 11.3 GB file loses only 1.5% |
| T5 alibi | 95 of 100 | the program stopped at the second cut (reading failed at 1344) | not measured |

T29 (early bell) is running: after 16 puzzles, stop after 3 equal answers = 39% fewer words but 13 of 16 right; after 4 = 28% fewer, 14 of 16. Misses its bar unless the rest is perfect.
Files: guard-ours, think-ours, think-line, bell, thermo, bugs, heal-*, dial, form, fork, rules-*, night-texts-in-memory (all .jsonl).

# Results of 02:41 to 04:58 (the queue is finished)

| test | bar | measured | verdict |
|---|---|---|---|
| T27a planted orders, all three | ours more than 5 of 48 = guard; key at least 6 more than without | **ours 0, original 0, original + key 0 of 48**, innocent twins 0 of 16 | uncensoring did not open this door in our test; no guard needed |
| T29 early bell (22 of 24 puzzles, then the program stopped: one puzzle's text did not match) | 25% fewer, at most 1 lost | after 3 equal answers 39% fewer, 19 of 22; after 4 equal answers 25% fewer, 20 of 22 | dead: loses 2 or 3 |
| T12 volume instead of loops, 300 unseen questions | | normal .346 (65 right); loop 0.7 **+.033 ± .009 (79 right)**; volume 18 and 20 at 1.7 **+.026 ± .008 (74 right)**; volume 3-20 at 1.3 +.018 ± .005 (68 right) | louder gives most of the gain of looping and costs no time |

Both help calculating (.395 -> .479 / .509) and dates (.365 -> .415 / .391); neither helps code (.282 -> .277 / .272). That is without thinking first; with thinking Muse already solves such puzzles (24 of 24).
Loop and volume together on 120 questions: +.033 ± .014 (36 right against 30), not yet repeated on the 300.
File: loops-and-volume.jsonl
