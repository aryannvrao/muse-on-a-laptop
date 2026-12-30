# The second shift: Muse works on while you read (28 December 2026, round 11)
[M] measured by us, [C] calculated, [A] others' papers, [G] my guess.

## What was wrong with the old ideas
1. **A better harness alone hardly makes Muse solve more.** On the same 80 jobs our harness solved 67, the small public one 69 [M, 28b]. More rules, longer prompts and more end checks are not the way.
2. **Choosing among four tries is capped.** One try solves 78.0% of the repairs, the best possible choice 89.6%; in 176 of 241 jobs all four tries are right or all are wrong [M, 24c].
3. **Asking Muse "is this right?" is worthless,** but showing it two answers that contradict each other works: it is a good judge of differences and a poor judge of single things [M, earlier rounds].
4. **The race of thoughts and open ears help only while a thought is still running.** A thought that ends early and is wrong passes unnoticed. That is what hurts in daily use: not that Muse fails, but that nobody notices.
5. **The chip has nothing to do while the user reads and types.** That time costs nobody anything.

## The invention
After an answer a second Muse (another lane of the same engine; what was already read is shared) works on until the next message arrives:
1. **The same job again, blind.** Same start, same tools, but it never sees the first answer. A third short question only asks: do these two contradict each other, and where? Only the contradictions are looked up at the source, without saying which answer the user has read. For changed Python functions no opinion is asked at all: Muse writes the function a second time, and `compare` searches for an input on which the two behave differently.
2. **Getting to know the folder, piece by piece.** One piece of a file (about 4,000 tokens) per step, 4 to 10 notes each, saved at once; an interruption costs one piece. Each note is tied to exact words of the file. If these words are gone, the note drops out by itself, without Muse; which lines were read is remembered, so only changed places are read again. Every later message gets the few notes that fit it. That is the user's childhood idea without its weakness (old memories that are no longer true).
   *First version, thrown away after 9 minutes with the real Muse [M]:* Muse explored freely with tools. It wandered, ran into its time limit and would have lost everything, because notes came only at the end.
It only looks, changes nothing, asks nothing, and stops at the next message.

## What is known and what is new
- Working in idle time is known: Sleep-time Compute (arXiv 2504.13171) needs about 5 times less thinking per question for the same accuracy on questions about a known text, and gains 13 to 18% accuracy with more idle work [A]; IdleSpec (2605.22154) 4.6 to 6.8 points [A]. My own night notes had "chess programs think on the opponent's time".
- Comparing two programs on inputs that tell them apart is known: S* (2502.14382), 2 to 4 points over the visible tests alone [A]. Asking the user where answers differ: ClarifyGPT (2310.10996), 71 to 81% [A].
- New as far as I know (two searches, not proof): blind double, contradictions only, a program as judge for code, and notes that retire themselves, together in one local agent on one chip.

## "Five times more intelligent": what can honestly be meant
Five times as many solved jobs is impossible: Muse solves more than one in five already. Two other things can become five times smaller:
- **Work per question in a folder it knows** (that is the paper's 5 times).
- **Wrong answers that nobody notices.** [C] from 24c: 22% of the first tries are wrong. In about 7.5% of the jobs the second one is right (repairable), in about 14.5% both are wrong. Two wrong answers that differ still raise the flag. So the unnoticed errors fall from 22% to the cases where both are wrong in the same way.
Both are measured below.

## Marks, fixed before the first answer (`muse-harness/bench/shift_bench.py`)
24 questions about twelve files of this program that Muse has never seen, the right values calculated by the program itself. Two blind answers each (a1, a2), one answer with Muse's own notes (b), written before without knowing the questions.
- NOTES HELP: b needs at least 25% fewer seconds and is at most 1 question worse than the mean of a1 and a2.
- SECOND LOOK HELPS: repairs at least half of the wrong a1 for which a2 is right, spoils at most 1 right a1.

## Results (29 December, 00:00 to 02:23, real Muse, 24 questions)
- **Notes [M]: DO NOT HELP ENOUGH.** 92 instead of 105 calculated seconds (12% less, the mark was 25%); 22 right against 21.5 (the program said 21, because my marking refused "4th" for 4). Fewer steps (3.5 against 4.3), typical question 224 against 326 measured seconds with four lanes, but a few got much slower. "Five times less work" is refuted for notes: 63 of the 105 seconds are reading, and Muse still opens the file to be sure.
- **Second look, roles as they came [M]: NO VERDICT.** 23 of 24 first answers were right; the one error (question 4) was made by both blind Muses in the same way, so nobody noticed it.
- **Second look, roles changed [M], same mark, fixed before that run: HELPS.** The first answer was wrong four times, the other one had three of them right: 3 repaired, 0 spoiled of 20 right ones, 1 unnoticed (question 4 again).
- Both orders together: 6 of 6 contradictions decided for the right side. Small numbers: only three different questions, all looked up in code. It costs a second full answer plus about 70 seconds.
- **What it cannot do [M]:** find an error that both make. Here that was 1 of 4.
- Consequence: second look stays (still off by default), notes give way to the open book (`muse-harness/bench/book_bench.py`) if that passes its mark.
