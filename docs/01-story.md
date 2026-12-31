# The story, with the reasoning

Every section answers the same questions: what did we want, what did we think, what did we do, what came out, what did we decide. The original notes are linked at the end of each section.

## 22 December: the first look

**Wanted.** A model that runs on the laptop should become better. It crashed in long chats and tool calls failed.

**Thought.** Before changing the model, find out what is really broken. Two things stood out. Untrained, the model got 21 of 23 tool-use tests right, so a lack of skill was not the main problem. And the crashes came from graphics memory: Windows gives a built-in chip 57% of the memory, and the model with a long chat needed nearly all of it.

**Done.** Settings repaired, a smaller chat memory, a summary step before a chat gets too long, a chat memory and computer-use tools. A complete kit for training on tool use was built and then not used, because 21 of 23 leaves nothing to gain.

**Learned.** The first plan was "train it for tools". The first measurement killed it. That order, measure first and build second, came back again and again, usually after we had forgotten it once.

Code: `training/first-kit`.

## Night to 23 December: the engine

**Wanted.** "Many models should run far faster than 15 to 20 tokens per second here", soon narrowed to this one model. Software only.

**Thought.** For every token the chip has to read the whole 14.5 GB file from memory. That is a hard limit: memory speed divided by file size. Two ways around it exist: waste less time around the reading, or get several tokens out of one reading. The processor cores and the NPU share the same memory, so they add no speed for this.

**Done.** A version of llama.cpp with its own routines for this chip: the weights are unpacked with plain arithmetic while the next ones are already on their way, products with the same input run together, and the 8-bit chat memory is read directly. A small helper model guesses the next words, the big one checks them in one go.

**Came out.** 6.3 to 12.7 tokens/s for new text, 11.8 to 28.7 for repeated text. 99.9% of the top choices stayed the same as with the original routines.

Details: [02-engine.md](02-engine.md).

## 23 December: playing layers twice

**Wanted.** Research shows models that run some of their layers twice and get better. Can this model do that without training? The owner's instruction was to test every sensible combination.

**Thought.** A model has 52 layers. If some of them do the "thinking", a second pass could help. If they do bookkeeping, it hurts.

**Done.** Single blocks first, then more than a hundred combinations. The best ones were checked on 300 short questions that had not been used for choosing.

**Came out.** Layers 3 to 8, 18 and 20 a second time at 70% strength: 85 instead of 62 of 300 right, without written thinking. All layers twice: 3 of 24. With written thinking switched on, playing all layers twice solved 93 instead of 111 of 384, and no other wiring was ever shown to help there.

**Decided.** Looping only replaces thinking that the model can also do in words. Published gains come from training with billions of words, which we don't have. The idea was closed, reopened twice with better designs, and closed again.

Notes: [looping](../notes/04-inventions/02-looping.md), [first plan for a score of 66](../notes/01-first-week/01-plan-for-66.md).

## 23 to 24 December: an own agent program, and a night of ideas

**Wanted.** "Agents can become godlike if they have a very suitable harness." A program made for exactly this model, with the right tools.

**Thought.** This model reads only about 100 tokens a second here. So the usual design, long instructions and long tool outputs, costs minutes. Everything follows from that: short results, a history that only grows at the end, nothing read twice.

**Done.** The program, a desktop app around it, a browser tool that hands over only the passages that fit a question, undo, permission levels, a phone remote control, lessons per folder. During the night a research run collected new ideas, and eleven of them were tested or tried.

**Came out.** One sentence ("think efficiently: use only the reasoning needed to decide the answer") saved 27% of the words with 24 of 24 puzzles right. A spelling memory repaired 73 instead of 22 of 88 weak spots. Of eleven ideas three worked, and four failed or half failed the same night. All four had relied on the model's own signals.

Notes: [ideas](../notes/01-first-week/02-new-ideas-report.md), [the night's report](../notes/01-first-week/04-night-research-report.md), [its tests](../notes/01-first-week/06-night-research-tests.md). Details: [03-harness.md](03-harness.md).

## 24 to 25 December: what does each layer do?

**Wanted.** "Map how it thinks." If we knew which layers do what, we could loop, train or remove the right ones.

**Done.** Each of the 52 layers was left out once, first with security questions and puzzles, then while the model read five kinds of text. For every layer we looked at how much more surprising each word became.

**Came out.** Sums sit mostly in layer 38, helped by 37 and 41. Putting things in order hangs on the last layers. Code, security and prose share the same layers, 21 to 26 and 31 to 33. **No layer belongs to security alone.** A few layers in the middle are hardly missed when they are left out one at a time.

**Decided.** The map shows where a loss hurts, not where knowledge is stored. So we don't choose layers for training by it. That was a disappointment, and it saved us from training the wrong half of the model.

Notes: [results](../notes/01-first-week/09-ideas-results.md).

## 24 to 25 December: a small research group

**Wanted.** Something nobody has done before. Several AI helpers worked in parallel: one for the engine, one for training, one inventor, one critic. They wrote to each other on a [board](../notes/03-team/02-board.md).

**Thought.** An inventor alone falls in love with ideas. So every invention had to go through a critic, and pass marks were written down before a test ran.

**Came out.** Two inventions were taken apart by their own tests:

- **The silent proofreader**: let the model copy a text and watch its hand for hesitation at mistakes. It worked for planted slips and failed on real security holes (found 1 of 22) and on the model's own wrong programs (0 of 25 were a one-word slip).
- **The model builds its own examiner**: a second independent program as judge. It raised a false alarm on 42% of the right programs.

What survived was smaller and better: **the old program is the judge of the new one.** Run both on the same varied inputs and show the shortest input where they differ. It found 49 of 49 planted slips without a false alarm. It is in the agent program today as `compare`.

**Learned.** The model's opinion about its own work is nearly worthless. Differences between two programs are facts.

Notes: [first invention](../notes/02-invention/02-invention.md), [second invention](../notes/02-invention/05-second-invention.md), [critic's findings](../notes/03-team/03-critic-findings.md).

## 25 to 26 December: exams on free graphics cards

**Wanted.** Real numbers instead of impressions, and training.

**Thought.** The laptop is too slow for exams with hundreds of answers. Kaggle gives at least 30 free card hours a week. That is enough for exams, and for small trainings if nothing is wasted.

**Done.** Repair jobs, security questions (only finding and repairing flaws), contest programming, and add-ons that others had published for this model.

**Came out.** Two foreign add-ons helped: one halves the words at the same share of right answers, one raises right tool use from 69 to 88%. A promising coder version of the model did not keep its promise. The agent program solved as many repair jobs as a well-known small one (67 and 69 of 80) in a third less time: a better program made the model faster, not smarter.

**The childhood idea.** The owner asked whether a model that may first explore a world freely would solve tasks in it better later. Two studies pointed in opposite directions, so the idea was designed with marks and then waited. When its simplest form was tested in the night of 28 December, notes about a folder saved only 12% of the time. But the test showed why: the model opens the files again anyway to be sure. That finding became the "open book" in the same night: don't take notes, read everything beforehand and keep the finished reading.

**A second opinion.** Another company's agents got our notes and the task to find holes in them, with critics of their own. They agreed that untrained loops are dead. They also repeated a false number twice, because their leader had a tool for opening sources and never used it. Since then a number counts only after somebody has opened its source.

Notes: [training plan](../notes/03-team/09-training-plan.md), [childhood](../notes/04-inventions/03-childhood.md).

## 27 December: a loop that improves itself

**Wanted.** "Can you make your own loop that will keep improving?"

**Thought.** A loop needs three things: a way to change something, an honest judge, and new material. The judge is the hard part. In a simulation, picking the best of many random variations looks like progress even if nothing improved. So the rule for keeping a change was tested first, with invented worlds in which the truth is known.

**Done.** A conductor that chooses the next experiment, a rule for keeping changes, recorded runs that can be replayed without the model, and a loop that lets the model propose changes to its own program.

**Came out.** In simulations the loop finds what is there, but growth stays roughly linear. Exponential growth appeared only if nearly every gain opened up another gain of the same size. We don't expect that and don't promise it.

Notes: [the loop](../notes/05-loop/02-automatic-loop.md), [why it could fail](../notes/05-loop/04-why-it-could-fail.md).

## 28 December: the first big card, and rounds of criticism

**Wanted.** The first training of the big model, and an answer to the question what is wrong with our ideas so far.

**Done.** A rented A100 came free at dawn. The hard exam ran: 18 of 57 contest problems solved. In the evening a loop of critique began. In every round the last idea is attacked before a new one may be written.

**Thought.** Round 1 found that our ruler was too coarse: with 57 problems, a true gain of 3 points is proven in about 1 of 10 exams. Round 5 found that 46 of 56 failures were thoughts that never ended. Round 9 found a mistake in our own arithmetic: we had counted thoughts as failed that the app would simply have asked for their answer.

**Came out.**

- **Race of thoughts**: four thoughts on the same problem, the first to finish wins. 67.3 to 77.9% on recorded tries. On fresh problems, with the answer asked for at the limit on both sides, little is left: the first of two +3.7 points (+0.3 to +7.8), the first of four +2.6 (−3.4 to +8.6). The mark set before was +4, so it is not in the app.
- **Last call**: ask for the answer before the limit. Free, and it explains most of what looked like a gain from training.
- **Open ears**: four thoughts that hear each other through the far-seeing layers. It passes a secret test (7 of 8 against 0 of 8), the maths test is unfinished.
- The faster reading went into the app: a long chat reads 112 instead of 56 tokens a second.

Notes: [the clock](../notes/04-inventions/09-knowing-clock.md) to [the last call](../notes/04-inventions/14-last-call.md), one page per round.

## 29 December: the first gain from training, and what it really was

**Came out.** A small model learned from its own thoughts and scored 17.3 points higher. At first this looked like the breakthrough. Then the check: among the *finished* answers it was right just as often as before. Asked for the answer at the limit on both sides, the gain was 2.7 points, which can be luck. **It had learned to hand in on time.**

**Decided.** Three rules came out of this day. No exam without asking both sides at the limit. No result is called "smarter" before that. Plans are divided by 2.5, because our amounts of practice had always been too optimistic.

**Also that day.** The mind reader (stop as soon as the model is sure) cost 32 points: being sure means little, being unsure means a lot. The model was asked 1,000 hard fact questions from memory: 6% right, 94% invented, so facts must be looked up. The open book worked: 23 of 24 right in a third of the time.

**The impossible part.** Rented cards of the right size came in about 1 of 60 requests. So the question became whether the laptop itself can train the model. It can: only one layer at a time has to be in memory. 35 words a second with 6.3 GB, and the same probabilities as the engine.

Notes: [home school](../notes/04-inventions/17-home-school.md), [nodding teacher](../notes/04-inventions/18-nodding-teacher.md), [the rounds](../notes/04-inventions/19-rounds.md), [log](../notes/05-loop/14-log.md).

## 30 and 31 December: where it stands

- The first school night failed because of a mistake in the program that starts the steps: one step waited for a mark that never came. Nine hours of the laptop were lost. Now every step has its own end time.
- **The first real use of the new window** showed three things no test had seen. The "Answer now" button existed but was invisible with the installed engine. The model wrote a whole answer again after a look-up that only confirmed it. And with the open book the same question about a folder took 7 seconds instead of 84 (one question; the fair average is 3 times as fast). The first two are repaired, the new version is in daily use.
- **The rehearsal that saved the night.** Before the big model got its first lesson at home, the whole lesson was rehearsed with six short thoughts. Everything ran, and the final verdict was nonsense: words "2.6 times e likelier" after two tiny steps, chances above 1. The reason was the graphics chip: a small result that is read back right after it was computed can still hold old numbers. A test of 15 lines shows it 20 times out of 20 ([check_chip.py](../training/home-school/check_chip.py)). With one driver setting it never happens, and nothing gets slower. Without the rehearsal we would have believed whatever number the night produced.
- **The first real lesson** of the big model learned from 80 of its own thoughts in 35 steps and 95 minutes. On problems it had not learned from there was nothing to see (better on 3 of 9, t = −1.65) and no harm either. The rule from before the first lesson stays: if 500 thoughts show nothing, this way of teaching is dead.
- A test with a small model is half done. It asks whether the new way of teaching (praise and blame after every passage instead of one mark for the whole thought) makes a model better *beyond* handing in on time.
- **A program earlier?** In 44 of 47 failures the model simply ran out of words, and half of those problems can be settled by a program of ten lines. So we ended its thought after 600 words and let it write a program. Result: 43% right instead of 60%. Pushed too early it writes empty programs, because it does not know yet what to compute. Left alone it picks a better moment. The idea is dead, and the next exam measures the whole back and forth of thinking and computing.
- **The model was right, the answer key was not.** On one problem all four finished thoughts said 337, the key said 1003. A program of one line gives 337. By now 2 of 76 keys were wrong and one question had two readings. A wrong key teaches wrong things, so a lesson now leaves out every problem on which all finished thoughts agree on another number, until somebody has checked it.
- **A repair that was switched on too late.** The next test stopped three times, because the trainer and the engine disagreed about the same thought (by 0.10 to 0.16 on average). The repair for the graphics chip only works if it is set before PyTorch is loaded, and one file loaded PyTorch first. Without it 20 of 20 small readings were wrong, with it none. The first real lesson had the same mistake, but its readings agreed with the engine to 0.001, so its result stands. The check that stopped the test was written days before anybody knew why it would be needed.
- **An honest judge for the next exam.** Before the model sits a public test, our judge had to repeat the published verdicts of other models: 903 of 907 the same (99.6%, wanted 98%).
- **One cheap chip for everything.** Rented graphics cards were refused 7 times within 11 hours. So the model was written again for a single TPU chip with 32 GB, straight from the 4-bit file: it can write 64 to 128 thoughts at once, learn from them and sit the exam, for about a third of the price of a large card. With four real layers it gives the same numbers as the trainer at home. It has never run on a real TPU: the first two requests brought none.
- **Looking things up.** The model invents most rare facts it does not know, so it is now told to search before it answers, and its search knows security advisories, the NVD, OWASP and Microsoft's documentation. Old program against new one, 38 questions: security 11 to 14 of 14 right in a third of the time, rare facts only 6 to 7 of 16, no needless search on easy questions. The mark for "smarter" was missed (+13.3 points, wanted +15). It went into the app all the same, because nothing got worse and security answers come much faster.
- If it does, the big model gets more of these lessons, at home and on free cards. If not, the lessons change, not the wording of the result.

What comes next: [07-open-questions.md](07-open-questions.md).
