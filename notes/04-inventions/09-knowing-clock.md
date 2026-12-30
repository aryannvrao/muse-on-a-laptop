# The knowing clock (28 December 2026, loop round 1 of 15)
[M] measured by us, [S] read in the source, [G] my guess.

**In one sentence:** do not only count whether Muse solves a problem, measure after how many words it KNOWS the answer; that shows small gains with about a twelfth of the problems.

## The criticism that led here: all our ideas, from the beginning
1. **We could not see what we were looking for.** [M] Tonight's exam (125 problems, right or wrong) would prove a true gain of 3 points in 12 of 100 cases, and show "+3 or more" in 21 of 100 cases when nothing changed at all. Most of our "no verdict" results (7 of 9 small ideas, relay, LongHorizon) are results of the ruler, not of the ideas.
2. **Most dead ideas added no new information.** Louder layers, loops, wirings, steering, voting, second look, judges without tests, longer prompts: all of them only rearranged what Muse already knows. What helped came from outside: real error messages (38 -> 56%), tests, the comparison with the old version, add-ons trained by others.
3. **We learn from very little.** A round gives about 45 right/wrong pairs, because most problems are always or never solved (21 and 9 of 43). The published success used about 400 times as many tries.
4. **We spent exam time on hopeless problems.** [M] 42 of 57 exam problems this morning were solved by neither side under the app's limit; they say nothing.
5. **I often mixed up "faster" and "smarter".** Fewer words can mean less worrying or better thinking. No test of ours could tell them apart.

## The idea
- Muse's hard failures are unfinished thoughts, not wrong ones [M: 75 of 115 cut off, finished ones 92% right in practice]. So solving is a race against the limit, and every try has a time, not only a yes or no.
- **Total clock:** words until the right answer is there. Unsolved = 1.25 times the limit. Compared per problem, on a logarithmic scale.
- **Knowing clock:** right thoughts are stopped at 1,500 / 2,100 / 3,000 / 4,200 / 6,000 / 8,500 words, the answer is demanded and tested; by halving, three demands are enough. The first place where it is right (plus the words of that answer) is the knowing time.
- **How to read it:** both clocks better = thinks better. Only the total clock better = talks less. That is the difference we never had.

## Proof on real tries [M]
Page 38: 171 practice answers, 42 problems with 4 independent tries each, limit 12,000. "Faster" means: every word count of one side multiplied, unsolved ones stay unsolved unless they now fit.
| exam of 125 problems | noticed by counting | noticed by the clock |
|---|---|---|
| no change (false alarm) | 3% | 3% |
| 5% faster | 11% | 24% |
| 10% faster (= +2.4 points) | 11% | 75% |
| 15% faster (= +4.2 points) | 27% | 98% |
| 20% faster (= +5.4 points) | 37% | 100% |
To notice 10%: clock with 60 problems 41%, counting needs about 750 problems for the same. Right tries of one problem differ by only 21% in length; that is why it works (and why "learn from the shorter try", row 6, had so little to learn from).

## Old results read again, rule written before looking [M]
Crowd test and add-on test 33a (240 runs, 60 tasks). The solved numbers of the old report came out the same, so the reading is right.
| | solved (old reading) | total clock |
|---|---|---|
| today's two add-ons against none | +3.3 (0 to 8.3) | **24% sooner** (18 to 29) |
| LongHorizon added to today's two | -1.7 (-8.3 to 3.3) | **18% sooner** (9 to 25) |
| "examiner's list" | +0.1, no verdict | **14% later** (3 to 25, nine ideas at once) -> OUT |
| "think efficiently" (in the app) | +0.1, no verdict | 7% sooner (1 to 13 alone, -2 to 15 for nine at once): stays |
| "end check" (in the app) | -0.1, no verdict | 9% later (3 to 16 alone, 0 to 19 for nine): suspect, test alone |
| the other six | no verdict | no verdict |
These are total clocks: they show who gets there with fewer words, NOT who is smarter.

## Where it can fail
- My "gain" was put in evenly on all problems. A real training may speed up easy problems only; so the solved number must never fall by more than 2 points, and the hard half is looked at separately.
- LongHorizon against Muse on contest problems (57 pairs): 5% sooner (-1 to 10): no verdict there either. The clock is finer, not magic.
- The knowing clock has never run on the real Muse; its first run is tonight in round 44. Its noise is unknown until then; the table above is about the total clock.
- A training on "stop" pairs could make early answers better without better thinking. Therefore: a win on the clock is only a ticket to a second, fresh exam.

## Known and ours
Known [S]: first right moment inside a thought, by demanding answers ([2606.02835](https://arxiv.org/abs/2606.02835)); unfinished thoughts treated as cut-off times, used to choose model and budget ([2611.05860](https://arxiv.org/abs/2611.05860)); choosing test questions near a model's level ([2511.04689](https://arxiv.org/abs/2511.04689)); hints that keep a problem at 50% during training ([2509.06923](https://arxiv.org/abs/2509.06923)). Ours, as far as five searches show: knowing time as a paired ruler for small gains between two versions of one model, and the split into "thinks better" and "talks less".

## Built
`training/ladder/clock.py` (know, read), 5 tests; round 44 uses it (added 19:41, before any card), its exam now stops at difficulty 2400.

## Next rounds of this loop
1. Read 43 (small model, Kaggle) with the clock: does it agree with counting where counting has 800 problems? This is the honest outside check.
2. If yes: one exam can test several versions at once; plan the cheapest loop (many small changes, one night).
3. Look for the lesson hidden in the knowing time: which passage of a thought made the answer right?
