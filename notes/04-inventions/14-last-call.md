# The last call: nobody fails unasked (28 December 2026, round 9)
[M] measured by us, [C] calculated from recorded tries, [G] my guess.

## The mistake in my own numbers
In round 8 I wrote: at the app's limit of 12,000 words Muse solves 58.9%, with thoughts 20% shorter 64.3%. That counted every thought that reaches the limit as failed. But the app does not fail it, it ends the thought and asks for the answer.
[M] 10 right thoughts of the practice of 28 December were longer than 12,000 words. In **10 of 10** Muse had said before word 12,000 that the solution stands (5 to 13 sentences like "algorithm works" or "matches sample"; found by a word list, the first ones may be about a part only).
[C] If those answers are right when asked for, the app already solves 67.3% at 12,000 words, and shorter thoughts bring **0 points there**, only speed. The truth lies between 58.9 and 67.3%; test 39 measures it. "Shorter = smarter" is withdrawn until then.

## What the 46 cut-off thoughts were doing at word 16,000 [M]
| At the cut | How many |
|---|---|
| already writing the answer | 5 |
| writing down the program or its plan (simple word search in the last 2,500 letters) | 9 |
| still searching, or not clear | 32 |

So **14 of 46 (30%)** failures may be failures of handing in, not of thinking. Whether their solutions are right is NOT measured.
[C] Upper limits, if all 14 were right: one thought 67.3 -> 75.6%, first of four 78.6 -> 90.5% (42 problems with four tries).

## The invention
**Every thought that is cut off is asked for its answer just before the cut, and the machine tests it, before anybody calls it a failure.**
1. *True labels.* "Failed" splits into "had it and did not hand it in" and "did not have it". Until now both counted the same, in the practice, in the lessons and in my calculations.
2. *Lessons where Muse loses.* The stop lessons came mostly from problems that Muse solves anyway, and cut-off thoughts were asked only at their first four "it stands" places, never at the end. A right answer at the end is the most valuable stop lesson: there the one word "stop" decides over right and wrong.
3. *Cheap.* About 46 thoughts x 2 answers x 900 words = 83,000 words, 1 to 2 minutes on the card [G].
Known: demanding an answer from a cut thought. Not found by me as a source of lessons and as a check of the labels, but I did not search for it, so no claim that it is new.

## After the review (28 December, evening)
A lesson at .95 of a thought of 16,000 words does not fit into the training. So the last call gives the label, and a second place, the last one that fits (about .91, less on 40 GB), gives the lesson. At most half of the stop lessons may come from cut-off thoughts.

## First measurement (29 December, untrained Qwen3-1.7B, practice puzzles of 43d)
28.1% solved within 2,000 words; stopped at 80% of the thought and asked, about 74% (cut-off thoughts right in 66%; stopped at 20/35/50/65/80%: 50/59/68/70/66%). For Muse still open.

## Fixed before any run
- Report line "LAST CALL" of demand.py in round 44 or 47: share of cut-off thoughts with a right answer at the end (every time, 2 of 2).
- **20% or more, from at least 30 thoughts:** handing in is a real part of the failures. Then the next step is the exam and the app: last call for every lane of the race. **Under 10%:** the 14 above were an illusion, the idea stays only as a check of the labels. Between: no verdict.
- The marks of 44 stay as they are.

## Consequence for other tests
- lab.py, lab_live.py and links.py are fair already: every arm is asked for its answer at the limit.
- The race of thoughts (round 5: 67.3 -> 77.9%) compared unasked thoughts. race_check.py on fresh practice has to count a right last call as solved for one thought as well as for four.
