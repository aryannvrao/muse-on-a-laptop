# Open ears: four thoughts that hear each other (28 December 2026, round 10)
[M] measured by us, [C] calculated, [A] others' papers, [G] my guess.

## What was wrong with the old ideas
1. **The race of thoughts (round 5) only picks.** Four thoughts run side by side and know nothing of each other. It wins when ONE of them would have got there alone. In 22% of the recorded problems none of the four did [M]; there the race gives 0.
2. **"The pinned question" (my first idea of this round) is small and known.** Bringing key sentences back near the writing place gives +1.65 points on average over 24 settings, for 36% more words [A: Insight Replay 2605.14457]. Our own test of 24 December says Muse keeps rules after 3,700 words (10 of 10) [M]. Not built.
3. **"Glass walls" (24 December) was my idea already, but I left it lying**: tested only with six short texts, 6 of 8 right (mark 7), never with real thinking, never live.

## Why it fits Muse and hardly any other model
Muse has 39 near layers (only the last 2,048 words, with positions) and 13 far layers (everything, WITHOUT positions). For ordinary models another lane's memory carries wrong positions and has to be turned (Hogwild! 2504.06261 [A]). Muse's far notes carry none: another lane's notes fit in as they are.
So: **the 39 near layers stay private = each thought keeps its own train of thought. The 13 far layers are shared = each thought hears what the others have found.** No word is written or read for it. I found no paper that does this with a near/far model (two searches; the nearest are Hogwild! and LACE 2604.15529).

## Built
`hearing/edit.py`: 25 lines in the engine's mask code, only in a TEST COPY of engine v25. `MUSE_HEAR` = a small file that says which lane listens to which; without it nothing changes. NOT in the Muse app.

## Measured
**Secret test [M, 28 December 22:18]:** lane 0 reads a note with a five-digit number, lane 1 is asked for it. Deaf 0 of 8 ("I do not know it"), hearing **7 of 8**. No training. In its thoughts lane 1 quotes the note almost word for word, as if it stood in its own text.

**Running over night (`hearing/knows.py`, marks in `hearing/marks.md`, fixed before):** 65 hard maths problems with number answers (HMMT February 2026, Apex shortlist, HMMT November 2025). Four thoughts each. Every 1,500 words each thought is read once deaf, once hearing the three others, once hearing three thoughts about ANOTHER problem. Which reading makes the right number likelier?

## How it could fail
- **Only copying.** Hearing hands on an answer that another thought already has. Then it is no better than the race. The judge counts this (ONLY COPYING).
- **All think the same.** The race lives from four different ways. If they listen from the first word, one wrong idea takes all four. Hence "late ears": deaf until about word 1,500 to 3,000, then open.
- **Foreign words taken for own ones.** The secret test shows it: the lane does not know that somebody else wrote the note. A wrong claim of another lane then counts like an own one. Remedy, if needed: only let sentences through that say something stands (says.py finds them).
- **Slower.** Each far layer reads up to four times as many notes. Not measured yet.
- **Privacy.** Idle lanes keep old chats in memory. In the app only the lanes of one race may ever hear each other, never another chat. The default must stay deaf.
- The night test asks for the answer from outside; it does not let the thoughts go on hearing. A pass is a reason for the live test, not a win.

## Next, only if the marks are met
Live race: four thoughts deaf against four with late ears, same problems, same number of words. Mark, fixed now: at least 5 more points of problems solved by the group, or the same with 15% fewer words, on at least 40 problems.
