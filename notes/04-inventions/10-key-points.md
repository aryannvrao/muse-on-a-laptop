# The key points, it never writes (28 December 2026, loop round 2 of 15)

**28 December, round 4: attacked, and no longer the first step. See invention-which-link-breaks.md.** Branches are now 600 words long.
[M] measured by us, [R] my own reading of Muse's thoughts, rough, [S] read in the source, [G] my guess.

**In one sentence:** the official explanation of a problem shows WHERE Muse's own failed thought went wrong and WHICH of its own next steps is better, but not one word of it is ever learned.

## First: attack on round 1 (the knowing clock) [M]
125 problems, real tries, 1,200 repeats each:
| what the training did | solved | counting notices | clock says sooner / later |
|---|---|---|---|
| nothing | 0 | 3% | 2% / 3% |
| only hard problems 20% faster | +5.4 | 38% | 80% / 0% |
| only easy problems 20% faster | +0.1 | 3% | 65% / 0% |
| **more careful: 10% slower, a third of the failures solved** | **+10** | **67%** | **1% / 6%** |
| sloppy: 15% faster, 8% of right ones now wrong | -0.9 | 2% | 38% / 0% |
So: the clock is blind to a model that gets slower and better, and it can praise a sloppy one. **Counting stays the judge, the clock is the magnifying glass.** The rule "at most 2 points fewer solved" stays necessary.

## Why Muse fails on hard practice problems
171 practice tries, 46 unfinished at 16,000 words.
- Not the hand calculations: 4% of the text of failed thoughts, 8 to 10% of right ones [M]. My first guess was wrong.
- Doubt ("wait", "maybe", "but"): 38% of the paragraphs' text in failed thoughts, 19 to 23% in right ones [M]. On problems with both outcomes, in the first 8,000 words: 33% against 26% (14 and 18 thoughts, too few to be sure).
- Only about 7 of the 46 were about to write their answer [M].
- **27 unfinished tries on problems with an official explanation [R]: in about 11 the right idea was there early and was then doubted; in about 16 the key step was missing or came too late.** Example: 1198/D, right method named in the first 1% of the text, the rest spent on a proof that one sentence of the explanation gives.
That agrees with [2501.18585](https://arxiv.org/abs/2501.18585) [S, search summary]: over 70% of wrong answers contain a correct thought.

## The source we overlooked [M]
open-r1/codeforces, our practice collection, has the official explanation for **5,693 of 9,556 problems**, 1,902 of them between 1600 and 2300. 5 MB of text, CC-BY 4.0, written by people. It is information from outside, which round 1 found to be the thing our dead ideas lacked.

## What others did with such explanations
- One corrected step inside the model's own failed thought, written with the solution in view: 4B model 11.7 -> 25.6 on IMO-AnswerBench together with reinforcement learning (which alone gave 23.5); 1,076 problems out of 4,500; learning whole given solutions made it worse than nothing ([2601.14209](https://arxiv.org/abs/2601.14209)) [S].
- Learning to answer as if one had seen the solution: gains do not carry over to new problems ([2610.18613](https://arxiv.org/abs/2610.18613)) [S].
- Marking steps against a sample solution: [2506.15498](https://arxiv.org/abs/2506.15498) [search summary].

## The idea (key.py)
1. **Map.** After every eighth of a thought: is the key idea already there? One word, its probability.
2. **Hold.** It is there: demand the answer at that place without the explanation, test it. Right -> lesson "let go here".
3. **Turn.** It is not there: from the middle of the thought 16 short continuations of 250 words, without the explanation. The explanation only marks them. Lesson: best against worst, same beginning.
Ours, as far as four searches show, is the combination: own failed thoughts, marks from the explanation, words never from it. The parts are known.

**Why it could give more signal per hour [G]:** today one full try of up to 16,000 words gives one yes or no. Here 16 branches cost 4,000 words and give 16 marks.

## Marks, fixed before any run
Map honest: demanded answers right at least 15 points more often where the idea is said to be there. Hold alive: right in at least 25% of the unfinished thoughts with the idea. Turn alive: best branches solved at least 10 points more often than the worst, more often in at least 90% of the draws. Simulated with 45 thoughts: a real effect (10% against 30%) is found in 98%, pure chance passes in 1 to 4%, a small effect (10% against 20%) only in about half.
Before the expensive part the program checks whether Muse can mark at all (explanation itself as notes: yes; empty notes: no).

## Where it can fail
- Muse may be a bad marker, even with the explanation open. Then the map test shows it.
- 250 words may be too short to see a direction.
- Hard problems may stay unsolved whatever the branch: no signal, however good the marks are.
- Even if all three marks are passed, nothing is smarter yet. It would only prove that the lessons are right; the training and a fresh exam come after that.

## Built
training/ladder/key.py, test_key.py (4 tests: finds a real effect, rejects a fake one, no written-on text ever contains the explanation), kaggle-queue/45-the-key-points.ipynb. Runs after 44 with its thoughts, about 65 minutes, about 14 units on an A100.
