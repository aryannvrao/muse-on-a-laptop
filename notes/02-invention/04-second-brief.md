# Brief 2: make Muse much more capable, not a little

The user asked tonight for something groundbreaking that makes Muse "extremely intelligent". Your first invention searched inside one reading of one text. This time look at the largest lever we have measured.

## What our own numbers say
- Learning from the real error message: 57 tasks that had failed before; solved 18% without help, 34% with the message, 37% with message and old program (Ideas of 24 December/results.md). Nothing inside the model (loops, steering, louder layers, proofreader) came near that.
- Test 2a, tonight: 25 failed tasks repaired, none by one word, 22 by more than 10. Muse's mistakes lie in the approach, so a remedy must bring a NEW approach, not polish the old one.
- Run 14: 300 tasks solved at least once, 83 failed at least once. Two answers to one question agree in 84%.
- Reading is several times cheaper than writing, and lanes share a common beginning.
- About 30 graphics hours a week on Kaggle, from Saturday 26 December; processors there are free now. The laptop is idle most nights.

## The question
How can Muse turn TIME (a night on the laptop, a week on Kaggle) into ability that STAYS, and get past problems it cannot solve in one go?
Three parts belong together; the weakest one decides:
1. **Search:** many really different approaches to one hard problem (84% agreement says plain repeating is not different enough).
2. **Referee:** something outside Muse's own opinion that says right or wrong. Tests, a running program, a proof checker, a planted answer known beforehand, two independent ways that must agree. Muse's own opinion as a judge has failed here several times.
3. **Keeping:** what was won with a lot of time goes into the weights (LoRA), so that next week's starting point is higher, and the loop closes.
The known relatives are STaR, ReST, expert iteration, AlphaZero-style play, CodeT, Absolute Zero. Read them first, with what they really gained and where they stopped. A known method that gives a large gain here is worth MORE than a new one that gives none. Say plainly which parts are known.

The open and most valuable piece is probably number 2 for things that have no tests: everyday questions, reviews of code, plans. Freedom is complete; if you find a better question than this one, take it and say why.

## Deliver
1. `invention-2.md`: at most three candidates, one recommendation, how it works in plain words, what is known and what is new (with links), the arithmetic of time and training words per week, and what gain is realistic by 10 January and by spring. No promises: give a range and say what it rests on.
2. The cheapest kill test for the recommendation, marks written before the run. Use recorded answers first (runs 14, 20, 22, "more tries"), then a chip script or a Kaggle notebook of at most 1 graphics hour for Saturday, fitting into training/plan.md. Do not change plan.md yourself; write to the training specialist on the board.
3. A list of what died on the way, with numbers.

## Rules (unchanged, see ../Team of 24 December/rules.md)
- Programs that Muse wrote run only on Kaggle. No chip use by yourself: scripts go to chip-queue/ and wait for the coordinator. Processor lock as before. Stop only your own processes, by id, never by name.
- Nothing is downloaded, installed, bought, published or uploaded by you. Kaggle notebooks go to kaggle-queue/.
- Security only defensive: find and repair flaws, no attack tools.
- Muse stays the uncensored version. Its file, helper and engine are not replaced.
- Do not touch Muse chats in LM Studio.
- Time: up to about 3 hours. Write a line on the board at every result, dead ones too. The critic reads the proposal before anything goes into Saturday's plan.
