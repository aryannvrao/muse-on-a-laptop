# Training: everything we tried

Source: [`training/`](../training). Original notes: [training plan](../notes/03-team/09-training-plan.md), [terminal practice](../notes/05-loop/07-terminal-practice.md), [home school](../notes/04-inventions/17-home-school.md), [log](../notes/05-loop/14-log.md).

## The rules for material

- No answers of other AI models as training text.
- Exam questions never get into training. They are drawn first and locked away.
- Security material only for defence: find a flaw, explain it, repair it.
- The model stays uncensored. A better version that refuses more is not a better version here.

## In order

| When | What | Result |
|---|---|---|
| 22 Dec | Kit for tool use | not run: the untrained model already had 21 of 23 |
| 25 Dec | Recovering a published "think shorter" add-on from finished weights | works: about half the words, 93.9 against 93.4% right where both finished |
| 26 Dec | A published tool-use add-on | works: right tool use 69 to 88% |
| 26 Dec | A coder version of the model | dropped: 15% fewer words instead of the promised 37, not better |
| 27 Dec | Learning from the model's own runs in a terminal | too few pairs of right and wrong runs, kept for later |
| 28 Dec | First loop on a rented A100: practise, learn, exam | the hard exam ran (18 of 57); the training itself waits for a card |
| 29 Dec | Small model learns from its own thoughts | +17.3 points, **but only because it hands in on time**; +2.7 (−2.2 to +7.6) once both sides are asked at the limit |
| 29 Dec | Home school: the big model on the laptop | runs with 35 words/s and 6.3 GB |
| 30 Dec | Nodding teacher on a small model | half done |
| 31 Dec | First lesson of the big model at home (80 thoughts, 95 minutes) | no gain on held-back problems (t = −1.65), no harm |
| 31 Dec | The big model on one TPU chip (JAX, 4-bit): writes, learns, sits exams | written; same numbers as the trainer at home with four real layers; no TPU was free yet |

## How a 28-billion model learns with 6.3 GB

Training normally needs the whole model in memory, several times over. Home school never holds more than one layer:

1. **Forwards.** Read layer 1 from the 4-bit file (257 MB), unpack it on the graphics chip (1 GB), compute it for all texts of this step, throw it away. Keep only what goes *into* each layer. Then layer 2, up to 52.
2. **Compare** the output with what should have come out.
3. **Backwards.** The same from layer 52 to layer 1. Only a small add-on of each layer learns, the big weights stay fixed.

The trick is known in parts: keeping only the inputs of each layer is ordinary gradient checkpointing, and running a model layer by layer from the disk is known for answering. What makes it practical here: the trainer reads the very file that answers questions at home. So the add-on fits exactly, and the check is simple. Both programs must give the same probabilities, and they do within .02 to .04 per word.

**A trap on the way.** On the Intel chip a small result that is read back at once can be stale: 20 of 20 wrong in [check_chip.py](../training/home-school/check_chip.py). It showed up as chances above 1. The repair is one driver setting (`UR_L0_SERIALIZE=2`), a wait before reading, and an alarm that stops the program when a chance is impossible. Since then the same thought read twice gives the same numbers to the last digit, and so does the same learning step.

At 35 words a second a night gives roughly a million words. That is little. So every word has to teach something, which leads to the next idea.

## The nodding teacher

Until now a thought of thousands of words got one mark: right or wrong. The nodding teacher asks after every 150 words, "if you had to answer now, how likely would the right answer be?" A passage after which that chance rises is praised, one after which it falls is blamed. One thought gives about 20 signals instead of one, also on problems the model never solves.

Whether that teaches thinking or only handing in is exactly what the running test has to show. Its pass marks were written before the start: at least 3 points better than the untrained model *with both sides asked at the limit*, the interval above zero, and at least 600 fresh puzzles.

## The rounds

The long-term goal is a loop that improves the model without help: practise, take in something new, learn in two ways, keep the better one, go on. Each round must bring new information, because a loop that eats only its own output runs dry. It is built and tested with an invented learner and has not run with a real model yet.

What we expect, honestly: steady small gains if the teaching works at all, not an explosion.
