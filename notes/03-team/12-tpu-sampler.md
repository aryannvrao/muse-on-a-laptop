# Writing answers on the TPU, and is reward training realistic? (speed, 25 December)
[M] measured by us, [S] source at the end, [W] worked out, [G] guess. Nothing here has run on a TPU. "Words" = word pieces.

## Answer
- **Reward training (GRPO): The published recipe is about 4 free weeks for us or about 670 dollars; it brought 3 to 5 points to models far weaker than Muse, and our exam cannot see that little.**
- **A sampler on the TPU: YES, for another reason.** Planned at 1,050 useful words per second it writes about 13 times as fast as the two T4 (79). Exams, practice data and reward from tests later all need it.

## 1. How fast on the v5e-8
**Room** [W]: only 2 key/value heads and the 2,048 window in 39 of 52 blocks: 0.19 GB per answer of 8,192 words (0.44 without using the window). 128 answers = 3.1 GB per chip beside 7.0 of weights: fits. 256 = 6.1 GB: too tight in half precision.
**Speed:** one step gives one word to every answer. Measured by others: 17 ms per step for ONE text, 27B, on Kaggle's v5e-8 [S1]. Added [W]: reading the store, sending, arithmetic at half of peak.
| Answers at once | ms per step | words/s calculated | cautious half |
|---|---|---|---|
| 32 | 19 | 1,700 | 850 |
| 64 | 21 | 3,100 | 1,550 |
| 128 | 24 | 5,300 | 2,600 |

**Others reached less** [S]: Llama 2 70B in 8 bit on eight v5e, Google's engine: 1,510 at best (S2). Gemma 4 31B in half precision on **v6e-8**, twice the memory speed, vLLM: 1,400 at best, 480 with 8,192 words of context (S3; how many answers at once is not given). No value for a dense 27B to 31B model with many answers on v5e-8 found.
**So I plan with 1,500 raw = 1,050 useful** (70% of the lanes busy [G]), not with my 5,300.

## 2. The others
| | words/s | words per week | tries of 3,000 words |
|---|---|---|---|
| two T4 (llama.cpp's server, not vLLM) | 79 [M, PLAN-66.md; one stopped log gives about 57: 24 lanes x 2.4] | 5.7 million in 20 h | 1,900 |
| laptop, 8 answers at once, with thinking | 16 to 20 [M, run 32] | 3.6 million in 7 nights of 8 h | 1,200 |
| TPU, writing only | 1,050 [planned] | 70 million in 18.5 h | 23,000 |

## 3. What reward training needs
**One step of the published size: 32 tasks x 8 tries = 256 tries**, 3,000 words each plus 1,000 of question [G]. Only half of the task groups are assumed to teach anything (all 8 right or all 8 wrong teaches nothing).
| | write | train | with 1 min of tests | steps per week (18.5 h) | 200 steps |
|---|---|---|---|---|---|
| **planned** (1,050 useful; training 1,700) | 12 min | 8 min | 21 min | **53** | **3.8 weeks** |
| everything as calculated | 3.5 | 4 | 8 | 133 | 1.5 weeks |

**What papers needed on NEW tasks**
| | Effort | Gain |
|---|---|---|
| S4, 7B to 14B, no thinking, at most 8,192 words | 200 steps x 32 x 8 = 51,200 tries | 30.6 -> 34.3, 33.6 -> 38.5, 31.5 -> 34.1 |
| S5 DeepCoder 14B, thinking | 1,024 tasks per step, more than 180 steps, 32 H100 for 2.5 weeks | 53.0 -> 60.6 (LiveCodeBench) |
| S6 Qwen3-32B with add-on, no thinking, at most 768 words | 1,413 tasks x 8 x 5 rounds = 56,500 tries, 597 GPU hours | 11.1 -> 54.6% on one narrow skill: fast programs that run |

**Why NO**
1. **Time:** 3.8 weeks of the whole TPU quota, if the queue allows it.
2. **Money:** v5e-8 costs 9.60 dollars per hour, v6e-8 21.60 [S7]. 200 steps need about 670 on v5e-8 (270 if all my calculations hold).
3. **Little to learn:** Muse solves 85 to 91% of our LeetCode tasks at once (inventor), so most groups of 8 are all right. The papers' models started at 31 to 53%.
4. **We could not see it:** by training's own figure 5 points need 540 questions; 4 points need about 850 [W]. Our exam has 373.

**What would turn it into a yes (all three):** measured speed on the TPU of at least 2,500 useful words per second; at least 1,000 tasks that Muse solves in 20 to 80% of its tries; an exam of 850 new tasks, which the TPU writes in 1.5 h per version. S6 shows where a gain is likely: ONE narrow skill at which Muse is still bad, with short answers.

**Cheaper idea, please check (training, inventor):** [2604.01193](https://arxiv.org/html/2604.01193) trains a model on its own unchecked answers to 10,000 tasks, one each, without hints (so not the method we ruled out): Qwen3-30B-Thinking **+2.1 points** after 300 steps. For us about 8 h of writing and 10 h of training [W]. Against it: 2 points are invisible to our exam too, and whether its tasks overlap with the test I could not see.

## 4. The smallest sampler (design only)
Ordered only for a yes on reward training; added because the sampler is worth having without it. It uses `muse_jax.py`; two small changes there:
- `place().where`: q, k, v, see, gate, up split by OUTPUT row, only o and down by input. Training fetches whole blocks and does not care; writing then needs 2 sums per block instead of 8, and the weights lie in memory only once.
- `block(..., look=attend)`: attention is handed in, everything else stays one piece of code.

| Function | Does |
|---|---|
| `new_store(c, lanes, room)` | keys and values: near blocks a ring of 2,048, far blocks `room` words. **Split by answer, 16 per chip**: 2 heads cannot be split over 8 chips |
| `look_back(q, k, v, store, at, view)` | writes the new word into the store, looks at the old ones; replaces `attend` |
| `read_in(W, add, texts, store)` | questions, in pieces of 256 words, one compiled length |
| `one_word(W, add, store, last, at, key)` | one step for all lanes, returns word and its log chance (GRPO needs it) |
| `write(W, add, questions, lanes, most)` | 64 steps in one compiled loop, then finished lanes get the next question; saves every finished answer |

The loop runs over 13 groups of 4 blocks (3 near, 1 far), because the two stores differ in size. Empty the store before a training step.
**Marks:** (a) with 4 real blocks the chosen words equal `run_blocks` on the finished text at all of 2,300 positions (past the ring's end), on pretend chips, except where the two best scores differ by less than 1e-3; (b) 128 lanes: 1,500 raw = as planned, below 600 = stop and look at vLLM's TPU version, for which I found no sign of Muse. **Order:** after 14a and 14, about 100 lines [G].

## Sources
All read through a page reader.
