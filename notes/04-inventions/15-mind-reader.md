# The mind reader (29 December 2026, round 12)
[M] measured by us, [C] calculated, [A] others' papers, [G] my guess.

**In one sentence:** at any word of a thought Muse can be made to say its answer on a side lane, and the CHANCE of that answer is a dial that shows whether it knows it yet. The thought itself notices nothing.

## Where it comes from: a mistake of mine
The night test of 28 December (hearing/knows.py) asked every thought for its number every 1,500 words. The chance printed was always 0.000 and I overlooked why: the program waited for the closing sign "}", Muse writes "}$" (word 5996). The first word of the answer was saved too, so the data can be read again:
| real Muse, 6 competition problems (HMMT, Apex), 4 thoughts each [M] | at 1,500 words | at 3,000 | thought ended at |
|---|---|---|---|
| Apex 33 (998) | 0 / 80 / 21 / 43% | **100 / 100 / 100 / 95%** | 3,091 / 3,924 / over 6,000 / 5,415 |
| Apex 46 (4050) | 0 / 0 / 66 / 0% | 46 / **100 / 100** / 0% | over 6,000 / 3,739 / 5,140 / 5,215 |
| HMMT 21 (238) | **100% four times** | | 1,257 / 1,104 / 1,816 / 1,838 |
| Apex 44 (371), Apex 15 (505): never solved | first choice only 1 to 10% sure | 2 to 5% | none ended |
| Apex 6 (2077992225): never solved | first choice (wrong) 18 to 35% | 33 to 41% | none ended |
So: when Muse knows, the dial stands near 100%, long before it stops. When it does not know, the dial says so. Limits: 6 problems, 4 readings per thought, only the first word of the number.
The same correction for the open ears: chance of the right first word deaf 62%, hearing its own group 68%, hearing strangers 48% (4 problems, no verdict; listening to strangers does harm).

## What it is good for
1. **Stop when it knows.** Two thoughts side by side; done when both say the same and are sure. Early stopping killed our "early bell" because ONE thought agreed with itself. Two independent ones are a check from outside.
2. **Give the time to the problems it does not know.** Same waiting time on average, more solved.
3. **Look into the thought** (a button in the app): "It would answer 998 now, 97% sure."
4. **Learn only at the click.** In practice the right answer is known. The paragraph at which its chance jumps is where the thought understood, the paragraph at which it falls is where it slipped. From just before that place write 8 short ways on (about 150 to 400 words), read the dial behind each: those that click against those that do not, same length, same beginning. One lesson costs hundreds of words instead of ten thousand, and it cannot teach "finish sooner", which is all our lessons have taught so far (43f).

## Known and ours (6 searches today)
- 1 is known: [Parallel-Probe](https://arxiv.org/abs/2602.03845), stopping when the branches agree; [MARS](https://arxiv.org/abs/2606.12935) reports heavy losses for loose rules on hard exams. Also known: 52 to 88% of the words come after the answer can be read ([2604.06613](https://arxiv.org/abs/2604.06613)).
- For 4 the parts are known: [PACR](https://arxiv.org/abs/2510.22255) rewards every step by the chance of the right answer; [Phi-4](https://arxiv.org/abs/2412.08905) learns from pairs at the turning points, but finds them by writing many full answers from every place.
- **Not found in 6 searches, so possibly ours:** finding the turning points by reading the dial and marking SHORT ways on with it, instead of finishing every one. And on this engine a reading costs almost nothing, because a side lane takes over the thought without copying.

## Marks for test 49 (small model, free processors), fixed 14:00, before any answer
240 practice puzzles of 43d with two saved thoughts of up to 2,000 words; a reading every 100 words; time = words of thinking, two lanes run at .69 of the speed each (laptop, measured), each reading costs 9 words.
- **M1 HONEST:** readings of 90% or more are right in at least 85%, readings below 50% in at most 40%.
- **M2 ONE STOPS SOONER:** one thought that stops when the dial is high enough: at least 25% less time and at most 1 point fewer right than today (ends by itself, or last call at 2,000).
- **M3 TWO HEADS:** two thoughts, first to end or first to agree: at least 5 points more right than one thought today, interval above 0, in no more time. The sureness needed is chosen on the other half of the puzzles. Printed beside it: the same race without the dial.
- **M4 ENOUGH LESSONS:** at least half of the puzzles have a click (right answer not readable, then readable twice in a row).
M1 and M4 pass -> the lessons are built (free processors) and trained on Saturday 2 January. M3 passes -> it goes into the race for Muse. A pass here is a small model on toy puzzles, not Muse.

## Where it can fail
- A sure wrong answer. The dial is Muse's own opinion, and opinions were 0 of 9 in our ledger. Use 1 needs the second thought or a run, use 4 needs the known answer.
- Contest programs have no short answer to read. There the reading is a whole program (say it, prove it, stop) and costs about 900 words.
- The click may be the end of a calculation, not an insight. Then lessons teach calculating faster.

## Marks for the real Muse on the laptop (mind/mind.py), fixed 29 December 2026, 14:10, before any answer
Problems nobody has shown it: the list of hearing/knows.py from number 7 on (whole-number answers). Four thoughts each, up to 12,000 words, a reading every 250 words. "Today" = one thought (mean of the four) that ends by itself or is asked at 12,000. Time = words divided by the measured speed of each lane (one 1, two .69, four .55), 9 words per reading. At least 30 problems, before that only a picture.
- **SMARTER:** four thoughts that stop when two of them give the same number, both at least 90% sure (or when the first ends): at least 5 points more right than one thought, 95% interval above 0, in no more time.
- **FASTER:** at most 2 points fewer right, at least 25% less time, interval below 0.
- else NO. All other sureness values and the race of two are printed beside it, but do not count.
First run, no verdict: the 24 thoughts of 28 December read again every 250 words (`again`), to see the dial move.

## Result of test 49 (small model), 29 December, 17:13

201 of 240 puzzles with two thoughts, 7,242 readings [M]. The other 39 still run; they cannot change any of the four verdicts [C].

| Mark | Result | Verdict |
|---|---|---|
| M1 HONEST | readings of 90% or more are right in 81.2% (needed 85), readings below 50% in 3.6% | **failed** |
| M2 ONE STOPS SOONER | best sureness 99%: 32.3 points fewer (27.1 to 37.8), 62% less time | **failed** |
| M3 TWO HEADS | 9.0 points fewer (4.2 to 13.9), 26% less time | **failed** |
| M4 ENOUGH LESSONS | 95% of the puzzles have a click, 351 clicks and 21 slips in 404 thoughts | passed |

- **Stopping early is dead for the small model.** The first answer it is 99% sure of is right in only 65%. The ledger had said so before the test: Muse's own opinion had worked in 0 of 9 ideas, and a dial is an opinion too.
- By my rule of 14:00 (M1 and M4) there will be no click lessons: test 51 is not run, 43e goes back to two arms and more puzzles.
- **The low side is honest.** Below 50% sure it is wrong in 96%. Looked at after the verdicts, so only an idea: a last reading below 90% catches 45% of the wrong answers and 2.5% of the right ones; a second try only then gives +1.7 points for 9% more time (sureness 95%), a second try always +2.4 points for 100% more time. = round 13.
- An answer that has stood for 12 readings in a row at 99% is right in 98%, at its first reading in 65%. So the app copy shows how long an answer has stood, no longer "99% sure".
- Test 50 (real Muse) keeps its own marks of 14:10.
