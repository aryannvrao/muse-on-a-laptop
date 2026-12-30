# A second look at hard words: my own design for looping in Muse

Written 25 December 2026, about 23:00, without having seen the design by Neon and Helium. Numbers marked "guess" are guesses.

## What is known

| Source | What was looped | Trained with | Result with written thinking |
|---|---|---|---|
| [TaH2](https://arxiv.org/abs/2609.35748) | whole model, only at hard words | all weights, 3.4 to 16 billion words | 1.7B: +2.8 to +3.9 on AIME; 8B: +2.4. A loop on every word stayed below the model without a loop |
| [LoopRes](https://arxiv.org/abs/2611.31094) | middle half, every word | all weights, 3.1 billion words | 4B: +9.2, 30B with experts: +5.5, and 15% fewer words. Twice the data without a loop gave half of that (+6.3 of +12.6 at 1.7B) |
| [TaH](https://arxiv.org/abs/2511.08577) | whole model, 7% of the words, small add-on only in round 2 | all weights + add-on, 75,000 texts, 5 times | 0.6B +5.3, 1.7B +6.2, 4B +2.2. Without the add-on the gain was smaller |
| [UpLoop](https://arxiv.org/abs/2610.25004) | each layer by itself, with gates | all weights, 13 billion words | 4B: +6.2 on 20 exams |
| [Loops for tool use](https://arxiv.org/abs/2608.18171) | small models | add-on of rank 32 on one A100 | simple calls: +2.4 or −2.5; calls that depend on each other gain more with more rounds |
| [Frozen model + 6M trained numbers](https://arxiv.org/abs/2608.11233) | 0.5B | only the add-on | learns to follow a state step by step; hardly carries over to other tasks |
| [EGLR](https://arxiv.org/abs/2606.16620) | top layers at about 5% unsure words | nothing | small maths models: equal or a little better |

Three things repeat: the loop helps **only where the model is unsure**; the second round needs **something of its own** (add-on, gate or keys); the gain **shrinks with the size** of the model. Muse is larger than all of them except one. All large gains came from models that had not yet learned to think, with 3 to 16 billion words. We can pay for 0.1 to 0.4 billion.

Our own: blocks 3-8, 18 and 20 a second time at strength 0.7 gave 79 instead of 65 of 300 without thinking, and with thinking it has never been tested on hard tasks.

## The design

1. **Round 1 is Muse, unchanged.** Whatever the add-on learns, the 90-95% of words where Muse is sure stay exactly the same. A bad result can be switched off, nothing is forgotten.
2. **A gate** opens a second round only where Muse gives its first choice less than about 60%. Later a tiny trained gate, taught with the measured gain (TaH2: better than "was the word wrong?").
3. **Round 2** goes through the blocks that already help without training (3-8, 18, 20 at 0.7), not from zero. [One paper](https://arxiv.org/abs/2612.02014) names this start as a rule. Round 2 has a small add-on of its own and sees the notes of both rounds.
4. **What it learns from.** Muse's own text cannot teach it: at an unsure word, Muse's own dice made the choice. The signal must say which choice was *right*:
   a. **Forks:** the same task solved several times; the word where a solution that passes the tests leaves the one that fails. Round 2 learns to prefer the passing branch. Both halves exist already, but not together as far as two searches show: training only at such words ([critical words](https://arxiv.org/abs/2411.19943), without a loop) and loops trained by reward at unsure words ([LoopRPT](https://arxiv.org/abs/2603.19714), whole model, small models that loop from birth).
   b. Tasks made by scripts, with exact answers (following a state, programs, orders, routes).
   c. Openly licensed solutions written by people.
   Never answers of Claude, Gemini or GPT.
5. **Price.** Round 1 needs no backward pass, so a card learns about three times as many words per hour as with a normal add-on: about 300 instead of 100 million words in the 25 hours we have (calculated from 1,100 words/s, not measured). Writing gets about 1-2% slower with 8 of 52 blocks at 8% of the words, before the price of switching.

## Tests, cheapest first, with marks fixed before the result

| | Question | Where | Goes on if | Dead if |
|---|---|---|---|---|
| T1 | Do loops help hard tasks **with thinking**, without training? Arms: normal, always, only at unsure words | laptop, tonight | one arm at least 5 points better, p < .05 | always-loop 3 or more points worse: only the gated one stays |
| T2 | Does round 2 like Muse's **right** solutions better than its wrong ones? (gain at unsure words, right against wrong) | laptop, tonight | difference p < .05 and it separates right from wrong with at least .60 | no difference: the untrained round carries no signal, so training starts from nothing |
| T3 | T1 again with 300 tasks | A100, about 1 hour per arm | same direction | sign turns |
| T4 | Train round 2 on about 5 million words | A100, 3 hours | loss at hard words at least .03 lower than the control, and at least 5 of 60 more twin questions right | the control is as good |

**The control in T4 decides:** the same add-on, same gate, same data, but *without* going round again. If it does as well, then the gate and the training help and not the loop, and we take the simpler one.

## What to expect

Guess: a chance of about 1 in 4 that T4 passes; if it does, 1 to 2 index points, most on long tasks with a state (code tracing, tool chains). It will not bring 66. The most likely failure: Muse already does its second look in writing, because it thinks before it answers.

## Added at 23:33: a limit of the gate, and how the forks should be chosen

[Cliff tokens](https://arxiv.org/abs/2606.25524) looked for the words after which a solution goes wrong, with 64 tries from each position. For the 8B model **48% of these words were ones the model was sure about**, 34% unsure ones and 18% unlikely ones picked by the dice. So:

- A second look only at unsure words can reach at most about half of the mistakes. The other half needs something from outside: a test, a run, a tool. That is what the app's "tests after every edit" is for.
- Forks at unsure or unlikely words were the better training signal there; the sure ones hardly moved. So train only on forks where Muse gave its choice less than about 80%.
- The 18% picked by the dice cost nothing to repair: a slightly lower temperature while thinking. Worth its own cheap test (0.6 against today's setting, same tasks, several tries each).

T1 tonight has two arms, normal and always-loop. The gate of the present engine works for the whole batch, so with four tasks at once it would open almost always; the unsure words are measured in T2 instead.

## Result of T1 (night to 26 December): looping on every word is dead for thinking Muse

384 hard tasks, short written thinking (250 to 1,200 words of thought), same tasks for both arms [M, laptop]:

| | Normal | Blocks 3-8, 18, 20 again at 0.7 | only normal / only loop |
|---|---|---|---|
| All | **111** (28.9%) | 93 (24.2%) | 58 / 40, p = .085 |
| Following a state (cups) | 34 of 128 | 23 | 20 / 9, p = .06 |
| Tracing programs | 34 of 128 | 31 | 19 / 16 |
| Orders | 21 of 64 | 19 | 5 / 3 |
| Routes | 22 of 64 | 20 | 14 / 12 |

The mark "3 or more points worse" is met (-4.7; 95% between -9.7 and +0.4). It also writes 9% slower and reaches the thinking limit more often. The gain without thinking (+14 of 300) does not carry over. Where both finished their thoughts, there is no difference at all (28 and 27 of 112). With long thinking, normal Muse had all of 10 right, so there was nothing to gain.

## Neon and Helium against my design (26 December, 03:33; 23 helpers, 45 sources)

| | They | I |
|---|---|---|
| Can a loop help in principle? | yes, with billions of words and all weights | the same |
| With our means | about 8% | about 25% before T1, **about 10% after it** |
| Where | only in separate security checks of code, blocks 18-25 | only at unsure words, blocks 3-8, 18, 20 |
| Control | plain add-on on all 52 blocks with the whole time | same add-on, same gate, no second round |
| Main warning | the money is better spent on a plain add-on | half of the mistakes happen where the model is sure |

**Together: no training hours for loops.** The hours go to the plain add-on and to checks from outside (tests, checklist). Left over is only what costs nothing: T2 on the laptop. T3 falls away for the always-loop. T4 only if T2 finds a signal.

Taken over from them, because it is good and free: **a checklist of three lines for security checks** (way from caller to sink, needed check, passed or failed with the smallest repair) as an arm in the test of the 22 real holes; their mark: 12 of 22 with at most 15% false alarms. It is close to version 2 of `invention-empty-chairs.md`, so both run in the same test.

## Result of T2 (26 December, 06:32): no signal, so T4 falls away too

170 of Muse's own solutions (51 right, 119 wrong; 138,807 words, 6.7% of them unsure) read again with and without the loop [M, laptop]. The table shows how well each number tells right from wrong within the same kind of task (.50 = not at all):

| | right | wrong | tells apart |
|---|---|---|---|
| What the loop adds at unsure words | -.147 | -.137 | .42, p = .14 |
| What the loop adds at sure words | -.012 | -.013 | .60, p = .06 |
| Normal Muse's own trust in its words, without a loop | -.145 | -.186 | **.72, p < .001** |

The mark (at least .60 with p < .05 at unsure words) is missed; it even points the wrong way. The untrained second round carries nothing that a training could start from. **Looping is closed for our means.** To be opened again only if somebody publishes a small add-on on a finished thinking model that beats the same add-on without a loop.

Side result: Muse's own trust is the better sign, and it costs nothing. It did not work as an alarm on real code before ("thermometer"), so it is only a candidate for choosing between several tries of the same task. Not tested for that.

## 27 December: a controlled test by others says the same

[Bojie Li](https://01.me/en/2026/12/looped-adapter-qwen-think-less/) trained small loop add-ons on eight models, each with a twin without a loop on the same data: none was more accurate than its twin; fewer words came mostly from the training texts. The [two-pass add-on for Muse](https://huggingface.co/skeptikaltechie/Muse-Glimmer-1.5-30B-INT4-Two-Pass-Loop-Adapter) helps instant answers (131 -> 144 of 144) and changes nothing at the highest level (72 and 72 of 72). So T4 is not worth card hours. Details: loop/log.md, round 7.
