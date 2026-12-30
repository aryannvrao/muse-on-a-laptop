# Stop or go, proven by the machine (28 December 2026, 14:25)
**In one sentence:** Muse learns when it already knows the answer, and the proof comes from tests, not from another model.

## Why this could be the big one for Muse
- [M] On the hard exam 75 of 115 answers never finished; of the finished ones nearly all were right. In practice 46 of 171 were cut off.
- [S] LoCo ([2611.04814](https://arxiv.org/abs/2611.04814)) taught a 7B model from its own maths thoughts when to conclude: thoughts 42 to 45% shorter in maths, 23 to 36% shorter in programming, accuracy equal or better. It needs a second model (30B) as judge and eight new continuations per place.
- [M] Our practice so far wastes most problems: 21 of 43 were always solved, 9 never; only the 13 in between gave right/wrong pairs.

## How it works
1. Take a finished thought. Stop it at 20, 35, 50, 65 and 80% and demand the answer there, twice.
2. The machine tests every answer.
3. From the first place on where all answers are right, the rest was superfluous -> pair "answer here" over "think on" (**stop**).
4. At the last place before, where all answers were wrong although the whole thought ended right -> pair "think on" over "answer here" (**go**).
5. Never more than twice as many of one kind as of the other. Otherwise Muse would only learn to be short, and dull.

## What is ours
The proof by tests instead of a judge, the "go" half (LoCo only teaches stopping), and thoughts cut at the limit as a source: if a stopped answer is right there, a failure turns into a lesson. The parts are known: demanding answers early ([2510.00546](https://arxiv.org/abs/2510.00546), [2604.22266](https://arxiv.org/abs/2604.22266)), rewarding right answers after a forced stop ([2509.23392](https://arxiv.org/abs/2509.23392)). I found no paper that turns both directions into tested pairs, after two searches only [G].

## The calculation [G]
A solved try costs about 7,000 words, ten demanded answers about 12,000. That gives 1 to 2 pairs from nearly every solved try, so 50 to 100 pairs per million words, against 12 now. With one answer per place instead of two it is cheaper still.

## Result (29 December, test 43d, Qwen3-1.7B, together with right/wrong pairs)
+17.3 points on new puzzles (+7.2 to +26.6), but right among the finished 96 -> 97%: it hands in sooner. The untrained model reaches about 74% on the practice puzzles if it is stopped at 80% and asked. Whether the lessons add anything beyond that: test 43e. Stop/go alone against right/wrong alone was never validly compared.

## What would kill it (fixed before the run, test 42)
- Stop/go pairs do not beat right/wrong pairs from the same practice (95% interval), or
- with twice the room the trained model solves at least 2 points less than the untrained one: then it only became shorter, not better.

## Free extra
Test 39 (thinking limit) already stops Muse at 12,000 words and demands the answer. Its result shows how often Muse knows the answer by then.
