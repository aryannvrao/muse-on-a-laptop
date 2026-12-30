# Findings of the critic, 24 December

Verdicts: **holds** / **holds with limits** / **not shown** / **wrong**.
Everything here was calculated from stored results or read in the code. Nothing ran on the graphics chip.
Engine and scoring: see `engine-review.md`.

## Most damaging first
1. **Saturday's step 5 (5 hours of answers) will probably miss its own mark.** It allows 3,400 words for thinking and answer. In run 20 the thinking of 78 of 80 answers about sound modules was stopped by the limit (800 to 3,500 words by level). If that repeats, 150 mixed questions shrink to 4 to 12 usable pairs. Repair: read the lengths from the exam first, set a thinking budget if needed, count pairs after balancing. Training has built this in (22:18).
2. **Scoring with two conversations could stop the engine** when the shared memory is full. Chip tests 03 and 04 showed it: v21 died, v22 with the repair survived both orders. The large differences there are rounding, see below.
3. **The proofreader has no lead over "write it again".** On all 22 functions: 13 repaired and 3 texts damaged against 12 repaired and none damaged, in about the same time. On Muse's own mistakes it is not tested yet.
4. **The layer map shows no security layer so far** (all 52 layers known since 25 December, same result as with 27). The layers that stand out only make Muse less sure of every answer.
5. **The old exam could not see what the marks asked for, rewarded short thinking, and had only flawed review questions.** Training has repaired all three. What stays: an add-on without any loss still misses the 5-point mark in 20 to 39% of cases, and cut-off answers still count as wrong.

## Layer map
| claim | verdict | why |
|---|---|---|
| The standard error is calculated correctly | holds | the questions are independent |
| "3 standard errors and the same sign in both halves" is a strict rule | holds with limits | 0.23 false alarms expected in 104 looks, but the halves add nothing: 0.23 without them too |
| Layers 30, 37, 48, 50 carry security knowledge | **not shown** | after removing "less sure of everything" the difference to the puzzles is gone (layer 50: t -9.4 becomes +0.7) |
| Layer 0 is needed | holds with limits | the answers are no longer letters (3%), so it says nothing about knowledge |
| No effect means the layer is useless | **not shown** | the map sees changes only from about 2 points (security) and 5 points (puzzles) on |

The security questions were chosen because Muse gets them right, so they can only fall. 10 of the 96 are exam questions.
Do not take training settings from this map. A layer that passes needs fresh questions before anybody believes it.
Run: `python map_analysis.py map2.jsonl`. On 30 made-up maps without a security effect it raised one false alarm.
At 27 layers still none is worse for security than for puzzles by the rule. Closest are layer 2 (t -4.8, and -2.8 after removing "less sure of everything"; the limit is 3.17) and layer 16 (-2.6 and -3.2). Run the script again when the map is complete.
The check for "less sure of everything" was added after I had seen the 21 layers; the other marks were fixed before.

## Inventor (silent proofreader)
I reran the evaluation from the stored readings and got the same numbers: pen, greedy rival, the 22 pairs, and the plain reading on the 28 old functions (13 of 14 sound ones kept, 8 of 14 slips repaired).
Most of its 20 wrong proposals there were nonsense in the program (` d` -> ` if`), which is easy to refuse. The one harmless-looking change in a sound function (`==` -> `is`) was accepted.
| claim | verdict | why |
|---|---|---|
| Pass marks were written before the results, misses are reported | holds with limits | the log says so and its order fits the files; early clock times were guessed |
| The pen finds the place of a slip | holds with limits | loudest place right in 17 of 22 |
| It finds the place much better than asking ("18 of 40") | **wrong** | different rule and longer functions. Same 22 functions, same rule: pen 17, question 15 |
| As a yes/no alarm it beats asking | **not shown** | AUC .79 against .75, difference between -.07 and +.15 |
| Two versions: the sound one reads more natural in 22 of 22 | holds with limits | true for planted slips in code of other people. The slip word had a chance of .24% (median) |
| The same works on Muse's own programs | **not shown** | there Muse chose the wrong word itself. Without the word itself the gain is above 0 in 18 of 22 |
| Sound functions stay untouched | holds with limits | 1 of 14 changed allows a true rate up to 30% |
| It beats "write it again" in rightness | **not shown** | all 22: 13 repaired, 1 changed elsewhere, 2 sound ones damaged; written again: 12, 0, 0 (worked out from the recorded pen) |
| It is three to four times faster | **wrong** | the engine copies at 29 to 37 words per second: about 5 s for 150 words, silent reading 2.5 to 6 s. The inventor has withdrawn it |
| Test 11 on 8 fresh functions passed | holds with limits | first rule 7 of 8 untouched, 5 of 8 repaired, 1 elsewhere: passed narrowly. The later rule (6, 6, 1) missed its mark |
| Right and wrong proposals can be told apart | holds with limits | AUC .997 and .99, but dropping a needed "not" in a sound function gets +4.1 and an extra ":" gets +9.3 |
| Cut copy as a finder of missing checks is dead | holds | 1 of 8, AUC .22 |

I missed one thing in the scripts 11 to 14: they run programs written by Muse on the laptop. The coordinator saw it and stopped them; that part belongs on Kaggle. Several wrong programs can come from one task, so count tasks.

What would convince me: at least 60 wrong programs of Muse, repaired minus broken above 0 (sign test under 5%), better than writing it again in the same time; and at most 1 of 100 ordinary functions changed.

## Scoring: are the large differences in chip tests 01, 03 and 04 real errors? (25 December, 03:07)
**No, by everything on the disk it is rounding. The mark "largest difference below 0.5" was too strict.** Not proved for 03 and 04 themselves, because they did not store the words; chip-queue/08 decides that.
1. Test 01 stored two undisturbed readings of the same 419 words, in passes of 64 and of 127 words. They already differ by up to **1.44**, more than every "WRONG" in 03 and 04 (at most 1.0007). [calculated: `checks/score_spread.py`]
2. The differences sit at single unsure words. 351 of 419 words have a chance above 90%, there the largest difference is 0.029. Only 3 words differ by more than 0.3. The largest: place 199, chance 1.3% against 5.5%; the words around it move by 0.00 and 0.04.
3. Neighbours have nothing to do with each other (correlation of the sizes 0.00), and the differences do not grow along the text. A wrongly read place would move the words after it together.
4. The first 128 words are the same to the last bit, all later ones differ a little. That fits the code: the attention adds up the text in pieces, and the number of words per pass decides in which order the pieces are added. From about 128 words on that order differs. [read in `fattn-common.hpp`, the exact number of pieces was not read out]

New mark, **set after the results were known**: middle below 0.02, share above 0.3 at most 3%, no two neighbours both above 0.5, mean with sign below 0.03, largest below 2. The stored pair passes. Four errors that I planted in the stored numbers fail it (one word 3 lower, 20 words 0.6 lower, everything moved by one place, everything 0.05 lower). It cannot see a single word that is wrong by less than 2.
What follows for everybody: the chance of ONE unsure word is only good to a factor of about 1.1 to 1.2, one in a hundred is off by 1.9 and the worst here by 4. Sums are better: -128.4 against -126.6 over the whole text.
By the way: MUSE_SCORE 32 really reads 64 words per pass when the helper is loaded, and 128 brings nothing (10.3 and 10.2 ms per word).

## Are Muse's recorded failures real? Objections to notebook 06, written at 03:01 on 25 December, before I saw any result
Read: `limits.py`, `promise.py`, `judge()`. Counted by reading the test inputs only; no program was run.

**The claim "115 of 227 and 1,153 of 2,478 tasks have wrong tests" mixes up two things.** The count itself is right (1,268 tasks, 12,156 of 266,096 tests). But "the input breaks a printed limit" does not mean "the expected answer is wrong". Most of these limits are about size or value (price 11 instead of 10, a word of 12 letters instead of 10, 9 stations instead of 10). The right answer is still fixed there, and a right program normally still finds it.
**It also does not explain the failures.** A broken printed limit is found in 28 of 70 failed tasks (40%) and in 134 of the 361 other code questions (37%). Muse solved most of those others with the same kind of tests.

Where a really wrong program can get through as "right", most dangerous first:
1. **No minimum of valid tests.** "Right" only means "no valid test failed". For `remove-all-ones-ii` 15 of 88 tests are left, all tiny, for `minimum-number-of-operations-to-make-arrays-similar` 20 of 107, `two-sum-ii` 22 of 89, `similar-string-groups` 27 of 57, `minimum-swaps` 29 of 107.
2. **Every broken limit excuses every failure.** A wrong answer at 9 stations or at a price of 11 is thrown away, although the statement fixes the answer. Only failures on inputs WITHOUT a defined answer (k outside the tree, no valid swap, not a mountain) are an excuse. Too many or too large values excuse slowness, not a wrong answer.
3. **An error inside a hand-written promise counts as "input invalid"** (`except Exception: return False`), so it works in favour of the program. On the 59 tasks this happens 0 times [counted].
4. **Time.** Before: 12 seconds for all tests together. Now: 5 seconds for each test and 120 in all. Slow programs get through, and the column "old rule" is not the old rule any more. Tasks that failed only by time drop out of the failed ones, which raises the share of "wrong labels".
5. **Promises were written only for tasks that Muse failed**, never for solved ones. The change can only help Muse. The file has promises for 59 tasks, not 70; the other failed ones are checked against printed limits only.
6. Small: `order()` compares texts, so the list ["1","2"] passes for [1,2].

Added at 03:07, still without a result: I compared 20 rules with the printed statements, the ones that throw out most. All 20 match. But they mix the same two things: 73 of the 88 tests of `remove-all-ones-ii` are thrown out only because the grid has more than 15 cells, and the answer is still fixed there.

What I checked and found right: I compared the 56 input rules and 19 answer rules with the statements as I know them and found none that is too strict or lets a wrong answer pass, apart from point 6. Tasks with several allowed answers stay "unclear" if there is no rule. A failure on a valid test counts as real.

C2 ("the message helps on REAL failures", mark 10 points) cannot be decided with a few dozen tasks: with 30 tasks and 2 answers each the standard error is about 10 points.

**What would convince me**
- Split "wrong label" into: another allowed answer / input without a defined answer / only a size or value limit. Only the first two are wrong labels; the third is "unclear".
- Print the number of valid tests, and call a program "right" only with at least 30 of them that ask for different things.
- A control with planted slips: take the data's own right solutions, plant one slip each, and count how many are caught by all tests but pass as "right" by the new rule. Above 10% the new rule is too kind.

## Training
| claim | verdict | why |
|---|---|---|
| The published "Concise" model hides an add-on of rank 32 that can be recovered | holds | hidden numbers get the right sign in .97 to .98, shuffled ones in .50 |
| It halves the thinking on our file without losing right answers | **not shown** | maker's numbers; our test has 12 questions. A fall from 95% to 85% would still pass in 60% of runs |
| Its training pairs contain no other model's answers | **not shown** | the maker says so, the pairs are not published |

| Twins: labels from tests, half sound, both twins on one side, nothing from the exam in training | holds | read in the code; not run by me |
| 150 mixed questions are enough for step 5 | **not shown** | the balance rule cuts the bigger half: 146 / 45 / 12 / 4 pairs if 100 / 50 / 25 / 2% of the sound answers finish |
| The speed test finds the best setting for the exam | **wrong**, repaired | 32/32/32/64/48 lanes in the test, 32/22/22/22/22 in the exam; it now uses the real numbers |
| The new exam excludes a loss above 5 points | holds with limits | the standard errors are right (2.0 to 2.6), but a harmless add-on fails in 20 to 39% of cases |
| Exam "3.5 hours at most" | not shown | 3.3 h at 2,500 words per answer, 5.2 h at 4,000, plus 0.5 to 0.8 h for the repeats without a time check |
| The second stage fits into memory | holds with limits | about 0.1 GB per table; the notebook checks its formula against the model. Time is tighter: about 97 pairs in 4.5 h at the assumed 60 words per second |
| 24 held-back pairs show whether stage 2 helped | **not shown**, repaired | standard error about 10 points, and the twin of a held-back program could be in the training part. Now up to 40 pairs, with margin and standard error, twins kept apart |
| Both answers of a pair in one step (AT_ONCE) | holds | read in Unsloth's code at the fixed version: every pending pass keeps its own memory |
| Answers whose thinking the engine ended are good practice | **not shown** | they can teach longer thinking and "undecided means FINE"; advice: train only on the part after the cut, and limit them on the sound side |
| Order and sum of the hours (21.7 to 23.7) | holds | recalculated |

LeetCode is one of the maker's sources and also the source of our code questions. Whether they overlap is unknown.

## Speed
| claim | verdict | why |
|---|---|---|
| Using leftovers instead of the helper is dead; a short word list for the helper is dead | holds with limits | the replay guesses the accepted words from the helper's first choices, but losses of 10% are far larger than that error can explain [guess] |
| An add-on costs 2.5 ms (rank 16) or 5 ms (rank 32) of reading per round | holds | recalculated |
| It makes Muse 10 to 20% slower | not shown | marked as a guess by the speed specialist |
| Patches 01, 03, 04 change nothing in the results | holds with limits | by reading: remembered data, overlapping memory and order are handled. Script 05 and the engine test must confirm it. Patch 02 I only skimmed; script 05 compares every bit |
| Numbers 0 to 4 together: 281 to about 241 ms, 17% | **not shown** | the sum is right, the parts are worked out or guessed. If each part just meets its mark: 253 ms, 11%; without the 16-row routine 3% |
| "At least 2 ms faster" as a mark | **not shown** | the pass varies between 200 and 214 ms. With one run each and a spread of 4 ms [guess] a useless patch passes in 37% of cases. At least 4 runs each, in turn |
| 16 guesses per round stay right | holds with limits | the best mix is 1 to 2% better, from 27 combinations with worked-out times |
| Two-bit first look at the word matrix | not shown | checked with made-up directions; the plan asks for 200 real states first |

## How to repeat
`checks/plan_check.py FOLDER-WITH-pairs.py` gives the numbers about the plan for Saturday.
`checks/slip_split.py` and `checks/pen_against_question.py` need the inventor's `analysis` folder beside them and the stored readings in the scratchpad (`cpu/*.pkl`).
