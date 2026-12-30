# Training Muse on Google's TPU chips (plan of 25 December)
[M] measured, [W] worked out from sources, [S] source, [G] guess.

## Answer
**Doable, with an own small JAX program (about 300 lines), if the first look passes.** The model is simple: 52 equal blocks, no mixture of experts, nothing that JAX lacks. Two things can kill it: memory, if the account gets the small chips (8 x 16 GB), and a wrong number somewhere in my copy of the model. Both are answered in the first session, before anything is trained. Speed on the small chips: 1,700 words per second cautious, 3,400 calculated [W, `machine.md`]. The two T4 cards: 60 is what our notebook assumes, never measured; Saturday's quick test will show it.
Exams stay on the graphics cards and on the laptop. Who writes the tries for training by reward: see below.

## What Muse needs (config.json and transformers 5.15.0, read on 25 December)
| Part | Value | Unusual? |
|---|---|---|
| Size | 52 blocks, width 6,656, 202,048 words, 27.85 billion numbers without the picture part = 55.7 GB in bfloat16 [W] | |
| Word vectors | normed after the lookup (RMS, eps 1e-5, no weights of its own) | yes |
| Block | norm, attention, norm, add; norm, feed-forward, norm, add | four norms, as in Gemma |
| These four norms | multiply by 1 + weight; eps 1e-5 before, **1e-8** after attention and feed-forward | yes |
| Attention | 32 heads of 128, only 2 key/value heads, no bias | |
| Queries and keys | RMS normed without weights, queries times 3.87, then divided by sqrt(128) | yes |
| Output gate | result times sigmoid(gate_proj(input of the attention)) before o_proj | yes |
| Positions | rotary, base 500,000, halves as in Llama; **every fourth block (3, 7, ... 51) has none at all** | yes |
| View | those fourth blocks see everything, the others only the last 2,048 words (q - k < 2048) | as in Gemma |
| Feed-forward | silu(gate) x up, then down, 19,968 wide | |
| End | last norm multiplies by its weight (not 1 + weight); logits = 20 x tanh(lm_head x 0.19612 / 20); lm_head is its own matrix | yes |
| Add-on | q, k, v, o, gate of the attention; gate, up, down: 8 x 52 = 416 places | |

All blocks fit into ONE loop over the blocks (`scan`): the two kinds differ only in two numbers per block, positions on or off and how far it sees.

## MaxText and Tunix, or an own program?
- MaxText brings splitting over chips, saving, LoRA through Tunix/Qwix, and a guide for new models [S]. I found no sign of Muse Glimmer in it (search, not the whole code). Before LoRA works, the model must be a finished base model there: at least six unusual parts in a large program, a converter for 56 GB into its own format, and disk for both.
- **Own program:** the model is about 100 lines, Adam 10, reading the weights by byte range is known from notebook 01 and needs no disk. Every line can be compared with transformers. Decision: own program. From MaxText I take the way of proving (single precision, against the original) with a stricter mark.

## Memory on 8 chips of 16 GB [W, first sketch; speed works it out]
Weights split over 8 chips, every chip works on its own text (batch of 8, 4,096 words each), each block's weights are fetched from the others when its turn comes:
weights 6.5 GiB, one fetched block 0.9, inputs of the 52 blocks kept for the way back 2.6, inside one block about 1.5, end of the model in slices 0.8, add-on with Adam 0.2: **about 12.5 of 16 GiB, of which a bit less is usable.** Fits, without much room. If not: 3,072 words, or a batch of 4 with two chips per text. On 8 x 32 GB there is no problem.
speed's own table comes to 14.1 GB = 13.1 GiB for the same case (`machine.md`, also speed, loading and pitfalls). 10 million words, more than all our answers so far, would take 1 to 2 hours.

## Colab
One chip only, as far as I can find: 16 GB (v5e-1) or 32 GB (v6e-1). 55.7 GB do not fit. Good for the comparison with 2 blocks, not for training. A 4-bit version (14 GB) would fit on the 32 GB chip, that is extra work and not planned. The program reads number, kind and memory of the chips at the start and assumes nothing.

## Which weights
**Stock weights plus the maker's uncensoring, added while loading.** The full weights of our uncensored version are not published, but its maker publishes the change itself: one direction (rank 1), 105 places, strength 1.1, 0.01 GB, Apache 2.0 [S]. So the TPU can train on what Muse really is on the laptop. Today's notebooks train on the stock weights.
Why the finished add-ons fit nevertheless: an add-on is a sum onto the weights, and the two versions differ only in that one direction. Concise and Pi-Agent (both trained on stock) load and write sensible text on ours [M, script 42, first start]; that they are as GOOD there is not measured yet.

## Steps
| | What | Mark, written before | If missed |
|---|---|---|---|
| 0 | `kaggle-queue/14a-tpu-practice.ipynb`: the same cells on ordinary processors with eight pretend chips, no quota, about 40 minutes [G]. Waiting for a TPU can take a day or more [S], so slips must be found here | the first two marks of A (numbers, splitting) | search block by block |
| A | `kaggle-queue/14-tpu-first-look.ipynb`, one session of about an hour: which chips; blocks 0 and 3 (one of each kind) with real weights against transformers on the processor, 2,304 words so that the 2,048 limit is tested; with and without an add-on; the gradients of the add-on; memory of the full 52 blocks as the compiler plans it; words per second | length of (ours - original) / length of (original), the largest over all words and all gradient matrices: below 1e-3 in single precision. Split over 8 chips: loss within 1e-4. Planned memory for 52 blocks at most 90% of a chip | numbers: search block by block. Memory: the ways above, then stop |
| B | all 52 blocks, a few steps | loss on 16 known texts within 2% of the same texts in today's notebook (that one is 4 bit) | stop, search |
| C | our data: right answers, then pairs; saving every 15 minutes; writing the same add-on format as today, same converter | add-on written and read again: the same loss; gives the same first words on the laptop as in JAX | |
| D | real run, judged by the usual exam on the graphics cards | the marks of Saturday | |

## What can kill it
1. Memory on 16 GB chips (step A says so without loading the model: the compiler plans it).
2. The account gets no TPU, or long waiting times. 20 hours a week, 9 per session [S]; sources disagree about the chip (v5e-8, v6e-8, old v3-8). A v3-8 would mean 8 x 16 GB of an old kind, probably without a current JAX: stop.
3. 56 GB must be fetched in every session (10 to 20 minutes [G]); weights are not stored.
4. Faster training does not make better training data. The data is the narrow place, not the hours. The TPU pays off once there are several thousand checked answers.

## Reward from passed tests (GRPO): who writes the tries?
**Newer: `sampler.md` (speed, 13:07).** I agree. The table below is my first, more cautious count.
Asked by the coordinator on 25 December: self-distillation is off the list, GRPO is the candidate. It needs, again and again, several tries per task from the CURRENT Muse, a test run for each, then one training step. I count 2,500 words per try [G, thinking included] and 8 tries per task.
| Writer | Speed, words per second | Per week | In the way |
|---|---|---|---|
| Laptop | 16 to 20 with thinking [M, run 32] | 7 nights of 8 h: about 3.6 million = 1,450 tries = 180 tasks | blocks the laptop at night; writes with the 4-bit Muse, trains the 16-bit one |
| Two T4 cards | 60 to 100 [G] | 20 of the 30 hours: about 5.8 million = 2,300 tries = 290 tasks | takes the hours of exams and training; T4 and TPU sessions cannot talk to each other, so every exchange of tries and add-on is a new session: a few rounds a week, the tries get stale |
| **TPU itself, simple sampler** | 64 texts at once: one step for all of them takes 30 to 40 ms [W], that is 1,600 to 2,100; I plan with 800, and half of the lanes idle because answers end at different times = **400 useful** | 14 h writing + 6 h training: about 20 million = 8,000 tries = **1,000 tasks** | has to be written: a store for keys and values, drawing words, refilling lanes, about 100 lines [G] |

- **Recommendation: the TPU writes and trains in the same session.** Same weights, same add-on, nothing to carry around. Muse helps: with only 2 key/value heads a text of 8,192 words needs 0.44 GB of store, 64 texts 3.5 GB per chip [W]. That fits beside 7 GB of weights, but not beside a training step at its highest point; so write, empty the store, train. The 30 to 40 ms rest on one report: 17 to 30 ms per step for ONE text with a 27B model on this very machine [S, ChukarAI].
- **Yes, writing is then the narrow place, not training:** 20 million words cost 14 hours to write and, at 1,700 positions per second and 60% filled, about 5.5 hours to train. If tries need 5,000 words, the week gives half as many. Every word saved in thinking counts twice here, so Concise-like short thinking is worth more than faster training.
- 8,000 tries are about 125 steps of 64 tries a week. Whether that is enough I do not know; how many steps and tries paper 2610.18613 used must be read before step D is planned.
- Change to our program: `loss` divides by the sum of the word weights. For rewards the weights can be negative, so it must divide by the number of words. One line, not done yet.
- Tests of Muse's programs run on the processors of the same Kaggle machine, in their own process with a time limit, as today. Measured is only on tasks that were never trained.
- Order: step 0 and A first, then the sampler (mark: its first 200 words without chance equal those of transformers on 5 questions with 2 to 4 blocks, on processors), then B to D.
